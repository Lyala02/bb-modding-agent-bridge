"""Compile-check and package an owned consumer mod without deployment."""
import argparse
import hashlib
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from bb_agent_bridge.build import compile_script
from bb_agent_bridge.files import tree,write


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mod',type=Path,required=True)
    parser.add_argument('--sq',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--name',default='mod_sample.zip')
    args=parser.parse_args();source=args.mod.resolve();output=args.output.resolve()
    if output.exists() or not output.is_relative_to(source.parent/'artifacts'):
        parser.error('Choose a fresh output below the consumer project artifacts/')
    if Path(args.name).name!=args.name or not args.name.endswith('.zip'):parser.error('Use a plain ZIP filename')
    files=tree(source)
    if not files:raise ValueError('No owned runtime files')
    if any(Path(name).suffix not in ('.nut','.js','.css','.png','.brush') for name in files):
        raise ValueError('Unexpected runtime payload; keep tools/tests/references outside mod/')
    output.mkdir(parents=True)
    for index,name in enumerate(n for n in files if n.endswith('.nut')):
        compile_script(args.sq, source/name, output/f'{index}.cnut', label=name)
    target=output/args.name
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(files):
            entry=zipfile.ZipInfo(name,(1980,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(entry,(source/name).read_bytes())
    if tree(source)!=files:raise ValueError('Consumer source changed during build')
    write(output/'manifest.json',{'schema':1,'source':files,'package_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'installed':False},exclusive=True)
    print('UNINSTALLED PACKAGE',target)


if __name__=='__main__':main()
