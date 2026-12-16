"""Exercise the example's real wait with a deterministic host clock."""
import unittest
from unittest.mock import patch
from examples import native_smoke


class Clock:
    def __init__(self):self.now=1000.0
    def time(self):return self.now
    def sleep(self,seconds):self.now+=seconds


class Client:
    def __init__(self,clock,states,error=None):
        self.clock=clock;self.states=list(states);self.actions=[];self.error=error
    def status(self):
        row=self.states.pop(0) if len(self.states)>1 else self.states[0]
        if isinstance(row,Exception):raise row
        return {'HostReceived':self.clock.time(),'Epoch':1,**row}
    def call(self,action,**kwargs):
        self.actions.append(action)
        if self.error:raise self.error
        self.clock.now+=.1
        return {'Accepted':True}


PROMPT={'Mode':'menu','SettingsVisible':True,'SettingsAnimating':False,'Ready':False}
READY={'Mode':'world','Ready':True}


class NativeSmokeWaitTests(unittest.TestCase):
    def wait(self,states,*,error=None,timeout=1):
        clock=Clock();client=Client(clock,states,error)
        with patch.object(native_smoke.time,'time',clock.time), \
             patch.object(native_smoke.time,'monotonic',clock.time), \
             patch.object(native_smoke.time,'sleep',clock.sleep):
            result=native_smoke.wait(client,lambda state:state['Ready'],
                                     timeout=timeout,accept_defaults=True)
        return result,client

    def test_repeated_visible_prompt_is_accepted_once(self):
        result,client=self.wait([PROMPT,PROMPT,READY])
        self.assertTrue(result['Ready'])
        self.assertEqual(client.actions,['settings.accept_defaults'])

    def test_mutation_timeout_is_unknown_and_never_replayed(self):
        clock=Clock();client=Client(clock,[PROMPT],TimeoutError('command still pending'))
        with patch.object(native_smoke.time,'time',clock.time), \
             patch.object(native_smoke.time,'monotonic',clock.time), \
             patch.object(native_smoke.time,'sleep',clock.sleep):
            with self.assertRaisesRegex(TimeoutError,'command still pending'):
                native_smoke.wait(client,lambda state:False,timeout=1,accept_defaults=True)
        self.assertEqual(client.actions,['settings.accept_defaults'])

    def test_persistent_prompt_remains_bounded(self):
        clock=Clock();client=Client(clock,[PROMPT])
        with patch.object(native_smoke.time,'time',clock.time), \
             patch.object(native_smoke.time,'monotonic',clock.time), \
             patch.object(native_smoke.time,'sleep',clock.sleep):
            with self.assertRaisesRegex(TimeoutError,'Expected native state'):
                native_smoke.wait(client,lambda state:False,timeout=1,accept_defaults=True)
        self.assertEqual(client.actions,['settings.accept_defaults'])
        self.assertLessEqual(clock.now,1001.25)

    def test_stale_prompt_cannot_admit_effect(self):
        result,client=self.wait([{**PROMPT,'HostReceived':999},READY])
        self.assertTrue(result['Ready']);self.assertEqual(client.actions,[])

    def test_pre_ack_ready_cannot_finish_wait(self):
        result,client=self.wait([PROMPT,{**READY,'HostReceived':1000},
                                 {**READY,'Marker':'fresh'}])
        self.assertEqual(result['Marker'],'fresh')
        self.assertEqual(client.actions,['settings.accept_defaults'])

    def test_busy_status_and_absent_optional_prompt(self):
        result,client=self.wait([FileNotFoundError(),TimeoutError('busy'),READY])
        self.assertTrue(result['Ready']);self.assertEqual(client.actions,[])

    def test_late_status_cannot_admit_or_complete(self):
        for row in (PROMPT,READY):
            with self.subTest(row=row):
                clock=Clock();client=Client(clock,[row])
                original_status=client.status
                def delayed():
                    clock.now+=2
                    return original_status()
                client.status=delayed
                with patch.object(native_smoke.time,'time',clock.time), \
                     patch.object(native_smoke.time,'monotonic',clock.time), \
                     patch.object(native_smoke.time,'sleep',clock.sleep):
                    with self.assertRaisesRegex(TimeoutError,'Expected native state'):
                        native_smoke.wait(client,lambda state:state['Ready'],timeout=1,accept_defaults=True)
                self.assertEqual(client.actions,[])

    def test_acceptance_uses_remaining_acknowledgement_budget(self):
        clock=Clock();client=Client(clock,[PROMPT,READY]);budgets=[]
        original_status=client.status;original_call=client.call
        def delayed():
            clock.now+=.5
            return original_status()
        def dispatch(action,**kwargs):
            budgets.append(kwargs['timeout'])
            self.assertEqual(kwargs['epoch'],1)
            return original_call(action,**kwargs)
        client.status=delayed;client.call=dispatch
        with patch.object(native_smoke.time,'time',clock.time), \
             patch.object(native_smoke.time,'monotonic',clock.time), \
             patch.object(native_smoke.time,'sleep',clock.sleep):
            native_smoke.wait(client,lambda state:state['Ready'],timeout=2,accept_defaults=True)
        self.assertEqual(budgets,[1.5])


if __name__=='__main__':unittest.main()
