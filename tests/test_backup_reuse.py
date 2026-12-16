"""Exercise shared backups and exact restore using only disposable files."""
import errno
import os
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

from bb_agent_bridge import build, preserve
from bb_agent_bridge.files import temporary_directory


class SharedBackups(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(temporary_directory(build.ROOT / 'artifacts/test-temp'))
        self.game = self.root / 'game'
        self.profile = self.root / 'profile'
        self.backups = self.root / 'baselines'
        self.mod = self.game / 'data/mod.zip'
        self.save = self.profile / 'savegames/original.sav'
        self.log = self.profile / 'log.html'
        self.mod.parent.mkdir(parents=True)
        self.save.parent.mkdir(parents=True)
        self.mod.write_bytes(b'original package')
        self.save.write_bytes(b'original save')
        self.log.write_bytes(b'older log')
        self.first = self.backups / 'one'
        self.second = self.backups / 'two'
        self.saved_relative = 'profile/savegames/original.sav'

    def test_shared_baselines_keep_all_paths_and_restore_independent_live_files(self):
        older_manifest = preserve.snapshot(self.game, self.profile, self.first)
        self.log.write_bytes(b'newer log')
        newer_manifest = preserve.snapshot(self.game, self.profile, self.second)
        for baseline, manifest in ((self.first, older_manifest), (self.second, newer_manifest)):
            self.assertEqual(manifest['schema'], 1)
            self.assertEqual(set(manifest), {'schema', 'game', 'profile', 'files'})
            self.assertEqual(
                {path.relative_to(baseline).as_posix() for path in baseline.rglob('*') if path.is_file()},
                {'manifest.json', self.saved_relative, 'mods/mod.zip', 'profile/log.html'},
            )
            self.assertEqual(preserve.verify(baseline, originals=False), 3)
        for relative, live in ((self.saved_relative, self.save), ('mods/mod.zip', self.mod)):
            self.assertTrue(os.path.samefile(self.first / relative, self.second / relative))
            self.assertFalse(os.path.samefile(self.second / relative, live))
        self.assertFalse(os.path.samefile(self.first / 'profile/log.html', self.second / 'profile/log.html'))

        candidate = self.root / 'candidate.zip'
        candidate.write_bytes(b'test package')
        for baseline, expected_log in ((self.second, b'newer log'), (self.first, b'older log')):
            with self.subTest(baseline=baseline.name):
                run = self.root / ('run-' + baseline.name)
                preserve.install(baseline, run, [(candidate, 'mod.zip'), (candidate, 'temporary.zip')])
                self.save.write_bytes(b'changed test save')
                self.log.write_bytes(b'changed test log')
                extra_save = self.save.with_name('AB test Before.sav')
                extra_save.write_bytes(b'owned test checkpoint')
                result = preserve.restore(baseline, run, ['AB test '])
                self.assertEqual(result['original_files_verified'], 3)
                self.assertEqual(self.log.read_bytes(), expected_log)
                self.assertEqual(self.save.read_bytes(), b'original save')
                self.assertEqual(self.mod.read_bytes(), b'original package')
                self.assertFalse((self.mod.parent / 'temporary.zip').exists())
                self.assertEqual((run / 'owned-profile/savegames/AB test Before.sav').read_bytes(),
                                 b'owned test checkpoint')
                self.assertFalse(extra_save.exists())
                self.assertFalse(os.path.samefile(self.save, baseline / self.saved_relative))
                self.assertFalse(os.path.samefile(self.mod, baseline / 'mods/mod.zip'))
                self.assertEqual(preserve.verify(self.first, originals=False), 3)
                self.assertEqual(preserve.verify(self.second, originals=False), 3)
                # Restore writes a copy. A later write by the game cannot alter either backup.
                self.save.write_bytes(b'post-restore save')
                self.assertEqual((self.first / self.saved_relative).read_bytes(), b'original save')
                self.assertEqual((self.second / self.saved_relative).read_bytes(), b'original save')
                self.save.write_bytes(b'original save')
                self.log.write_bytes(b'older log')

    def test_candidate_digest_is_checked_before_linking(self):
        preserve.snapshot(self.game, self.profile, self.first)
        bad_backup = self.first / self.saved_relative
        previous = bad_backup.stat()
        bad_backup.write_bytes(b'x' * previous.st_size)
        os.utime(bad_backup, ns=(previous.st_atime_ns, previous.st_mtime_ns))
        preserve.snapshot(self.game, self.profile, self.second)
        clean_backup = self.second / self.saved_relative
        self.assertEqual(clean_backup.read_bytes(), b'original save')
        self.assertFalse(os.path.samefile(bad_backup, clean_backup))
        self.assertEqual(preserve.verify(self.second), 3)
        with self.assertRaisesRegex(ValueError, 'Baseline backup changed'):
            preserve.verify(self.first, originals=False)

    def test_candidate_linked_to_live_input_is_not_reused(self):
        preserve.snapshot(self.game, self.profile, self.first)
        aliased = self.first / self.saved_relative
        aliased.unlink()
        os.link(self.save, aliased)
        preserve.snapshot(self.game, self.profile, self.second)
        snapshot_copy = self.second / self.saved_relative
        self.assertTrue(os.path.samefile(self.save, aliased))
        self.assertFalse(os.path.samefile(self.save, snapshot_copy))
        self.save.write_bytes(b'changed live input')
        self.assertEqual(snapshot_copy.read_bytes(), b'original save')
        self.assertEqual(preserve.verify(self.second, originals=False), 3)

    @unittest.skipUnless(os.name == 'nt', 'NTFS alternate streams require Windows')
    def test_alternate_streams_follow_normal_copy_semantics(self):
        preserve.snapshot(self.game, self.profile, self.first)
        donor = self.first / self.saved_relative
        old_times = self.save.stat()
        try:
            Path(f'{donor}:bridge-fixture').write_bytes(b'donor stream')
            Path(f'{self.save}:bridge-fixture').write_bytes(b'current stream')
        except OSError as error:
            self.skipTest(f'Temporary filesystem cannot create an alternate stream: {error}')
        for path in (donor, self.save):
            os.utime(path, ns=(old_times.st_atime_ns, old_times.st_mtime_ns))
        ordinary_copy = self.root / 'ordinary-copy.sav'
        shutil.copy2(self.save, ordinary_copy)
        preserve.snapshot(self.game, self.profile, self.second)
        snapshot_copy = self.second / self.saved_relative
        self.assertFalse(os.path.samefile(donor, snapshot_copy))
        self.assertEqual(preserve.verify(self.second), 3)
        try:
            expected_stream = Path(f'{ordinary_copy}:bridge-fixture').read_bytes()
        except FileNotFoundError:
            with self.assertRaises(FileNotFoundError):
                Path(f'{snapshot_copy}:bridge-fixture').read_bytes()
        else:
            self.assertEqual(expected_stream, b'current stream')
            self.assertEqual(Path(f'{snapshot_copy}:bridge-fixture').read_bytes(), expected_stream)

    def test_returning_file_content_can_reuse_an_older_baseline(self):
        preserve.snapshot(self.game, self.profile, self.first)
        original_time = self.save.stat()
        self.save.write_bytes(b'changed save version')
        preserve.snapshot(self.game, self.profile, self.second)
        self.save.write_bytes(b'original save')
        os.utime(self.save, ns=(original_time.st_atime_ns, original_time.st_mtime_ns))
        third = self.backups / 'three'
        preserve.snapshot(self.game, self.profile, third)
        self.assertTrue(os.path.samefile(self.first / self.saved_relative, third / self.saved_relative))
        self.assertFalse(os.path.samefile(self.second / self.saved_relative, third / self.saved_relative))
        self.assertEqual(preserve.verify(third), 3)

    def test_hardlink_refusal_falls_back_to_copy(self):
        preserve.snapshot(self.game, self.profile, self.first)
        link = os.link
        attempts = []

        def refusing_link(source, destination, *args, **kwargs):
            if Path(source).name == self.save.name:
                attempts.append(source)
                raise OSError(errno.EXDEV, 'Simulated incompatible filesystem')
            return link(source, destination, *args, **kwargs)

        with patch.object(os, 'link', refusing_link):
            preserve.snapshot(self.game, self.profile, self.second)
        self.assertTrue(attempts)
        self.assertFalse(os.path.samefile(self.first / self.saved_relative, self.second / self.saved_relative))
        self.assertFalse(os.path.samefile(self.save, self.second / self.saved_relative))
        self.assertEqual(preserve.verify(self.first), 3)
        self.assertEqual(preserve.verify(self.second), 3)

    def test_matches_are_scoped_to_the_same_game_and_profile(self):
        foreign_profile = self.root / 'foreign-profile'
        foreign_game = self.root / 'foreign-game'
        third = self.backups / 'three'
        shutil.copytree(self.profile, foreign_profile)
        shutil.copytree(self.game, foreign_game)
        preserve.snapshot(self.game, foreign_profile, self.first)
        preserve.snapshot(self.game, self.profile, self.second)
        preserve.snapshot(foreign_game, self.profile, third)
        for sibling in (self.first, third):
            self.assertFalse(os.path.samefile(sibling / self.saved_relative, self.second / self.saved_relative))
            self.assertFalse(os.path.samefile(sibling / 'mods/mod.zip', self.second / 'mods/mod.zip'))
        self.assertEqual(preserve.verify(self.first), 3)
        self.assertEqual(preserve.verify(self.second), 3)
        self.assertEqual(preserve.verify(third), 3)


if __name__ == '__main__':
    unittest.main()
