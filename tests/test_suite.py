import time
import unittest
from unittest.mock import patch
from bb_agent_bridge import build
from bb_agent_bridge.client import ActionError
from bb_agent_bridge.files import read,temporary_directory
from bb_agent_bridge.suite import run, require_passed


class FakeClient:
    def __init__(self,root,states=(),answers=()):
        self.root=root;self.states=list(states);self.answers=list(answers);self.actions=[];self.reads=0
        self.last_response={'Epoch':1}
    def status(self):
        self.reads+=1
        value=self.states.pop(0)
        if isinstance(value,Exception):raise value
        return {'HostReceived':time.time(),'Epoch':1,**value}
    def call(self,action,args=None,**kwargs):
        self.actions.append(action)
        value=self.answers.pop(0) if self.answers else {}
        if isinstance(value,Exception):raise value
        return value


class Plans(unittest.TestCase):
    def test_scenario_summary_cannot_override_failed_or_incomplete_cases(self):
        for cases in ([{'case':'observed','passed':False}], [{'case':'missing'}],
                      [{'case':'truthy','passed':'yes'}], ['not a case'], [],
                      [{'case':'','passed':True}], {'case':'wrong container'}):
            with self.subTest(cases=cases), self.assertRaises(ValueError):
                require_passed({'schema':1,'all_passed':True,'cases':cases})
        report={'schema':1,'all_passed':True,'cases':[{'case':'native file preserved','passed':True}]}
        self.assertIs(require_passed(report),report)

    def setUp(self):
        self.root=self.enterContext(temporary_directory(build.ROOT/'artifacts/test-temp'))
    def test_optional_prompt_absent_and_busy_heartbeat(self):
        client=FakeClient(self.root,[TimeoutError('map generation'),{'Mode':'world','Ready':True,'Epoch':2}])
        report=run(client,{'schema':1,'steps':[{'case':'world','wait':{'Ready':True},'accept_defaults':True}]})
        self.assertTrue(report['all_passed']);self.assertEqual(client.actions,[])
    def test_accept_real_prompt_once(self):
        client=FakeClient(self.root,[{'Mode':'menu','SettingsVisible':True,'SettingsAnimating':False}, {'Mode':'world','Ready':True}])
        run(client,{'schema':1,'steps':[{'case':'world','wait':{'Ready':True},'accept_defaults':True}]})
        self.assertEqual(client.actions,['settings.accept_defaults'])

    def test_acknowledged_prompt_is_not_replayed_from_visible_heartbeat(self):
        visible={'Mode':'menu','SettingsVisible':True,'SettingsAnimating':False,'Ready':False}
        client=FakeClient(self.root,[visible,visible,visible,{'Mode':'world','Ready':True}])
        with patch('bb_agent_bridge.suite.time.sleep'):
            report=run(client,{'schema':1,'steps':[{'case':'world','wait':{'Ready':True},'accept_defaults':True}]})
        self.assertTrue(report['all_passed'])
        self.assertEqual(client.actions,['settings.accept_defaults'])

    def test_auto_accept_requires_a_new_heartbeat(self):
        client=FakeClient(self.root,[{'Mode':'menu','SettingsVisible':True,'SettingsAnimating':False,'HostReceived':99},
                                     {'Mode':'world','Ready':True,'HostReceived':101}])
        with patch('bb_agent_bridge.suite.time.time',return_value=100),patch('bb_agent_bridge.suite.time.sleep'):
            run(client,{'schema':1,'steps':[{'case':'world','wait':{'Ready':True},'accept_defaults':True}]})
        self.assertEqual(client.actions,[])

    def test_after_accept_waits_for_post_ack_heartbeat(self):
        clock=[100]
        client=FakeClient(self.root,[{'Mode':'menu','SettingsVisible':True,'SettingsAnimating':False,'HostReceived':101},
                                     {'Mode':'world','Ready':True,'HostReceived':101},
                                     {'Mode':'world','Ready':True,'HostReceived':103}])
        original_call=client.call
        def acknowledged(*args,**kwargs):
            clock[0]=102
            return original_call(*args,**kwargs)
        client.call=acknowledged
        with patch('bb_agent_bridge.suite.time.time',side_effect=lambda:clock[0]),patch('bb_agent_bridge.suite.time.sleep'):
            run(client,{'schema':1,'steps':[{'case':'world','wait':{'Ready':True},'accept_defaults':True}]})
        self.assertEqual(client.actions,['settings.accept_defaults'])
        self.assertEqual(client.reads,3)

    def test_visible_prompt_cannot_bypass_wait_deadline(self):
        elapsed=[0]
        class StuckPrompt(FakeClient):
            def status(self):
                self.reads+=1;elapsed[0]+=1
                if self.reads>5:raise AssertionError('Wait ignored its deadline')
                return {'Mode':'menu','SettingsVisible':True,'SettingsAnimating':False,'Ready':False,'HostReceived':101,'Epoch':1}
        client=StuckPrompt(self.root)
        with patch('bb_agent_bridge.suite.time.time',return_value=100), \
             patch('bb_agent_bridge.suite.time.monotonic',side_effect=lambda:elapsed[0]), \
             patch('bb_agent_bridge.suite.time.sleep'):
            with self.assertRaisesRegex(TimeoutError,'did not settle'):
                run(client,{'schema':1,'steps':[{'case':'world','wait':{'Ready':True},'accept_defaults':True,'timeout':2}]})
        self.assertEqual(client.actions,['settings.accept_defaults'])
        self.assertLessEqual(client.reads,2)
        self.assertFalse(read(self.root/'suite-report.json')['all_passed'])

    def test_unknown_acceptance_outcome_stops_without_retry(self):
        client=FakeClient(self.root,[{'Mode':'menu','SettingsVisible':True,'SettingsAnimating':False}],
                          [TimeoutError('unknown settings command outcome')])
        with patch('bb_agent_bridge.suite.time.sleep'),self.assertRaisesRegex(TimeoutError,'unknown settings command outcome'):
            run(client,{'schema':1,'steps':[{'case':'world','wait':{'Ready':True},'accept_defaults':True}]})
        self.assertEqual(client.actions,['settings.accept_defaults'])
        self.assertEqual(client.reads,1)
        self.assertFalse(read(self.root/'suite-report.json')['all_passed'])

    def test_late_status_cannot_admit_or_complete(self):
        for row in ({'Mode':'menu','SettingsVisible':True,'SettingsAnimating':False,'Ready':False},
                    {'Mode':'world','Ready':True}):
            with self.subTest(row=row):
                elapsed=[0]
                class DelayedStatus(FakeClient):
                    def status(self):
                        self.reads+=1
                        if self.reads>2:raise AssertionError('Late status was admitted repeatedly')
                        elapsed[0]=2
                        return {**row,'HostReceived':102,'Epoch':1}
                client=DelayedStatus(self.root)
                with patch('bb_agent_bridge.suite.time.time',return_value=100), \
                     patch('bb_agent_bridge.suite.time.monotonic',side_effect=lambda:elapsed[0]), \
                     patch('bb_agent_bridge.suite.time.sleep'):
                    with self.assertRaisesRegex(TimeoutError,'did not settle'):
                        run(client,{'schema':1,'steps':[{'case':'late','wait':{'Ready':True},'accept_defaults':True,'timeout':1}]})
                self.assertEqual(client.actions,[])
                self.assertFalse(read(self.root/'suite-report.json')['all_passed'])

    def test_acceptance_uses_remaining_acknowledgement_budget(self):
        elapsed=[0];budgets=[]
        client=FakeClient(self.root,[{'Mode':'menu','SettingsVisible':True,'SettingsAnimating':False,'Ready':False},
                                     {'Mode':'world','Ready':True}])
        original_status=client.status;original_call=client.call
        def delayed():
            elapsed[0]+=.5
            return original_status()
        def dispatch(*args,**kwargs):
            budgets.append(kwargs['timeout'])
            self.assertEqual(kwargs['epoch'],1)
            return original_call(*args,**kwargs)
        client.status=delayed;client.call=dispatch
        with patch('bb_agent_bridge.suite.time.time',return_value=100), \
             patch('bb_agent_bridge.suite.time.monotonic',side_effect=lambda:elapsed[0]), \
             patch('bb_agent_bridge.suite.time.sleep'):
            run(client,{'schema':1,'steps':[{'case':'bounded','wait':{'Ready':True},'accept_defaults':True,'timeout':2}]})
        self.assertEqual(budgets,[1.5])

    def test_later_explicit_wait_can_accept_its_own_prompt(self):
        visible={'Mode':'menu','SettingsVisible':True,'SettingsAnimating':False}
        client=FakeClient(self.root,[visible,{'Ready':True},visible,{'Ready':True}])
        step={'wait':{'Ready':True},'accept_defaults':True}
        with patch('bb_agent_bridge.suite.time.sleep'):
            report=run(client,{'schema':1,'steps':[{'case':'first',**step},{'case':'second',**step}]})
        self.assertTrue(report['all_passed'])
        self.assertEqual(client.actions,['settings.accept_defaults','settings.accept_defaults'])
    def test_epoch_wait_rejects_previous_ready_snapshot(self):
        client=FakeClient(self.root,[{'Ready':True,'Epoch':1},{'Ready':True,'Epoch':2}])
        run(client,{'schema':1,'steps':[{'case':'loaded','wait':{'Ready':True},'epoch_after_previous':True}]})
        self.assertEqual(client.reads,2)
    def test_expected_refusal_and_value_preservation(self):
        client=FakeClient(self.root,answers=[{'Money':2900},ActionError({'Error':'guard refused'}),{'Money':2900.0}])
        report=run(client,{'schema':1,'steps':[{'case':'before','action':'observe','save_as':'before'},
            {'case':'refuse','action':'mutate','expect_error':'guard refused'},
            {'case':'after','action':'observe','same_as':'before'}]})
        self.assertTrue(report['all_passed'])
    def test_failed_independent_observation_remains_failed(self):
        client=FakeClient(self.root,answers=[{'Money':10},{'Money':9}])
        with self.assertRaises(AssertionError):run(client,{'schema':1,'steps':[{'case':'before','action':'observe','save_as':'before'},
            {'case':'after','action':'observe','same_as':'before'}]})
        self.assertFalse(read(self.root/'suite-report.json')['all_passed'])
