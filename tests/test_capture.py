"""Host capture boundaries with fake frames; never captures a desktop or starts a game."""
from pathlib import Path
import json
import struct
import subprocess
import time
import unittest
from unittest.mock import patch
import zlib
from bb_agent_bridge import build,capture
from bb_agent_bridge.files import temporary_directory,write,read,sha


def png(width=320,height=200):
    def chunk(kind,data):
        return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
    rows=b''.join(b'\0'+bytes([x%256,80,40])*width for x in range(height))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.root=self.enterContext(temporary_directory(build.ROOT/'artifacts/test-temp'))
        game=self.root/'game';(game/'data').mkdir(parents=True)
        self.exe=game/'win32/BattleBrothers.exe'
        self.session=self.root/'session';self.session.mkdir()
        helper=self.session/'capture-tool/window_capture.exe';helper.parent.mkdir();helper.write_bytes(b'owned helper')
        self.config={'session':'test-capture','game':str(game),'allow_capture':True,'host_source':{'fixed':'source'},
            'capture_helper':{'path':str(helper),'sha256':sha(helper),'source_sha256':sha(build.ROOT/'native/window_capture.cpp')}}
        write(self.session/'session.json',self.config);write(self.session/'install.json',{})
        write(game/'data/.agent-bridge.lock',{'session':'test-capture','root':str(self.session)})
        write(self.session/'launched.json',{'verified_processes':[{'pid':42,'created':100.0,'created_ticks':1234}]})
        self.state={'Session':'test-capture','Epoch':1,'Mode':'world','Company':'AB Capture','HostReceived':time.time()}
        write(self.session/'game-status.json',self.state)
        self.binding={'pid':42,'hwnd':56,'ticks':1234,'exe':str(self.exe.resolve())}
        self.enterContext(patch.object(build,'host_sources',return_value={'fixed':'source'}))
        self.enterContext(patch.object(capture,'_process',return_value={'exe':str(self.exe.resolve()),'ticks':1234,'created':100.0}))
        self.enterContext(patch.object(capture,'_windows',return_value=[56]))

    def backend(self,helper,binding,path,timeout):
        self.assertEqual(binding,self.binding);path.write_bytes(png())
        return {'width':320,'height':200,'frames':1,'clientOnly':True,'backend':'windows-graphics-capture-window'}

    def test_fresh_game_only_png_has_hash_context_and_unique_path(self):
        with patch.object(capture,'_run_helper',side_effect=self.backend) as helper:
            a=capture.capture(self.session,label='Record');b=capture.capture(self.session,label='Record')
        self.assertEqual(helper.call_count,2);self.assertNotEqual(a['path'],b['path'])
        self.assertEqual(a['before']['Epoch'],1);self.assertEqual(a['sha256'],sha(a['path']))
        self.assertTrue(Path(a['path']).is_relative_to(self.session/'captures'))
        self.assertEqual(read(Path(a['path']).parent/'capture.json')['status'],'captured')

    def test_capture_is_explicitly_opted_in(self):
        self.config['allow_capture']=False;write(self.session/'session.json',self.config)
        with patch.object(capture,'_run_helper') as helper:
            with self.assertRaises(PermissionError):capture.capture(self.session)
        helper.assert_not_called()

    def test_restored_session_is_refused_before_capture(self):
        write(self.session/'restored.json',{})
        with self.assertRaisesRegex(ValueError,'current installed'):capture.capture(self.session)

    def test_foreign_installation_lock_is_refused(self):
        write(Path(self.config['game'])/'data/.agent-bridge.lock',{'session':'other','root':str(self.session)})
        with self.assertRaisesRegex(ValueError,'no longer owns'):capture.capture(self.session)

    def test_changed_host_or_helper_is_refused(self):
        with patch.object(build,'host_sources',return_value={'changed':'host'}):
            with self.assertRaisesRegex(ValueError,'host sources changed'):capture.capture(self.session)
        Path(self.config['capture_helper']['path']).write_bytes(b'replaced')
        with self.assertRaisesRegex(ValueError,'helper changed'):capture.capture(self.session)

    def test_pid_reuse_or_foreign_image_is_refused(self):
        for value in ({'exe':str(self.exe),'created':101.0,'ticks':1234},
                      {'exe':str(self.root/'other.exe'),'created':100.0,'ticks':1234},
                      {'exe':str(self.exe),'created':100.0,'ticks':4321}):
            with self.subTest(value=value),patch.object(capture,'_process',return_value=value):
                with self.assertRaisesRegex(ValueError,'PID was reused'):capture.capture(self.session)

    def test_missing_ambiguous_and_unrecorded_windows_are_refused(self):
        for windows in ([],[56,57]):
            with patch.object(capture,'_windows',return_value=windows):
                with self.assertRaisesRegex(ValueError,'exactly one'):capture.capture(self.session)
        write(self.session/'launched.json',{'pid':42})
        with self.assertRaisesRegex(ValueError,'exactly one'):capture.capture(self.session)

    def test_stale_or_foreign_heartbeat_is_refused(self):
        for key,value in [('HostReceived',time.time()-30),('Session','other')]:
            changed=dict(self.state);changed[key]=value;write(self.session/'game-status.json',changed)
            with self.subTest(key=key),self.assertRaises((TimeoutError,ValueError)):capture.capture(self.session)

    def test_context_change_retains_failure_without_qualified_receipt(self):
        def changing(*args):
            result=self.backend(*args);state=dict(self.state);state['Epoch']=2
            write(self.session/'game-status.json',state);return result
        with patch.object(capture,'_run_helper',side_effect=changing):
            with self.assertRaisesRegex(ValueError,'context changed'):capture.capture(self.session)
        self.assertEqual(len(list((self.session/'captures').glob('*/failed.json'))),1)
        self.assertFalse(list((self.session/'captures').glob('*/capture.json')))

    def test_truncated_bad_checksum_and_false_backend_are_refused(self):
        self.assertEqual(capture._png_size(png()),(320,200))
        for raw in (png()[:-4],png()[:20]+b'x'+png()[21:],png()+b'extra',b'not a PNG'):
            with self.assertRaises(ValueError):capture._png_size(raw)
        def wrong(*args):
            result=self.backend(*args);result['backend']='desktop';return result
        with patch.object(capture,'_run_helper',side_effect=wrong):
            with self.assertRaisesRegex(ValueError,'backend receipt'):capture.capture(self.session)

    def test_timeout_fails_without_driver_action_or_image_acceptance(self):
        with patch.object(capture,'_run_helper',side_effect=subprocess.TimeoutExpired('owned helper',1)):
            with self.assertRaises(subprocess.TimeoutExpired):capture.capture(self.session)
        self.assertEqual(len(list((self.session/'captures').glob('*/failed.json'))),1)

    def test_labels_and_timeout_cannot_address_other_files(self):
        for label in ('../escape','a/b','a\\b','NUL','A'*65):
            with self.assertRaises(ValueError):capture.capture(self.session,label=label)
        for timeout in (0,16,True,float('nan')):
            with self.assertRaises(ValueError):capture.capture(self.session,timeout=timeout)


if __name__=='__main__':unittest.main()
