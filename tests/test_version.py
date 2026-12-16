"""Installed metadata and native preload must identify the same SDK."""
from pathlib import Path
import re
import tomllib
import unittest
from bb_agent_bridge import __version__


class VersionTests(unittest.TestCase):
    def test_host_package_and_native_versions_agree(self):
        root = Path(__file__).resolve().parents[1]
        metadata = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(metadata["project"]["version"], __version__)
        preload = (root / "mod/scripts/!mods_preload/mod_agent_bridge.nut").read_text(encoding="utf-8")
        self.assertEqual(re.search(r'register\("mod_agent_bridge","([^"]+)"', preload)[1], __version__)
