import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from bb_agent_bridge import build, preserve
from bb_agent_bridge.client import Client
from bb_agent_bridge.evidence import Log, require_clean
from bb_agent_bridge.files import read, sha, tree, within, write, temporary_directory, safe_checkpoint_part
from bb_agent_bridge.transport import Mailbox, server


class FilesAndPreservation(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(temporary_directory(build.ROOT/'artifacts/test-temp'))
        self.game, self.profile = self.root/'game', self.root/'profile'
        (self.game/'data').mkdir(parents=True)
        (self.profile/'savegames').mkdir(parents=True)
        (self.game/'data/original.zip').write_bytes(b'original package')
        (self.profile/'savegames/original.sav').write_bytes(b'original save')
        (self.profile/'log.html').write_bytes(b'original log')
        self.base, self.run = self.root/'baseline', self.root/'session'
        self.run.mkdir()

    def test_checkpoint_components_use_windows_rules_on_all_hosts(self):
        for name in ('bad?name','bad*name','bad|name','bad"name','bad<name','bad>name','tail.','tail ',' head','NUL','CON.txt','COM1','LPT³','a\x00b'):
            with self.subTest(name=name):self.assertFalse(safe_checkpoint_part(name))
        self.assertFalse(safe_checkpoint_part('é'*36,70))
        self.assertTrue(safe_checkpoint_part('AB native company_1234.sav'))
        self.assertTrue(safe_checkpoint_part('Before'))

    def test_restore_preserves_changed_inputs_and_removes_only_owned(self):
        original = tree(self.profile)
        preserve.snapshot(self.game,self.profile,self.base)
        candidate = self.root/'candidate.zip'; candidate.write_bytes(b'candidate')
        preserve.install(self.base,self.run,[(candidate,'temporary.zip'),(candidate,'original.zip')])
        (self.profile/'log.html').write_bytes(b'test log')
        (self.profile/'savegames/AB test Before.sav').write_bytes(b'test save')
        result = preserve.restore(self.base,self.run,['AB test '])
        self.assertEqual(result['original_files_verified'],3)
        self.assertEqual(tree(self.profile),original)
        self.assertEqual((self.game/'data/original.zip').read_bytes(),b'original package')
        self.assertFalse((self.game/'data/temporary.zip').exists())
        self.assertEqual((self.run/'owned-profile/savegames/AB test Before.sav').read_bytes(),b'test save')
        self.assertEqual((self.run/'changed-inputs/profile/log.html').read_bytes(),b'test log')

    def test_unknown_new_file_stops_before_overwriting_original(self):
        preserve.snapshot(self.game,self.profile,self.base)
        (self.profile/'log.html').write_bytes(b'changed')
        (self.profile/'savegames/foreign.sav').write_bytes(b'foreign')
        with self.assertRaisesRegex(ValueError,'Unknown new profile'):
            preserve.restore(self.base,self.run,['AB '])
        self.assertEqual((self.profile/'log.html').read_bytes(),b'changed')

    def test_native_ironman_filename_is_retained_but_other_companies_are_not_owned(self):
        preserve.snapshot(self.game,self.profile,self.base)
        native=self.profile/'savegames/AB exact_14823.sav';native.write_bytes(b'engine Ironman save')
        foreign=self.profile/'savegames/AB exact other_8.sav';foreign.write_bytes(b'foreign')
        with self.assertRaisesRegex(ValueError,'Unknown new profile'):
            preserve.restore(self.base,self.run,['AB exact_'])
        foreign.unlink()
        preserve.restore(self.base,self.run,['AB exact_'])
        self.assertEqual((self.run/'owned-profile/savegames/AB exact_14823.sav').read_bytes(),b'engine Ironman save')
        self.assertFalse(native.exists())

    def test_changed_candidate_stops_before_restore(self):
        preserve.snapshot(self.game,self.profile,self.base)
        candidate=self.root/'candidate.zip';candidate.write_bytes(b'candidate')
        preserve.install(self.base,self.run,[(candidate,'temporary.zip')])
        (self.game/'data/temporary.zip').write_bytes(b'foreign replacement')
        with self.assertRaisesRegex(ValueError,'package changed'):
            preserve.restore(self.base,self.run,['AB '])

    def test_corrupt_backup_stops_restore(self):
        preserve.snapshot(self.game,self.profile,self.base)
        (self.base/'profile/log.html').write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError,'backup changed'):
            preserve.restore(self.base,self.run,['AB '])

    def test_standalone_exclusion_and_restore(self):
        preserve.snapshot(self.game,self.profile,self.base)
        preserve.install(self.base,self.run,[],['original.zip'])
        self.assertFalse((self.game/'data/original.zip').exists())
        preserve.restore(self.base,self.run,['AB '])
        self.assertEqual((self.game/'data/original.zip').read_bytes(),b'original package')

    def test_interrupted_owned_copy_is_preserved_and_recoverable(self):
        preserve.snapshot(self.game,self.profile,self.base)
        source=self.root/'candidate.zip';source.write_bytes(b'complete candidate')
        def interrupt(_source,destination):
            Path(destination).write_bytes(b'partial');raise OSError('Simulated interrupted copy')
        with patch('bb_agent_bridge.preserve.copy_verified',interrupt):
            with self.assertRaises(OSError):preserve.install(self.base,self.run,[(source,'temporary.zip')])
        self.assertEqual(read(self.run/'install.json')['packages'][0]['state'],'copying')
        preserve.restore(self.base,self.run,['AB '])
        self.assertEqual((self.run/'changed-inputs/mods/temporary.zip').read_bytes(),b'partial')
        self.assertFalse((self.game/'data/temporary.zip').exists())

    def test_atomic_publication_retries_transient_windows_reader(self):
        from bb_agent_bridge import files
        original_replace=files.os.replace
        calls=[]
        def transient(source,destination):
            calls.append(1)
            if len(calls)==1:raise PermissionError('Simulated Windows sharing violation')
            return original_replace(source,destination)
        with patch('bb_agent_bridge.files.os.replace',transient):write(self.root/'atomic.json',{'complete':True})
        self.assertEqual(len(calls),2);self.assertEqual(read(self.root/'atomic.json'),{'complete':True})

    def test_json_reader_retries_only_transient_sharing_not_invalid_data(self):
        path=self.root/'read.json';path.write_text('{"complete":true}',encoding='utf-8')
        original=Path.read_text;calls=[]
        def transient(target,*args,**kwargs):
            calls.append(1)
            if len(calls)==1:raise PermissionError('Simulated read sharing violation')
            return original(target,*args,**kwargs)
        with patch.object(Path,'read_text',transient):self.assertEqual(read(path),{'complete':True})
        self.assertEqual(len(calls),2)
        path.write_text('{bad',encoding='utf-8')
        with self.assertRaises(json.JSONDecodeError):read(path)

    def test_path_escape_and_duplicate_destination_rejected(self):
        for name in ('../outside','/absolute'):
            with self.assertRaises(ValueError):within(self.root,name)
        preserve.snapshot(self.game,self.profile,self.base)
        source=self.root/'candidate.zip';source.write_bytes(b'candidate')
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            preserve.install(self.base,self.run,[(source,'same.zip'),(source,'same.zip')])
        self.assertFalse((self.run/'install.json').exists())

    def test_deterministic_disabled_build(self):
        first=build.build(self.root/'build1');second=build.build(self.root/'build2')
        self.assertEqual(sha(first),sha(second))
        self.assertFalse(read(first.parent/'manifest.json')['enabled'])
        with self.assertRaises(FileExistsError):build.build(first.parent)


class Protocol(unittest.TestCase):
    def setUp(self):
        self.root=self.enterContext(temporary_directory(build.ROOT/'artifacts/test-temp'))
        write(self.root/'session.json',{'session':'sample','token':'private-test-credential','port':0})
        self.mail=Mailbox(self.root)

    def test_pending_unknown_outcome_and_exact_completion(self):
        command=self.mail.enqueue('sample.action',{'amount':2},3)
        with self.assertRaisesRegex(RuntimeError,'pending'):self.mail.enqueue('sample.action',{},3)
        client=Client(self.root)
        with self.assertRaises(TimeoutError):client.wait(command['ID'],.01)
        response={'ID':command['ID'],'Session':'sample','RequestHash':command['RequestHash'],'Success':True,'Result':{'amount':2}}
        self.mail.complete(response);self.mail.complete(response)
        self.assertEqual(client.wait(1),response)
        self.assertEqual(self.mail.enqueue('next',{},4)['ID'],2)
        with self.assertRaisesRegex(ValueError,'Conflicting'):self.mail.complete({**response,'Result':None})

    def test_forged_result_and_nan_rejected(self):
        command=self.mail.enqueue('sample',{},1)
        for change in ({'ID':99},{'ID':True},{'Session':'foreign'},{'RequestHash':'wrong'},{'Success':1}):
            response={'ID':1,'Session':'sample','RequestHash':command['RequestHash'],'Success':True,**change}
            with self.assertRaises(ValueError):self.mail.complete(response)
        with self.assertRaises(ValueError):build.squirrel(float('nan'))

    def test_http_authentication_and_real_roundtrip(self):
        host=server(self.root,port=0)
        thread=threading.Thread(target=host.serve_forever,daemon=True);thread.start()
        self.addCleanup(host.server_close);self.addCleanup(host.shutdown)
        base=f'http://127.0.0.1:{host.server_port}'
        with self.assertRaises(HTTPError) as rejected:urlopen(base+'/poll?token=wrong')
        self.assertEqual(rejected.exception.code,403)
        rejected.exception.close()
        command=self.mail.enqueue('sample',{},5)
        with urlopen(base+'/poll?token=private-test-credential') as reply:self.assertEqual(json.load(reply),command)
        response={'ID':1,'Session':'sample','RequestHash':command['RequestHash'],'Success':True,'Result':{'paid':1}}
        request=Request(base+'/result?token=private-test-credential',data=json.dumps(response).encode(),headers={'Content-Type':'application/json'})
        with urlopen(request) as reply:self.assertTrue(json.load(reply)['OK'])
        self.assertEqual(Client(self.root).wait(1)['Result']['paid'],1)

    def test_native_error_rows_are_not_css_or_private_assertions(self):
        parser=Log();parser.feed('<style>.row.error{color:red}</style><div class="row info"><div class="text">[AgentBridge] FAIL fixture</div></div><div class="row error"><div class="text">Native exception</div></div>')
        self.assertEqual(parser.native_errors,1)
        self.assertIn('[AgentBridge] FAIL fixture',parser.messages)

    def test_completed_scenario_cannot_override_dirty_native_evidence(self):
        clean={'native_error_rows':0,'driver_failures':[],'all_commands_acknowledged':True,'failed_actions':[4],
               'native_log_fresh':True,'game_connection_observed':True}
        self.assertIs(require_clean(clean),clean)  # The scenario may assert an expected refusal.
        for change in ({'native_error_rows':1},{'driver_failures':['fixture stopped']},{'all_commands_acknowledged':False},
                       {'native_log_fresh':False},{'game_connection_observed':False}):
            with self.assertRaisesRegex(ValueError,'not clean'):require_clean({**clean,**change})

    def test_ready_wait_requires_fresh_heartbeat_and_requested_new_epoch(self):
        client=object.__new__(Client)
        rows=[{'Ready':True,'Epoch':3,'HostReceived':99},
              {'Ready':True,'Epoch':3,'HostReceived':101},
              {'Ready':False,'Epoch':4,'HostReceived':102},
              {'Ready':True,'Epoch':4,'HostReceived':103}]
        with patch.object(client,'status',side_effect=rows) as status, \
             patch('bb_agent_bridge.client.time.time',return_value=100), \
             patch('bb_agent_bridge.client.time.sleep'):
            self.assertEqual(client.wait_ready(after_epoch=3),rows[-1])
            self.assertEqual(status.call_count,4)

    def test_ready_wait_rejects_malformed_epoch_requirement(self):
        client=object.__new__(Client)
        for value in (True,-1,'3',3.0):
            with self.subTest(value=value),self.assertRaises(ValueError):
                client.wait_ready(after_epoch=value)


if __name__=='__main__':unittest.main()
