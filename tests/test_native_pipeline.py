"""Host-only native pipeline closure tests; never starts a game."""
from pathlib import Path
import importlib.util
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

BRIDGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BRIDGE))
spec = importlib.util.spec_from_file_location('native_pipeline_under_test', BRIDGE / 'tools/native_pipeline.py')
pipeline = importlib.util.module_from_spec(spec); spec.loader.exec_module(pipeline)


def status(mode='world', ready=False, owned=True, epoch=5):
    return {'Mode': mode, 'Ready': ready, 'Owned': owned, 'Epoch': epoch}


FINISH = {'Mode': 'world', 'Owned': True, 'Epoch': 5, 'Ready': False,
          'GameOver': True, 'ExitRequested': False, 'Loading': False,
          'Visible': True, 'Animating': False, 'QuitListener': True}


class FakeClient:
    def __init__(self, statuses=None, observations=None, quit_error=None):
        self.statuses = list(statuses or [status(), status('menu', epoch=6)])
        self.observations = list(observations or [FINISH])
        self.requests = []
        self.quit_error = quit_error

    def status(self):
        if len(self.statuses) > 1:
            return self.statuses.pop(0)
        return self.statuses[0]

    def call(self, action, *, epoch, timeout):
        self.requests.append((action, epoch))
        return {'Requested': True}

    def script(self, code, *, epoch, timeout):
        self.requests.append(('probe' if code == pipeline.FINISH_PROBE else 'finish-quit', epoch))
        if code == pipeline.FINISH_PROBE:
            if len(self.observations) > 1:
                return self.observations.pop(0)
            return self.observations[0]
        if self.quit_error:
            raise self.quit_error
        return {'Requested': True, 'Route': 'native-finish-quit'}


class ExitTests(unittest.TestCase):
    def setUp(self):
        self.clock = 0
        self.monotonic = patch.object(pipeline.time, 'monotonic', side_effect=self.tick)
        self.sleep = patch.object(pipeline.time, 'sleep')
        self.monotonic.start(); self.sleep.start()
        self.addCleanup(self.monotonic.stop); self.addCleanup(self.sleep.stop)

    def tick(self):
        self.clock += .5
        return self.clock

    def test_idle_world_keeps_existing_action(self):
        c = FakeClient([status(ready=True), status('menu', epoch=6)])
        r = pipeline.close_campaign(c, allow_scripts=False)
        self.assertEqual(r['Route'], 'campaign.exit')
        self.assertEqual(c.requests, [('campaign.exit', 5)])

    def test_native_finish_uses_callback_once_without_idle_exit(self):
        c = FakeClient()
        r = pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(r, {'Route': 'native-finish-quit', 'SourceEpoch': 5, 'MenuEpoch': 6})
        self.assertEqual(c.requests, [('probe', 5), ('finish-quit', 5)])

    def test_stale_ready_heartbeat_uses_actual_native_finish(self):
        c = FakeClient([status(ready=True), status('menu', epoch=6)])
        r = pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(r['Route'], 'native-finish-quit')
        self.assertEqual(c.requests, [('probe', 5), ('finish-quit', 5)])

    def test_opted_in_idle_exit_uses_fresh_native_readiness(self):
        c = FakeClient([status(ready=False), status('menu', epoch=6)],
                       [dict(FINISH, Ready=True, GameOver=False, Visible=False)])
        r = pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(r['Route'], 'campaign.exit')
        self.assertEqual(c.requests, [('probe', 5), ('campaign.exit', 5)])

    def test_native_epoch_change_refuses_before_exit(self):
        c = FakeClient(observations=[dict(FINISH, Epoch=6)])
        with self.assertRaisesRegex(RuntimeError, 'source world/epoch'):
            pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(c.requests, [('probe', 5)])

    def test_native_ownership_change_refuses_before_exit(self):
        c = FakeClient(observations=[dict(FINISH, Owned=False)])
        with self.assertRaisesRegex(RuntimeError, 'source world/epoch'):
            pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(c.requests, [('probe', 5)])

    def test_menu_needs_no_campaign_request(self):
        c = FakeClient([status('menu')])
        self.assertEqual(pipeline.close_campaign(c, allow_scripts=False),
                         {'Route': 'already-menu', 'MenuEpoch': 5})
        self.assertEqual(c.requests, [])

    def test_scripts_disabled_refuses_before_dispatch(self):
        c = FakeClient()
        with self.assertRaisesRegex(RuntimeError, 'opted-in scripts'):
            pipeline.close_campaign(c, allow_scripts=False)
        self.assertEqual(c.requests, [])

    def test_foreign_world_refuses_without_request(self):
        c = FakeClient([status(owned=False)])
        with self.assertRaises(RuntimeError):
            pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(c.requests, [])

    def test_tactical_mode_refuses_without_request(self):
        c = FakeClient([status('tactical')])
        with self.assertRaises(RuntimeError):
            pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(c.requests, [])

    def test_non_finish_modal_is_not_bypassed(self):
        c = FakeClient(observations=[dict(FINISH, GameOver=False)])
        with self.assertRaisesRegex(RuntimeError, 'non-finish modal'):
            pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(c.requests, [('probe', 5)])

    def test_animation_waits_before_single_callback(self):
        c = FakeClient(observations=[dict(FINISH, Animating=True), FINISH])
        pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(c.requests, [('probe', 5), ('probe', 5), ('finish-quit', 5)])

    def test_missing_native_listener_is_not_substituted(self):
        c = FakeClient(observations=[dict(FINISH, QuitListener=False)])
        with self.assertRaisesRegex(RuntimeError, 'listener'):
            pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(c.requests, [('probe', 5)])

    def test_prior_native_exit_is_observed_without_second_effect(self):
        c = FakeClient(observations=[dict(FINISH, ExitRequested=True)])
        r = pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(r['Route'], 'native-exit-already-requested')
        self.assertEqual(c.requests, [('probe', 5)])

    def test_unknown_finish_outcome_is_not_replayed(self):
        c = FakeClient(quit_error=TimeoutError('pending original ID'))
        with self.assertRaisesRegex(TimeoutError, 'pending original ID'):
            pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(c.requests, [('probe', 5), ('finish-quit', 5)])

    def test_native_guard_rejection_is_not_replayed(self):
        c = FakeClient(quit_error=RuntimeError('stale native finish'))
        with self.assertRaisesRegex(RuntimeError, 'stale native finish'):
            pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(c.requests, [('probe', 5), ('finish-quit', 5)])

    def test_waiting_for_menu_never_reissues_quit(self):
        c = FakeClient([status()])
        with self.assertRaisesRegex(TimeoutError, 'without replay'):
            pipeline.close_campaign(c, allow_scripts=True, timeout=2)
        self.assertEqual(c.requests, [('probe', 5), ('finish-quit', 5)])

    def test_unsettled_finish_times_out_without_effect(self):
        c = FakeClient(observations=[dict(FINISH, Visible=False)])
        with self.assertRaises(TimeoutError):
            pipeline.close_campaign(c, allow_scripts=True, timeout=2)
        self.assertTrue(c.requests)
        self.assertTrue(all(name == 'probe' for name, _ in c.requests))

    def test_late_readonly_probe_cannot_admit_quit(self):
        c = FakeClient()
        original = c.script
        def slow(code, **kwargs):
            value = original(code, **kwargs)
            self.clock += 10
            return value
        c.script = slow
        with self.assertRaisesRegex(TimeoutError, 'before another request'):
            pipeline.close_campaign(c, allow_scripts=True, timeout=2)
        self.assertEqual(c.requests, [('probe', 5)])


    def test_old_menu_heartbeat_waits_for_new_source_epoch(self):
        c = FakeClient([status(), status('menu', epoch=4), status('menu', epoch=6)])
        result = pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(result, {'Route': 'native-finish-quit', 'SourceEpoch': 5, 'MenuEpoch': 6})
        self.assertEqual(c.requests, [('probe', 5), ('finish-quit', 5)])

    def test_same_epoch_menu_heartbeat_waits_for_new_source_epoch(self):
        c = FakeClient([status(), status('menu', epoch=5), status('menu', epoch=6)])
        result = pipeline.close_campaign(c, allow_scripts=True)
        self.assertEqual(result, {'Route': 'native-finish-quit', 'SourceEpoch': 5, 'MenuEpoch': 6})
        self.assertEqual(c.requests, [('probe', 5), ('finish-quit', 5)])

    def test_only_old_menu_heartbeat_times_out_without_replaying_quit(self):
        c = FakeClient([status(), status('menu', epoch=4)])
        with self.assertRaisesRegex(TimeoutError, 'without replay'):
            pipeline.close_campaign(c, allow_scripts=True, timeout=3)
        self.assertEqual(c.requests, [('probe', 5), ('finish-quit', 5)])

    def test_only_same_epoch_menu_heartbeat_times_out_without_replaying_quit(self):
        c = FakeClient([status(), status('menu', epoch=5)])
        with self.assertRaisesRegex(TimeoutError, 'without replay'):
            pipeline.close_campaign(c, allow_scripts=True, timeout=3)
        self.assertEqual(c.requests, [('probe', 5), ('finish-quit', 5)])


class ApplicationExitTests(unittest.TestCase):
    def close(self,*,ack=None,error=None,wait_error=None):
        calls=[]
        class Client:
            def call(self,action):
                calls.append(action)
                if error is not None:raise error
                return {'Requested':True} if ack is None else ack
        class Handle:
            def begin_close(self):calls.append('begin-close')
            def wait(self,*,timeout):
                calls.append(('wait',timeout))
                if wait_error is not None:raise wait_error
                return 0
        return calls,Client(),Handle()

    def test_normal_quit_acknowledges_before_short_close_lifecycle(self):
        calls,client,handle=self.close()
        self.assertEqual(pipeline.close_application(client,handle),0)
        self.assertEqual(calls,['application.quit','begin-close',('wait',30)])

    def test_unknown_quit_does_not_release_startup_or_replay(self):
        calls,client,handle=self.close(error=TimeoutError('Original quit pending'))
        with self.assertRaisesRegex(TimeoutError,'Original quit pending'):
            pipeline.close_application(client,handle)
        self.assertEqual(calls,['application.quit'])

    def test_unexpected_quit_acknowledgement_does_not_certify_closure(self):
        for acknowledgement in ({},{'Requested':False},{'Requested':True,'Other':1}):
            with self.subTest(acknowledgement=acknowledgement):
                calls,client,handle=self.close(ack=acknowledgement)
                with self.assertRaisesRegex(RuntimeError,'Unexpected application Quit'):
                    pipeline.close_application(client,handle)
                self.assertEqual(calls,['application.quit'])

    def test_live_process_timeout_is_retained_without_replaying_quit(self):
        calls,client,handle=self.close(wait_error=subprocess.TimeoutExpired('owned game',30))
        with self.assertRaises(subprocess.TimeoutExpired):
            pipeline.close_application(client,handle)
        self.assertEqual(calls,['application.quit','begin-close',('wait',30)])


class LaunchAndRestore(unittest.TestCase):
    def test_failure_recovery_keeps_termination_result_separate(self):
        handle=SimpleNamespace(poll=lambda: None,terminate_and_wait=lambda: 1)
        root=Path('session')
        with patch.object(pipeline,'write') as write:
            self.assertEqual(pipeline.recover_failed_process(root,handle),
                             {'termination_requested':True,'exit_code':1})
        self.assertEqual(write.call_args.args[0],root/'failure-process-cleanup.json')

    def test_unsettled_recovery_is_recorded_and_live_process_prevents_restore(self):
        def wait():raise subprocess.TimeoutExpired('owned game',75)
        handle=SimpleNamespace(poll=lambda: None,terminate_and_wait=wait)
        root=Path('session')
        with patch.object(pipeline,'write'), patch.object(pipeline.session,'restore') as restore:
            receipt=pipeline.recover_failed_process(root,handle)
            pipeline.restore_closed_session(root,handle)
        self.assertTrue(receipt['termination_requested'])
        self.assertIsNone(receipt['exit_code'])
        self.assertEqual(receipt['error']['type'],'TimeoutExpired')
        restore.assert_not_called()

    def test_unknown_process_is_neither_terminated_nor_restored(self):
        def poll():raise ValueError('Foreign image/window')
        handle=SimpleNamespace(poll=poll,terminate_and_wait=lambda:self.fail('Unexpected termination'))
        root=Path('session')
        with patch.object(pipeline,'write'), patch.object(pipeline.session,'restore') as restore:
            receipt=pipeline.recover_failed_process(root,handle)
            with self.assertRaisesRegex(ValueError,'Foreign image'):
                pipeline.restore_closed_session(root,handle)
        self.assertFalse(receipt['termination_requested'])
        self.assertEqual(receipt['error']['type'],'ValueError')
        restore.assert_not_called()

    def test_launch_refresh_retains_start_and_uses_verified_game_pid(self):
        class Handle:
            started = 100.0
            parent = SimpleNamespace(pid=41, poll=lambda: 53)
            pid = 41
            handles = {}
            connected_game = None

        handle = Handle()
        with patch.object(pipeline, 'write') as write:
            pipeline.record_launch(Path('session'), handle)
            self.assertEqual(write.call_args.args[1]['launch_started'], 100.0)
            self.assertIsNone(write.call_args.args[1]['game_pid'])
            handle.pid = 42
            handle.connected_game = SimpleNamespace(pid=42, created=101.0, created_ticks=999, poll=lambda: None)
            handle.handles = {42: handle.connected_game}
            pipeline.record_launch(Path('session'), handle)
        receipt = write.call_args.args[1]
        self.assertEqual(receipt['launch_started'], 100.0)
        self.assertEqual((receipt['launcher_pid'], receipt['game_pid']), (41, 42))
        self.assertEqual(receipt['launcher_exit_code'],53)
        self.assertIsNone(receipt['game_exit_code'])
        self.assertEqual(receipt['verified_processes'][0]['created_ticks'], 999)

    def test_evidence_failure_cannot_skip_verified_restore(self):
        root = Path('session')
        handle = SimpleNamespace(poll=lambda: 0)
        with (patch.object(Path, 'exists', lambda path: path.name in {'install.json', 'log.html'}),
              patch.object(pipeline, 'read', return_value={'profile': 'profile'}),
              patch.object(pipeline.evidence, 'collect', side_effect=PermissionError('log unavailable')),
              patch.object(pipeline.session, 'restore') as restore):
            with self.assertRaisesRegex(PermissionError, 'log unavailable'):
                pipeline.restore_closed_session(root, handle)
            restore.assert_called_once_with(root)

    def test_game_still_open_is_not_restored(self):
        with patch.object(pipeline.session, 'restore') as restore:
            pipeline.restore_closed_session(Path('session'), SimpleNamespace(poll=lambda: None))
        restore.assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)
