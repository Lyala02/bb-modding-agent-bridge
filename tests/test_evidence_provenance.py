import os
import unittest
from bb_agent_bridge import build
from bb_agent_bridge.evidence import collect,require_clean
from bb_agent_bridge.files import sha,temporary_directory,write


class EvidenceProvenance(unittest.TestCase):
    def setUp(self):
        self.root=self.enterContext(temporary_directory(build.ROOT/'artifacts/test-temp'))
        self.profile,self.run,self.base=[self.root/name for name in ('profile','run','baseline')]
        for path in (self.profile,self.run/'build',self.base):path.mkdir(parents=True)
        for name in ('commands','results'):(self.run/name).mkdir()
        self.log=self.profile/'log.html'
        self.log.write_text('<div class="row info"><div class="text">Old startup</div></div>')
        write(self.base/'manifest.json',{'files':[{'group':'profile','relative':'log.html','sha256':sha(self.log)}]})
        write(self.run/'session.json',{'session':'owned','profile':str(self.profile),'baseline':str(self.base)})
        write(self.run/'build/manifest.json',{})
        write(self.run/'launched.json',{'launch_started':100})
        write(self.run/'game-status.json',{'Session':'owned','HostReceived':101})
        self.fresh_log()

    def fresh_log(self):
        self.log.write_text('<div class="row info"><div class="text">New startup</div></div>')
        os.utime(self.log,(101,101))

    def test_changed_log_after_launch_and_matching_connection_can_pass_hygiene(self):
        result=collect(self.run)
        self.assertTrue(result['native_log_fresh'])
        self.assertTrue(result['game_connection_observed'])
        self.assertEqual(result['log_provenance']['reason'],'changed_after_owned_launch')
        self.assertIs(require_clean(result),result)
        self.assertFalse(result['native_acceptance'])

    def test_baseline_log_is_rejected_even_when_its_timestamp_is_new(self):
        self.log.write_text('<div class="row info"><div class="text">Old startup</div></div>')
        os.utime(self.log,(101,101))
        result=collect(self.run)
        self.assertEqual(result['native_error_rows'],0)
        self.assertFalse(result['native_log_fresh'])
        self.assertEqual(result['log_provenance']['reason'],'unchanged_baseline')
        with self.assertRaisesRegex(ValueError,'not clean'):require_clean(result)
        self.assertEqual((self.run/'native-log.html').read_bytes(),self.log.read_bytes())

    def test_predating_log_or_missing_launch_cannot_pass(self):
        os.utime(self.log,(95,95))
        result=collect(self.run)
        self.assertEqual(result['log_provenance']['reason'],'predates_owned_launch')
        with self.assertRaisesRegex(ValueError,'not clean'):require_clean(result)
        (self.run/'launched.json').unlink()
        result=collect(self.run)
        self.assertEqual(result['log_provenance']['reason'],'owned_launch_unavailable')
        with self.assertRaisesRegex(ValueError,'not clean'):require_clean(result)

    def test_fresh_log_without_current_session_connection_cannot_pass(self):
        for status in (None,{'Session':'foreign','HostReceived':101},{'Session':'owned','HostReceived':99}):
            with self.subTest(status=status):
                path=self.run/'game-status.json'
                if status is None:path.unlink(missing_ok=True)
                else:write(path,status)
                result=collect(self.run)
                self.assertTrue(result['native_log_fresh'])
                self.assertFalse(result['game_connection_observed'])
                with self.assertRaisesRegex(ValueError,'not clean'):require_clean(result)

    def test_legacy_receipt_without_provenance_is_not_new_native_qualification(self):
        result=collect(self.run)
        result.pop('native_log_fresh');result.pop('game_connection_observed')
        with self.assertRaisesRegex(ValueError,'not clean'):require_clean(result)
