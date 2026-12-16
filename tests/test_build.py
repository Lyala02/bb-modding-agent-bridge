"""Reject false success from a compiler before accepting a package."""
from pathlib import Path
from subprocess import CompletedProcess
import unittest
from unittest.mock import patch

from bb_agent_bridge.build import compile_script
from bb_agent_bridge.files import temporary_directory


class CompilerTests(unittest.TestCase):
    def test_requires_bytecode_from_this_compilation(self):
        root = Path(__file__).resolve().parents[1]
        with temporary_directory(root / 'artifacts/tests') as temp:
            source = temp / 'source with spaces.nut'
            source.write_text('return 1;\n', encoding='utf-8')
            output = temp / 'output with spaces.cnut'
            with patch('bb_agent_bridge.build.subprocess.run') as invoke:
                invoke.return_value = CompletedProcess([], 0, '', '')
                with self.assertRaisesRegex(RuntimeError, 'produced no bytecode.*source with spaces'):
                    compile_script('sq.exe', source, output)
                output.write_bytes(b'old')
                with self.assertRaises(FileExistsError):
                    compile_script('sq.exe', source, output)
                output.unlink()

                def compile_stub(command, **options):
                    Path(command[3]).write_bytes(b'compiled')
                    return CompletedProcess(command, 0, '', '')

                invoke.side_effect = compile_stub
                compile_script('sq.exe', source, output)
                self.assertEqual(output.read_bytes(), b'compiled')
