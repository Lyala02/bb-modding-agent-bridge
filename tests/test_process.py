"""Fake-clock launch handoffs and closure; no native process is inspected or started."""
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch
from bb_agent_bridge import process


class Clock:
    def __init__(self):
        self.now=0.0
        self.wall=1000.0

    def sleep(self,seconds):
        self.now+=seconds


class FakeProcess:
    def __init__(self,clock,pid,created=0.0,exits=None,code=0):
        self.clock,self.pid,self.created=clock,pid,created
        self.exits,self.code=exits,code
        self.created_ticks=int(created*10000000)
        self.returncode=None
        self.terminations=0

    def poll(self):
        self.returncode=self.code if self.exits is not None and self.clock.now>=self.exits else None
        return self.returncode

    def terminate(self):
        self.terminations+=1
        self.exits=self.clock.now
        self.code=1


class OwnedProcessTests(unittest.TestCase):
    def setUp(self):
        self.clock=Clock()
        self.parent=FakeProcess(self.clock,10,exits=0.0,code=53)
        self.children={}
        self.exe=Path('fixture-game/win32/BattleBrothers.exe')
        self.native_calls=[]
        self.enterContext(patch.object(process.time,'monotonic',side_effect=lambda:self.clock.now))
        self.enterContext(patch.object(process.time,'time',side_effect=lambda:self.clock.wall))
        self.enterContext(patch.object(process.time,'sleep',side_effect=self.clock.sleep))
        self.enumeration=self.enterContext(patch.object(process,'game_pids',side_effect=self.pids))
        self.enterContext(patch.object(process,'NativeHandle',side_effect=self.native_handle))
        self.handle=process.OwnedGameProcess(self.parent,self.exe,1000.0)

    def pids(self):
        return [pid for pid,row in self.children.items()
                if self.clock.now>=row.created and row.poll() is None]

    def native_handle(self,pid,exe,started):
        self.native_calls.append((pid,exe,started))
        return self.children[pid]

    def child(self,pid=20,created=28.4,exits=None,code=0):
        result=FakeProcess(self.clock,pid,created,exits,code)
        self.children[pid]=result
        return result

    def test_parent_53_exit_stays_pending_until_delayed_child_is_discovered(self):
        self.child()
        for moment in (0,10,11,28.3):
            self.clock.now=moment
            self.assertIsNone(self.handle.poll())
        self.clock.now=28.4
        self.assertIsNone(self.handle.poll())
        self.assertEqual(self.handle.pid,20)
        self.assertEqual(self.native_calls,[(20,self.exe,1000.0)])
        self.assertEqual(self.parent.returncode,53)

    def test_creation_window_end_child_can_arrive_before_discovery_deadline(self):
        self.child(created=60.0)
        self.clock.now=59.99
        self.assertIsNone(self.handle.poll())
        self.clock.now=64.5
        self.assertIsNone(self.handle.poll())
        self.assertEqual(self.handle.pid,20)

    def test_no_child_is_bounded_by_startup_deadline(self):
        self.clock.now=65.0
        self.assertIsNone(self.handle.poll())
        self.clock.now=65.01
        self.assertEqual(self.handle.poll(),53)
        count=self.enumeration.call_count
        self.clock.now=200
        self.assertEqual(self.handle.poll(),53)
        self.assertEqual(self.enumeration.call_count,count)

    def test_wait_during_unresolved_handoff_times_out_without_releasing_startup(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            self.handle.wait(timeout=15)
        self.assertLess(self.clock.now,16)
        self.assertIsNone(self.handle.poll())
        self.clock.now=65.25
        self.assertEqual(self.handle.wait(timeout=1),53)

    def test_wall_clock_jumps_do_not_shorten_or_extend_discovery(self):
        self.clock.now=11
        self.clock.wall=1000000
        self.assertIsNone(self.handle.poll())
        self.clock.now=65.1
        self.clock.wall=-1000000
        self.assertEqual(self.handle.poll(),53)

    def test_live_verified_child_outlives_startup_and_receipt_keeps_identity(self):
        self.child()
        self.clock.now=29
        self.assertIsNone(self.handle.poll())
        receipt=process.launch_receipt(self.handle)
        self.assertEqual(receipt['pid'],20)
        self.assertEqual(receipt['launch_started'],1000.0)
        self.clock.now=500
        self.assertIsNone(self.handle.poll())

    def test_ordinary_exit_without_acknowledged_close_retains_inactivity_grace(self):
        self.child(created=2,exits=100)
        self.clock.now=3
        self.assertIsNone(self.handle.poll())
        self.clock.now=99
        self.assertIsNone(self.handle.poll())
        self.clock.now=100
        self.assertIsNone(self.handle.poll())
        self.clock.now=108.99
        self.assertIsNone(self.handle.poll())
        self.clock.now=109
        self.assertEqual(self.handle.poll(),53)

    def test_acknowledged_menu_only_quit_finishes_inside_short_close_budget(self):
        self.child(created=2,exits=6)
        self.clock.now=3
        self.assertIsNone(self.handle.poll())
        self.assertTrue(self.handle.bind_connected_game())
        self.handle.begin_close()
        code=self.handle.wait(timeout=30)
        self.assertEqual(code,0)
        receipt=process.launch_receipt(self.handle)
        self.assertEqual((receipt['launcher_pid'],receipt['launcher_exit_code']),(10,53))
        self.assertEqual((receipt['game_pid'],receipt['game_exit_code']),(20,0))
        self.assertLessEqual(self.clock.now,6.25)

    def test_child_failure_is_visible_with_successful_launcher(self):
        self.parent.code=0
        self.child(created=2,exits=6,code=7)
        self.clock.now=3
        self.assertTrue(self.handle.bind_connected_game())
        self.handle.begin_close()
        self.assertEqual(self.handle.wait(),7)
        receipt=process.launch_receipt(self.handle)
        self.assertEqual((receipt['launcher_exit_code'],receipt['game_exit_code']),(0,7))

    def test_direct_game_launch_can_bind_the_original_process(self):
        self.parent.exits=4
        self.parent.code=7
        self.children[self.parent.pid]=self.parent
        self.clock.now=3
        self.assertTrue(self.handle.bind_connected_game())
        self.handle.begin_close()
        self.assertEqual(self.handle.wait(),7)
        receipt=process.launch_receipt(self.handle)
        self.assertEqual(receipt['launcher_pid'],receipt['game_pid'])

    def test_never_selects_one_of_two_live_processes_for_a_heartbeat(self):
        first=self.child(created=2,exits=4)
        second=self.child(pid=30,created=3)
        self.clock.now=3
        self.assertFalse(self.handle.bind_connected_game())
        self.assertIsNone(process.launch_receipt(self.handle)['game_pid'])
        self.clock.now=4
        self.assertTrue(self.handle.bind_connected_game())
        self.assertEqual(self.handle.pid,second.pid)
        self.assertEqual(first.poll(),0)

    def test_only_fresh_matching_heartbeat_binds_one_verified_process(self):
        self.child(created=2)
        self.clock.now=3
        reports=iter([{'Session':'suite','HostReceived':999},
                      {'Session':'different','HostReceived':1001},
                      {'Session':'suite','HostReceived':1002}])
        selected=process.await_connection(self.handle,lambda:next(reports),'suite')
        self.assertEqual(selected['HostReceived'],1002)
        self.assertEqual(process.launch_receipt(self.handle)['game_pid'],20)

    def test_real_startup_failure_keeps_launcher_code_and_no_game_identity(self):
        self.clock.now=64.75
        with self.assertRaisesRegex(RuntimeError,r'launcher 53, verified processes \[\]'):
            process.await_connection(self.handle,lambda:{},'suite',timeout=2)
        receipt=process.launch_receipt(self.handle)
        self.assertEqual(receipt['launcher_exit_code'],53)
        self.assertIsNone(receipt['game_pid'])
        self.assertIsNone(receipt['game_exit_code'])

    def test_acknowledged_close_does_not_hide_a_still_live_process(self):
        self.child(created=2)
        self.clock.now=3
        self.handle.begin_close()
        with self.assertRaises(subprocess.TimeoutExpired):
            self.handle.wait(timeout=1)
        self.assertIsNone(self.handle.poll())

    def test_terminate_during_startup_stops_handles_without_ending_discovery(self):
        child=self.child(created=2)
        self.clock.now=3
        self.handle.terminate()
        self.assertEqual(child.terminations,1)
        self.assertFalse(self.handle.closing)
        self.assertIsNone(self.handle.poll())
        self.clock.now=65.25
        self.assertEqual(self.handle.wait(timeout=1),53)

    def test_failure_shutdown_waits_for_the_original_discovery_grace(self):
        child=self.child(created=2)
        self.clock.now=3
        self.assertTrue(self.handle.bind_connected_game())
        self.assertEqual(self.handle.terminate_and_wait(),1)
        self.assertEqual(child.terminations,1)
        self.assertGreater(self.clock.now,65)
        self.assertLess(self.clock.now,66)

    def test_failure_shutdown_does_not_replay_termination_against_later_process(self):
        child=self.child(created=2)
        later=self.child(pid=30,created=28)
        self.clock.now=3
        with self.assertRaises(subprocess.TimeoutExpired):
            self.handle.terminate_and_wait()
        self.assertEqual((child.terminations,later.terminations),(1,0))
        self.assertIsNone(self.handle.poll())
        self.assertLess(self.clock.now,76)

    def test_terminating_live_verified_launcher_does_not_release_queued_child(self):
        self.parent.exits=None
        self.children[self.parent.pid]=self.parent
        self.child(created=28.4)
        self.clock.now=1
        self.handle.terminate()
        self.assertEqual(self.parent.poll(),1)
        self.assertFalse(self.handle.closing)
        for moment in (1,4.5,11,28.3):
            self.clock.now=moment
            self.assertIsNone(self.handle.poll())
        self.clock.now=28.4
        self.assertIsNone(self.handle.poll())
        self.assertEqual(self.handle.pid,20)

    def test_termination_after_startup_finishes_without_inactivity_delay(self):
        child=self.child(created=2)
        self.clock.now=3
        self.assertIsNone(self.handle.poll())
        self.clock.now=70
        self.handle.terminate()
        self.assertEqual(child.terminations,1)
        self.assertTrue(self.handle.closing)
        self.assertEqual(self.handle.wait(timeout=1),53)

    def test_acknowledged_quit_then_termination_can_finish_during_startup(self):
        child=self.child(created=2)
        self.clock.now=3
        self.handle.begin_close()
        self.handle.terminate()
        self.assertEqual(child.terminations,1)
        self.assertTrue(self.handle.closing)
        self.assertEqual(self.handle.wait(timeout=1),53)

    def test_terminate_without_child_does_not_certify_platform_handoff_closed(self):
        self.clock.now=11
        self.handle.terminate()
        self.assertFalse(self.handle.closing)
        self.assertIsNone(self.handle.poll())
        self.child(created=28.4)
        self.clock.now=29
        self.assertIsNone(self.handle.poll())
        self.assertEqual(self.handle.pid,20)

    def test_transient_open_failure_is_retried_only_within_original_window(self):
        self.child(created=2)
        original=self.native_handle
        calls=0
        def transient(pid,exe,started):
            nonlocal calls
            calls+=1
            if calls==1:raise OSError('Exited during enumeration')
            return original(pid,exe,started)
        with patch.object(process,'NativeHandle',side_effect=transient):
            self.clock.now=3
            self.assertIsNone(self.handle.poll())
            self.assertNotIn(20,self.handle.handles)
            self.clock.now=4
            self.assertIsNone(self.handle.poll())
            self.assertIn(20,self.handle.handles)

    def test_invalid_native_identity_is_never_silently_admitted(self):
        self.child(created=2)
        self.clock.now=3
        with patch.object(process,'NativeHandle',side_effect=ValueError('Foreign image/window')):
            with self.assertRaisesRegex(ValueError,'Foreign image/window'):
                self.handle.poll()
        self.assertEqual(self.handle.handles,{})


if __name__=='__main__':
    unittest.main()
