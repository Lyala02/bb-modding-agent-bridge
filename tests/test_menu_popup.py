"""Owned host fixtures; these do not certify a native popup or render."""
from pathlib import Path
import unittest
from unittest.mock import patch
from bb_agent_bridge import build, session
from bb_agent_bridge.client import Client
from bb_agent_bridge.files import temporary_directory, write


class PopupClient(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(temporary_directory(build.ROOT/'artifacts/test-temp'))
        write(self.root/'session.json', {'allow_msu_updates': True})
        self.client = Client(self.root)
        self.enterContext(patch.object(self.client, 'status', return_value={'Mode':'menu','Epoch':7}))

    def test_one_ack_then_read_only_settlement(self):
        rows = [{'Snapshot':'opaque','State':'Full'}, {'Requested':True,'Snapshot':'opaque'},
                {'Requested':True,'Snapshot':'opaque','Settled':False},
                {'Requested':True,'Snapshot':'opaque','Settled':True}]
        with patch.object(self.client,'call',side_effect=rows) as call, patch('bb_agent_bridge.client.time.sleep'):
            self.assertTrue(self.client.acknowledge_msu_updates()['Settled'])
        self.assertEqual([x.args[0] for x in call.call_args_list],
                         ['menu.msu_updates.inspect','menu.msu_updates.ack','menu.msu_updates.status','menu.msu_updates.status'])
        self.assertTrue(all(x.kwargs['epoch']==7 for x in call.call_args_list))

    def test_unknown_ack_outcome_never_replayed(self):
        with patch.object(self.client,'call',side_effect=[{'Snapshot':'opaque','State':'Full'},TimeoutError('lost acknowledgement')]) as call:
            with self.assertRaises(TimeoutError):self.client.acknowledge_msu_updates()
        self.assertEqual(call.call_count,2)
        self.assertEqual(call.call_args_list[-1].args[0],'menu.msu_updates.ack')

    def test_inspection_failure_never_acknowledges(self):
        for result in ({}, {'Snapshot':'opaque','State':'Small'}):
            with self.subTest(result=result), patch.object(self.client,'call',return_value=result) as call:
                with self.assertRaises(RuntimeError):self.client.acknowledge_msu_updates()
                self.assertEqual(call.call_count,1)

    def test_disabled_and_legacy_sessions_are_closed(self):
        for value in ({}, {'allow_scripts':True}, {'allow_msu_updates':False}, {'allow_msu_updates':1}):
            write(self.root/'session.json',value)
            with self.subTest(value=value), patch.object(self.client,'call') as call:
                with self.assertRaises(ValueError):self.client.acknowledge_msu_updates()
                call.assert_not_called()

    def test_stale_epoch_or_foreign_world_is_not_retried(self):
        with patch.object(self.client,'status',return_value={'Mode':'world','Owned':False,'Epoch':8}), patch.object(self.client,'call') as call:
            with self.assertRaises(RuntimeError):self.client.acknowledge_msu_updates()
            call.assert_not_called()
        with patch.object(self.client,'call',side_effect=[{'Snapshot':'opaque','State':'Full'},RuntimeError('stale epoch')]) as call:
            with self.assertRaises(RuntimeError):self.client.acknowledge_msu_updates()
            self.assertEqual(call.call_count,2)

    def test_timeout_validation_precedes_request(self):
        for timeout in (True,0,-1,float('inf'),float('nan'),'10'):
            with self.subTest(timeout=timeout),patch.object(self.client,'call') as call:
                with self.assertRaises(ValueError):self.client.acknowledge_msu_updates(timeout=timeout)
                call.assert_not_called()

    def test_late_observations_cannot_admit_or_complete(self):
        for late in ('inspect','ack','status'):
            clock=[0.0]
            def call(action,*args,**kwargs):
                if action.endswith('.'+late):clock[0]=11.0
                if action.endswith('.inspect'):return {'Snapshot':'opaque','State':'Full'}
                if action.endswith('.ack'):return {'Requested':True,'Snapshot':'opaque'}
                return {'Requested':True,'Snapshot':'opaque','Settled':True}
            with self.subTest(late=late),patch.object(self.client,'call',side_effect=call) as called,patch('bb_agent_bridge.client.time.monotonic',side_effect=lambda:clock[0]):
                with self.assertRaises(TimeoutError):self.client.acknowledge_msu_updates(timeout=10)
                self.assertEqual(called.call_count,{'inspect':1,'ack':2,'status':3}[late])


class PopupPreparation(unittest.TestCase):
    def test_flag_is_a_separate_exact_boolean(self):
        for value in (None,1,'true'):
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,'must be a boolean'):
                session.prepare(Path('unused.json'),allow_msu_updates=value)

    def test_cold_capability_defaults_to_false_and_cannot_change(self):
        with temporary_directory(build.ROOT/'artifacts/test-temp') as root:
            write(root/'session.json',{'company':'AB test'})
            (root/'win32').mkdir();(root/'win32/BattleBrothers.exe').write_bytes(b'owned fixture')
            patches = [patch('bb_agent_bridge.session.config',return_value={'game':str(root),'profile':str(root),'sq':'unused','baseline_name':'fixture'}),
                       patch('bb_agent_bridge.session.doctor',return_value={'ready':True}),
                       patch('bb_agent_bridge.session.process.require_closed')]
            with patches[0],patches[1],patches[2]:
                with self.assertRaisesRegex(ValueError,'retain the MSU update'):
                    session.prepare('unused',resume=root,allow_msu_updates=True)
                # Legacy missing flag passes capability comparison and proceeds
                # to normal setup, where this deliberately incomplete fixture stops.
                with patch('bb_agent_bridge.session.build.ROOT',root), patch('bb_agent_bridge.session.preserve.snapshot',side_effect=RuntimeError('past capability guard')):
                    with self.assertRaisesRegex(RuntimeError,'past capability guard'):
                        session.prepare('unused',resume=root)


if __name__=='__main__':unittest.main()
