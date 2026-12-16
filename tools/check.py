"""Repository hygiene, source compilation and an actual Squirrel runtime regression lane."""
import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bb_agent_bridge.build import compile_sources
from bb_agent_bridge.files import temporary_directory

SOURCE_DIRS = ('mod', 'modder', 'docs', 'examples', 'bb_agent_bridge', 'tools', 'tests', 'native')
SOURCE_TYPES = {'.py', '.nut', '.js', '.cjs', '.md', '.json', '.txt', '.toml', '.cpp', '.h'}
PRIVATE_PATH = re.compile(r'C:[/\\]Users[/\\]|OneDrive\x20-\x20', re.I)
LEGACY_HOOK = re.compile(r'::mods_(?:hook|register|queue)')


def check_sources():
    paths = [path for path in ROOT.iterdir() if path.is_file() and path.suffix in ('.md', '.toml')]
    for folder in SOURCE_DIRS:
        paths.extend(path for path in (ROOT / folder).rglob('*')
                     if path.suffix in SOURCE_TYPES and path.is_file())
    for path in sorted(paths):
        relative = path.relative_to(ROOT).as_posix()
        source = path.read_text(encoding='utf-8')
        if path.suffix == '.py':
            compile(source, str(path), 'exec')
        if path != Path(__file__).resolve() and PRIVATE_PATH.search(source):
            raise ValueError(f'Non-generic/private content in {relative}')
        if path.suffix in ('.nut', '.js') and LEGACY_HOOK.search(source):
            raise ValueError(f'Legacy hooks call in {relative}')


def check_squirrel(sq):
    if sq.is_file():
        sq = sq.resolve()
    with temporary_directory(ROOT / 'artifacts/checks') as temp:
        count = compile_sources(sq, temp / 'compiled')
    for fixture, marker in (('runtime.nut', 'BRIDGE_RUNTIME'), ('menu_popup.nut', 'BRIDGE_MENU_POPUP')):
        result = subprocess.run([str(sq), str(ROOT / 'tests' / fixture)], cwd=ROOT, capture_output=True, text=True)
        if result.returncode or result.stderr.strip() or not re.search(marker + r' PASS \d+ checks', result.stdout):
            raise ValueError(f'{fixture} failed\n{result.stdout}{result.stderr}')
        print(result.stdout.strip())
    print('Compiled', count, 'owned runtime files')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sq', type=Path, help='Run the compiler and interpreter checks with this BBBuilder sq')
    args = parser.parse_args()
    check_sources()
    if args.sq is not None:
        check_squirrel(args.sq)
    else:
        print('Squirrel runtime lane SKIPPED: supply --sq; no native acceptance inferred')
    print('CHECK PASS: Python syntax and generic-source hygiene')


if __name__=='__main__':main()
