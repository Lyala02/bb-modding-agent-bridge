"""Extract selected native references into fresh private output; never deploy."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from bb_agent_bridge.files import within, write


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--game-data',type=Path,required=True)
    parser.add_argument('--tools',type=Path,required=True)
    parser.add_argument('--scripts',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();output=args.output.resolve()
    if not output.is_relative_to(ROOT/'artifacts') or output.exists():
        parser.error('Choose a fresh private output below repository artifacts/')
    wanted={line.strip().removesuffix('.nut').removesuffix('.cnut') for line in args.scripts.read_text().splitlines() if line.strip() and not line.startswith('#')}
    output.mkdir(parents=True)
    index,found={},{}
    archives=sorted(args.game_data.glob('data_*.dat'))
    if not archives:raise ValueError('No native archives found')
    for path in archives:
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                index[name]=path.name
                if name.endswith('.cnut') and name[:-5] in wanted:found[name]=(path.name,archive.read(name))
    records=[]
    for name,(archive,raw) in sorted(found.items()):
        target=within(output,'native/'+name);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        decoded=subprocess.run([str(args.tools/'bbsq.exe'),'-d',str(target)],capture_output=True,text=True)
        if decoded.returncode or decoded.stderr.strip():raise RuntimeError('Native decrypt failed: '+name)
        result=subprocess.run([str(args.tools/'nutcracker.exe'),str(target)],capture_output=True)
        text=result.stdout.decode('utf-8').replace('\r','')
        if result.returncode or result.stderr.strip() or not text.strip() or text.startswith('Error'):
            raise RuntimeError('Native decompile failed: '+name)
        target.with_suffix('.nut').write_text(text,encoding='utf-8',newline='\n')
        records.append({'script':name,'archive':archive,'original_sha256':hashlib.sha256(raw).hexdigest()})
    for path in sorted(args.game_data.glob('*.zip')):
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.startswith(('msu/','modern_hooks/','scripts/mods/msu/','ui/mods/msu/')) and name.endswith(('.nut','.js','.css')):
                    target=within(output,'framework/'+name);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.read(name))
    write(output/'manifest.json',{'schema':1,'native':records,'resource_index':index,'missing':sorted(wanted-{name[:-5] for name in found})},exclusive=True)
    print('PRIVATE REFERENCES',len(records),'scripts; originals and game unchanged')


if __name__=='__main__':main()
