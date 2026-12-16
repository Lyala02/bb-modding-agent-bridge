import json
from pathlib import Path
import subprocess
import sys
import unittest
from zipfile import ZipFile

from bb_agent_bridge.files import temporary_directory
from tools.build_modder_cookbook import COMPONENTS, build


ROOT = Path(__file__).resolve().parents[1]


class CookbookTests(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(temporary_directory(ROOT / "artifacts/test-temp"))
        self.inputs = self.root / "source archives"
        self.inputs.mkdir()
        self.archive_paths = {}
        self.members = {}
        for component, stem, _ in COMPONENTS:
            path = self.inputs / f"{stem}-1.2.3-source.zip"
            self.archive_paths[component] = path
            self.members[component] = {
                "README.md": b"source-only readme",
                "LICENSE": b"license for " + component.encode(),
                "NOTICE": b"notice for " + component.encode(),
                "modder/README.md": b"# Recipe\n\n[Example](<data file.txt>)\n\n```text\n[ignored](missing)\n```\n",
                "modder/data file.txt": b"example",
            }
        self.members["bridge"]["modder/README.md"] = (ROOT / "modder/README.md").read_bytes()
        self.members["bridge"]["modder/offline_suite.py"] = (ROOT / "modder/offline_suite.py").read_bytes()
        for component in self.members:
            self.write_source(component)

    def write_source(self, component, extra=()):
        with ZipFile(self.archive_paths[component], "w") as archive:
            for name, raw in [*self.members[component].items(), *extra]:
                archive.writestr(name, raw)

    def test_deterministic_portable_cli_and_runnable_example(self):
        zip_path = self.root / "modder cookbook.zip"
        subprocess.run(
            [sys.executable, "-B", ROOT / "tools/build_modder_cookbook.py",
             "--source-dir", self.inputs, "--output", zip_path],
            cwd=self.root, check=True, capture_output=True,
        )
        repeat = self.root / "repeat.zip"
        for component in self.members:
            self.members[component] = dict(reversed(self.members[component].items()))
            self.write_source(component)
        build(self.inputs, repeat)
        self.assertEqual(zip_path.read_bytes(), repeat.read_bytes())
        extracted = self.root / "extracted cookbook"
        with ZipFile(zip_path) as archive:
            names = archive.namelist()
            self.assertEqual(names, sorted(names))
            self.assertIsNone(archive.testzip())
            for component, _, _ in COMPONENTS:
                self.assertIn(f"{component}/modder/README.md", names)
                self.assertEqual(archive.read(f"{component}/LICENSE"), self.members[component]["LICENSE"])
                self.assertEqual(archive.read(f"{component}/NOTICE"), self.members[component]["NOTICE"])
                self.assertNotIn(f"{component}/README.md", names)
            archive.extractall(extracted)
        runner = extracted / "bridge/modder/offline_suite.py"
        for changed in (False, True):
            output = self.root / f"report {changed}"
            args = [sys.executable, "-B", runner, "--bridge-source", ROOT, "--output", output]
            if changed:
                args.append("--changed")
            run = subprocess.run(args, cwd=extracted, capture_output=True)
            self.assertEqual(run.returncode, int(changed), run.stderr)
            report = json.loads((output / "suite-report.json").read_text(encoding="utf-8"))
            self.assertIs(report["all_passed"], not changed)
            self.assertIs(report["cases"][1]["passed"], not changed)

    def test_missing_and_duplicate_source_archive(self):
        origin = self.archive_paths["dcd"]
        second = origin.with_name(origin.name.replace("1.2.3", "2.0.0"))
        second.write_bytes(origin.read_bytes())
        with self.assertRaisesRegex(ValueError, "dcd:.*found 2"):
            build(self.inputs, self.root / "duplicate.zip")
        origin.unlink()
        second.unlink()
        with self.assertRaisesRegex(ValueError, "dcd:.*found 0"):
            build(self.inputs, self.root / "missing.zip")

    def test_rejects_unsafe_and_case_colliding_members(self):
        for member in ("modder/../other", "modder/data FILE.txt", "modder/CON.json", "Modder/extra.txt"):
            with self.subTest(member=member):
                self.write_source("dcd", [(member, b"example")])
                with self.assertRaisesRegex(ValueError, "unsafe member|duplicate member|path collision|unexpected"):
                    build(self.inputs, self.root / "invalid.zip")
                self.assertFalse((self.root / "invalid.zip").exists())

    def test_missing_license_and_nonportable_local_links(self):
        self.members["dcp"].pop("NOTICE")
        self.write_source("dcp")
        with self.assertRaisesRegex(ValueError, "missing NOTICE"):
            build(self.inputs, self.root / "invalid.zip")
        self.members["dcp"]["NOTICE"] = b"notice"
        for link in ("missing.nut", "../README.md", "/modder/data.txt", "C:/tools/compiler.exe"):
            with self.subTest(link=link):
                self.members["dcp"]["modder/README.md"] = f"[Bad]({link})\n".encode()
                self.write_source("dcp")
                with self.assertRaisesRegex(ValueError, "does not resolve|relative cookbook link"):
                    build(self.inputs, self.root / "invalid.zip")


if __name__ == "__main__":
    unittest.main()
