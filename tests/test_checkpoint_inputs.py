"""Real-file host controls in disposable fixture roots; no real game/profile."""
import copy
import itertools
import os
from pathlib import Path
import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import zipfile
from bb_agent_bridge import build, session
from bb_agent_bridge.files import read, sha, tree, write, temporary_directory


class CheckpointInputs(unittest.TestCase):
    def setUp(self):
        self.root=self.enterContext(temporary_directory(build.ROOT/'artifacts/test-temp'))
        # Keep nested fake-session paths below Windows MAX_PATH without changing
        # the SDK's real UUID policy. The shared module also names atomic temps.
        serial=itertools.count()
        self.enterContext(patch.object(session.uuid,'uuid4',side_effect=lambda:SimpleNamespace(hex='f%05d'%next(serial))))
        self.sdk=self.root/'sdk';self.game=self.root/'fixture-game';self.profile=self.root/'fixture-profile'
        for folder in (self.sdk/'mod',self.sdk/'bb_agent_bridge',self.sdk/'native',self.game/'win32',self.game/'data',self.profile/'savegames'):folder.mkdir(parents=True)
        (self.sdk/'mod/test.nut').write_text('// fixture runtime\n',encoding='utf-8')
        (self.sdk/'bb_agent_bridge/test.py').write_text('# fixture host\n',encoding='utf-8')
        (self.sdk/'native/window_capture.cpp').write_text('// fixture capture\n',encoding='utf-8')
        (self.game/'win32/BattleBrothers.exe').write_bytes(b'not executable: host fixture')
        self.compiler=self.root/'fixture-sq.exe';self.compiler.write_bytes(b'compiler identity fixture')
        for name in ('mod_modern_hooks.zip','mod_msu.zip'):
            with zipfile.ZipFile(self.game/'data'/name,'w') as z:z.writestr('fixture.txt',name)
        (self.profile/'log.html').write_bytes(b'original log')
        (self.profile/'savegames/original.sav').write_bytes(b'original unrelated save')
        self.plugin=self.root/'plugin.nut';self.plugin.write_text('// private fixture\n',encoding='utf-8')
        self.config=self.root/'config.json';write(self.config,{'game':str(self.game),'profile':str(self.profile),'sq':str(self.compiler),'companies':['AB checkpoint B'],'baseline_name':'fixture'})
        self.enterContext(patch.object(build,'ROOT',self.sdk))
        self.enterContext(patch('bb_agent_bridge.session.process.require_closed'))
        self.enterContext(patch.object(build,'compile_package'))
        self.original_profile=tree(self.profile);self.original_mods=tree(self.game/'data')
        self.parent=self.warm()

    def warm(self,capture=False):
        parent=session.prepare(self.config,company='AB checkpoint A',plugins=[self.plugin],allow_scripts=True,allow_capture=capture)
        session.install(parent)
        names=['AB checkpoint A Before.sav','AB checkpoint A After.sav','AB checkpoint B Before.sav','AB checkpoint A_12345.sav']
        for name in names:(self.profile/'savegames'/name).write_bytes(('actual fixture save bytes '+name).encode())
        session.restore(parent)
        self.requests=[{'company':'AB checkpoint B' if name.startswith('AB checkpoint B ') else 'AB checkpoint A','name':name,'sha256':sha(parent/'owned-profile/savegames'/name)} for name in names[:3]]
        return parent

    def cold(self,**kwargs):
        args=dict(resume=self.parent,plugins=[self.plugin],allow_scripts=True,checkpoint_inputs=copy.deepcopy(self.requests));args.update(kwargs)
        return session.prepare(self.config,**args)

    def pristine(self):
        self.assertEqual(tree(self.profile),self.original_profile)
        self.assertEqual(tree(self.game/'data'),self.original_mods)
        self.assertFalse((self.game/'data/.agent-bridge.lock').exists())

    def test_three_inputs_two_companies_journal_and_restore(self):
        child=self.cold();state=read(child/'session.json')
        self.assertNotIn('resume',state);self.assertEqual(len(state['resume_inputs']),3)
        self.assertNotEqual(state['bridge_sha256'],read(self.parent/'session.json')['bridge_sha256'])
        for i,row in enumerate(state['resume_inputs']):
            self.assertEqual(row['prepared_relative'],'checkpoint-inputs/%03d.sav'%i)
            self.assertEqual(sha(child/row['prepared_relative']),row['sha256'])
        original_copy=session._copy_checkpoint_exclusive;calls=[]
        def inspected(source,destination,expected):
            journal=read(child/'install.json')['profile_inputs'];self.assertEqual(len(journal),3)
            self.assertEqual(journal[len(calls)]['state'],'copying')
            self.assertTrue(all('destination' in r for r in journal))
            calls.append(destination.name);return original_copy(source,destination,expected)
        with patch.object(session,'_copy_checkpoint_exclusive',side_effect=inspected):session.install(child)
        self.assertEqual(len(calls),3);self.assertTrue(all(r['state']=='installed' for r in read(child/'install.json')['profile_inputs']))
        for row in state['resume_inputs']:self.assertEqual(sha(self.profile/'savegames'/row['name']),row['sha256'])
        session.restore(child);self.pristine()
        for row in state['resume_inputs']:self.assertEqual(sha(child/'owned-profile/savegames'/row['name']),row['sha256'])

    def test_legacy_named_and_native_schema_unchanged(self):
        for kwargs,name in [({'checkpoint':'Before'},'AB checkpoint A Before.sav'),({'checkpoint_file':'AB checkpoint A_12345.sav'},'AB checkpoint A_12345.sav')]:
            child=session.prepare(self.config,resume=self.parent,plugins=[self.plugin],allow_scripts=True,**kwargs)
            state=read(child/'session.json');self.assertNotIn('resume_inputs',state);self.assertNotIn('resume_parent',state)
            self.assertEqual(state['resume'],{'name':name,'sha256':sha(self.parent/'owned-profile/savegames'/name),'parent_manifest_sha256':sha(self.parent/'session.json')})
            self.assertEqual(sha(child/'checkpoint-input.sav'),state['resume']['sha256'])
            session.install(child);journal=read(child/'install.json');self.assertEqual(set(journal),{'packages','profile_input'});self.assertEqual(journal['profile_input'],state['resume'])
            session.restore(child);self.pristine()

    def test_legacy_parent_host_responsibility_is_unchanged(self):
        parent=read(self.parent/'session.json');parent['host_source']={'legacy':'different'};write(self.parent/'session.json',parent)
        child=session.prepare(self.config,resume=self.parent,checkpoint='Before',plugins=[self.plugin],allow_scripts=True)
        self.assertIn('resume',read(child/'session.json'))
        with self.assertRaisesRegex(ValueError,'host_source'):self.cold()
        self.pristine()

    def test_selectors_and_record_bounds(self):
        for extra in ({'resume':None},{'checkpoint':'Before'},{'checkpoint_file':'AB checkpoint A_12345.sav'},{'checkpoint_inputs':[]},{'checkpoint_inputs':[{}]*33},{'checkpoint_inputs':'file'}):
            with self.subTest(extra=extra),self.assertRaises(ValueError):self.cold(**extra)
        self.pristine()

    def test_names_company_hash_and_duplicate_refusals(self):
        variants=[{'name':'../escape.sav'},{'name':'C:\\escape.sav'},{'name':'AB checkpoint A bad?.sav'},{'name':'AB checkpoint A Before.txt'},{'name':'AB checkpoint A NUL.sav'},{'name':'AB checkpoint A tail..sav'},
                  {'name':'AB checkpoint A '+('é'*26)+'.sav'},{'company':'Foreign'},{'sha256':'not a digest'},{'source':'arbitrary'}]
        for changed in variants:
            requests=copy.deepcopy(self.requests);requests[0].update(changed)
            with self.subTest(changed=changed),self.assertRaises(ValueError):self.cold(checkpoint_inputs=requests)
        duplicate=copy.deepcopy(self.requests);duplicate.append({**duplicate[0],'name':'AB checkpoint A before.sav'})
        with self.assertRaisesRegex(ValueError,'Duplicate'):self.cold(checkpoint_inputs=duplicate)
        self.pristine()

    def test_third_invalid_source_has_zero_protected_effects(self):
        source=self.parent/'owned-profile/savegames'/self.requests[2]['name'];source.write_bytes(b'changed')
        with patch.object(session.preserve,'install') as install,patch.object(session,'_copy_checkpoint_exclusive') as copy_file:
            with self.assertRaisesRegex(ValueError,'pinned'):self.cold()
            install.assert_not_called();copy_file.assert_not_called()
        self.pristine()

    def test_maximum_collection_stages_32_real_files(self):
        requests=[]
        for i in range(32):
            name='AB checkpoint A Check%02d.sav'%i;source=self.parent/'owned-profile/savegames'/name;source.write_bytes(('checkpoint %d'%i).encode())
            requests.append({'company':'AB checkpoint A','name':name,'sha256':sha(source)})
        child=self.cold(checkpoint_inputs=requests);self.assertEqual(len(read(child/'session.json')['resume_inputs']),32)
        session.install(child);session.restore(child);self.pristine()

    def test_ambiguous_company_prefix_and_alias_refuse(self):
        value=read(self.config);value['companies'].append('AB checkpoint A Extra');write(self.config,value)
        rows=copy.deepcopy(self.requests);rows[0]['name']='AB checkpoint A Extra Before.sav'
        with self.assertRaisesRegex(ValueError,'ambiguous'):self.cold(checkpoint_inputs=rows)
        value['companies']=['ab checkpoint a'];write(self.config,value)
        with self.assertRaisesRegex(ValueError,'ambiguous'):self.cold()
        self.pristine()

    def test_duplicate_plugin_sources_do_not_hide_in_manifest_map(self):
        with self.assertRaisesRegex(ValueError,'duplicate sources'):self.cold(plugins=[self.plugin,self.plugin])
        self.pristine()

    def test_missing_empty_and_directory_sources(self):
        source=self.parent/'owned-profile/savegames'/self.requests[0]['name'];original=source.read_bytes()
        source.unlink()
        with self.assertRaisesRegex(ValueError,'nonempty'):self.cold()
        source.write_bytes(b'')
        with self.assertRaisesRegex(ValueError,'nonempty'):self.cold()
        source.unlink();source.mkdir()
        with self.assertRaisesRegex(ValueError,'nonempty'):self.cold()
        source.rmdir();source.write_bytes(original);self.pristine()

    def test_current_source_and_staged_hashes_checked_before_install(self):
        for location in ('parent','staged'):
            with self.subTest(location=location):
                child=self.cold();row=read(child/'session.json')['resume_inputs'][2]
                source=self.parent/'owned-profile/savegames'/row['name'] if location=='parent' else child/row['prepared_relative']
                original=source.read_bytes();source.write_bytes(b'changed after preparation')
                with patch.object(session.preserve,'install') as install:
                    with self.assertRaises(ValueError):session.install(child)
                    install.assert_not_called()
                source.write_bytes(original);self.pristine()

    def test_parent_host_runtime_allowlist_capabilities_and_baseline(self):
        path=self.parent/'session.json';original=read(path)
        for key,value in [('host_source',{}),('runtime_source',{}),('companies',['AB checkpoint A']),('allow_scripts',False),('allow_capture',True),('baseline_sha256','changed'),('exclude_packages',['other.zip'])]:
            with self.subTest(key=key):
                changed=copy.deepcopy(original);changed[key]=value;write(path,changed)
                with self.assertRaises(ValueError):self.cold()
                write(path,original);self.pristine()

    def test_actual_parent_build_doctor_and_restoration_are_pinned(self):
        for relative in ('build/mod_agent_bridge.zip','build/manifest.json','doctor.json','restored.json'):
            path=self.parent/relative;original=path.read_bytes()
            with self.subTest(path=relative):
                if path.suffix=='.zip':path.write_bytes(b'changed built bytes')
                else:
                    value=read(path)
                    if relative=='build/manifest.json':value['plugins']={'other':'changed'}
                    elif relative=='doctor.json':value['installed_packages']={}
                    else:value['temporary_packages_removed']=False
                    write(path,value)
                with self.assertRaises(ValueError):self.cold()
                path.write_bytes(original);self.pristine()

    def test_parent_metadata_must_match_actual_packaged_config_and_plugins(self):
        path=self.parent/'session.json';original=read(path);config=read(self.config)
        for key,value,kwargs in [('allow_scripts',False,{'allow_scripts':False}),
                                 ('allow_msu_updates',True,{'allow_msu_updates':True}),
                                 ('companies',original['companies']+['AB checkpoint C'],{}),
                                 ('plugins',[str(self.root/'different-plugin.nut')],{})]:
            with self.subTest(key=key):
                changed=copy.deepcopy(original);changed[key]=value;write(path,changed)
                if key=='companies':write(self.config,{**config,'companies':config['companies']+['AB checkpoint C']})
                with self.assertRaisesRegex(ValueError,'packaged config/plugin|plugin metadata'):self.cold(**kwargs)
                write(path,original);write(self.config,config);self.pristine()

    def test_parent_actual_packaged_source_and_plugin_bytes_match_recorded_hashes(self):
        package=self.parent/'build/mod_agent_bridge.zip';manifest_path=self.parent/'build/manifest.json';state_path=self.parent/'session.json'
        original_package=package.read_bytes();original_manifest=read(manifest_path);original_state=read(state_path)
        for member in ('test.nut','agent_bridge_plugins/plugin_000.nut'):
            with self.subTest(member=member):
                with zipfile.ZipFile(package) as archive:payload={name:archive.read(name) for name in archive.namelist()}
                payload[member]=b'// bytes disagree with recorded source/plugin hash\n'
                with zipfile.ZipFile(package,'w') as archive:
                    for name,raw in payload.items():archive.writestr(name,raw)
                digest=sha(package);write(manifest_path,{**original_manifest,'package_sha256':digest});write(state_path,{**original_state,'bridge_sha256':digest})
                with self.assertRaisesRegex(ValueError,'packaged source/plugin'):self.cold()
                package.write_bytes(original_package);write(manifest_path,original_manifest);write(state_path,original_state);self.pristine()

    def test_current_compiler_change_refuses_before_lock_or_install(self):
        child=self.cold();original=self.compiler.read_bytes();self.compiler.write_bytes(b'changed compiler after preparation')
        with patch.object(session.preserve,'install') as install:
            with self.assertRaisesRegex(ValueError,'installation/compiler'):session.install(child)
            install.assert_not_called()
        self.compiler.write_bytes(original);self.pristine()

    def test_unrestored_parent_refuses(self):
        path=self.parent/'restored.json';path.rename(path.with_suffix('.held'))
        with self.assertRaisesRegex(ValueError,'nonempty'):self.cold()
        self.pristine()

    def test_parent_metadata_and_child_build_change_after_prepare_refuse(self):
        for owner,relative in [('parent','session.json'),('child','build/manifest.json')]:
            child=self.cold();path=(self.parent if owner=='parent' else child)/relative;original=path.read_bytes();path.write_bytes(original+b'\n')
            with self.subTest(owner=owner),patch.object(session.preserve,'install') as install:
                with self.assertRaises(ValueError):session.install(child)
                install.assert_not_called()
            path.write_bytes(original);self.pristine()

    def test_current_baseline_change_refuses_before_lock_or_install(self):
        child=self.cold();path=self.game/'data/mod_msu.zip';original=path.read_bytes();path.write_bytes(b'changed current framework')
        with patch.object(session.preserve,'install') as install:
            with self.assertRaises(ValueError):session.install(child)
            install.assert_not_called()
        self.assertFalse((self.game/'data/.agent-bridge.lock').exists());self.assertEqual(path.read_bytes(),b'changed current framework')
        path.write_bytes(original);self.pristine()

    def test_existing_destination_and_case_alias_untouched(self):
        child=self.cold();path=self.profile/'savegames'/'AB checkpoint A before.sav';path.write_bytes(b'existing unrelated bytes')
        with patch.object(session.preserve,'install') as install:
            with self.assertRaisesRegex(ValueError,'exists'):session.install(child)
            install.assert_not_called()
        self.assertEqual(path.read_bytes(),b'existing unrelated bytes');path.unlink();self.pristine()

    def test_late_destination_creation_never_overwrites(self):
        child=self.cold();original_copy=session._copy_checkpoint_exclusive;collided=[]
        def collide(source,destination,expected):
            destination.write_bytes(b'late-created owned-name collision');collided.append(destination)
            return original_copy(source,destination,expected)
        with patch.object(session,'_copy_checkpoint_exclusive',side_effect=collide):
            with self.assertRaises(FileExistsError):session.install(child)
        self.assertEqual(collided[0].read_bytes(),b'late-created owned-name collision')
        self.assertTrue((self.game/'data/.agent-bridge.lock').exists())
        session.restore(child);self.assertEqual((child/'owned-profile/savegames'/collided[0].name).read_bytes(),b'late-created owned-name collision');self.pristine()

    def test_partial_second_input_is_journaled_preserved_and_restored(self):
        child=self.cold();original_copy=session._copy_checkpoint_exclusive;calls=[]
        def interrupt(source,destination,expected):
            calls.append(destination)
            if len(calls)==2:
                with destination.open('xb') as out:out.write(b'partial native input')
                raise OSError('Injected input-copy interruption')
            return original_copy(source,destination,expected)
        with patch.object(session,'_copy_checkpoint_exclusive',side_effect=interrupt):
            with self.assertRaisesRegex(OSError,'interruption'):session.install(child)
        self.assertEqual([r['state'] for r in read(child/'install.json')['profile_inputs']],['installed','copying','pending'])
        self.assertTrue((self.game/'data/.agent-bridge.lock').exists());self.assertFalse((self.profile/'savegames'/self.requests[2]['name']).exists())
        session.restore(child);self.pristine()
        self.assertEqual((child/'owned-profile/savegames'/self.requests[1]['name']).read_bytes(),b'partial native input')
        self.assertEqual(sha(child/'owned-profile/savegames'/self.requests[0]['name']),self.requests[0]['sha256'])

    def test_unknown_new_profile_file_stops_restore_before_overwrite(self):
        child=self.cold();session.install(child);(self.profile/'log.html').write_bytes(b'changed native log')
        foreign=self.profile/'savegames/foreign.sav';foreign.write_bytes(b'foreign');before=tree(self.profile)
        with self.assertRaisesRegex(ValueError,'Unknown new profile'):session.restore(child)
        self.assertEqual(tree(self.profile),before);self.assertTrue((self.game/'data/.agent-bridge.lock').exists())
        foreign.unlink();session.restore(child);self.pristine()

    def test_source_directory_link_or_junction_refuses(self):
        source=self.parent/'owned-profile/savegames';held=source.with_name('held-savegames');source.rename(held)
        try:os.symlink(held,source,target_is_directory=True)
        except (OSError,NotImplementedError):
            if os.name!='nt':raise
            result=subprocess.run(['cmd','/c','mklink','/J',str(source),str(held)],capture_output=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        with self.assertRaisesRegex(ValueError,'links/reparse'):self.cold()
        self.pristine()

    def test_private_path_helper_refuses_escape(self):
        for relative in ('../outside.sav',str(self.root/'outside.sav')):
            with self.subTest(relative=relative),self.assertRaisesRegex(ValueError,'owned root'):session._checkpoint_path(self.parent,relative)

    def test_capture_contract_allows_per_session_binary_differences(self):
        def capture(output):
            output.mkdir(parents=True);path=output/'capture.exe';path.write_bytes(str(output).encode())
            return {'path':str(path),'sha256':sha(path),'source_sha256':sha(self.sdk/'native/window_capture.cpp'),'compiler_sha256':'fixture compiler contract','sdk':'fixture SDK'}
        with patch('bb_agent_bridge.capture.build_helper',side_effect=capture):
            self.parent=self.warm(capture=True);child=self.cold(allow_capture=True)
        a=read(self.parent/'session.json')['capture_helper'];b=read(child/'session.json')['capture_helper']
        self.assertNotEqual(a['sha256'],b['sha256']);session.install(child);session.restore(child);self.pristine()
        with patch('bb_agent_bridge.capture.build_helper',side_effect=capture):child=self.cold(allow_capture=True)
        Path(read(child/'session.json')['capture_helper']['path']).write_bytes(b'changed helper')
        with self.assertRaisesRegex(ValueError,'capture helper changed'):session.install(child)
        self.pristine()


if __name__=='__main__':unittest.main()
