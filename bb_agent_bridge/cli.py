"""Small CLI for agents; JSON output, explicit native side effects."""
import argparse
import json
from pathlib import Path
from . import build, evidence, process, session
from .client import Client
from .files import read, write
from .transport import server


def main():
    parser = argparse.ArgumentParser(prog='bb-bridge')
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('doctor', 'prepare'):
        command = sub.add_parser(name)
        command.add_argument('--config', type=Path, default=Path('bridge.local.json'))
        if name == 'prepare':
            command.add_argument('--company')
            command.add_argument('--allow-scripts', action='store_true')
            command.add_argument('--allow-capture', action='store_true')
            command.add_argument('--allow-msu-updates', action='store_true', help='Allow fixed acknowledgement of recognized normal MSU update notices at the main menu')
            command.add_argument('--plugin', type=Path, action='append', default=[])
            command.add_argument('--resume-session',type=Path)
            command.add_argument('--checkpoint')
            command.add_argument('--checkpoint-file')
    command = sub.add_parser('build')
    command.add_argument('--output', type=Path, required=True)
    command.add_argument('--sq', type=Path)
    command = sub.add_parser('build-capture')
    command.add_argument('--output', type=Path, required=True)
    command = sub.add_parser('capture')
    command.add_argument('--session', type=Path, required=True)
    command.add_argument('--label', default='frame')
    command.add_argument('--timeout', type=float, default=8)
    for name in ('install', 'restore', 'serve', 'launch', 'status', 'collect', 'send', 'batch'):
        command = sub.add_parser(name)
        command.add_argument('--session', type=Path, required=True)
        if name == 'send':
            command.add_argument('action', nargs='?', default='dev.eval')
            group = command.add_mutually_exclusive_group()
            group.add_argument('--args-file', type=Path)
            group.add_argument('--script', type=Path)
            command.add_argument('--epoch', type=int)
            command.add_argument('--timeout', type=float, default=30)
        if name == 'batch':
            command.add_argument('--plan', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'doctor':
        result = session.doctor(session.config(args.config))
    elif args.command == 'prepare':
        result = {'session_directory': str(session.prepare(args.config, company=args.company,
                         allow_scripts=args.allow_scripts, allow_capture=args.allow_capture, allow_msu_updates=args.allow_msu_updates, plugins=args.plugin,resume=args.resume_session,checkpoint=args.checkpoint,checkpoint_file=args.checkpoint_file))}
    elif args.command == 'build':
        if args.sq:
            build.compile_sources(args.sq, args.output.with_name(args.output.name + '-compile'))
        result = {'package': str(build.build(args.output))}
    elif args.command == 'build-capture':
        from .capture import build_helper
        result = build_helper(args.output)
    elif args.command == 'capture':
        result = Client(args.session).capture(args.label,timeout=args.timeout)
    elif args.command in ('install', 'restore'):
        result = getattr(session, args.command)(args.session)
    elif args.command == 'serve':
        host = server(args.session)
        print(json.dumps({'listening': '127.0.0.1', 'port': host.server_port}), flush=True)
        try:
            host.serve_forever()
        finally:
            host.server_close()
        return
    elif args.command == 'launch':
        if not (args.session / 'install.json').exists():
            raise ValueError('Install the prepared session before launching')
        handle = process.launch(read(args.session / 'session.json')['game'],return_handle=True)
        result = process.launch_receipt(handle)
        write(args.session / 'launched.json', result)
        try:
            process.await_connection(handle,Client(args.session).status,read(args.session/'session.json')['session'])
        finally:
            result=process.launch_receipt(handle)
            write(args.session/'launched.json',result)
    elif args.command == 'status':
        result = Client(args.session).status()
    elif args.command == 'collect':
        result = evidence.collect(args.session)
    elif args.command == 'send':
        client = Client(args.session)
        if args.script:
            result = client.script(args.script.read_text(encoding='utf-8'), epoch=args.epoch, timeout=args.timeout)
        else:
            result = client.call(args.action, read(args.args_file) if args.args_file else {},
                                 epoch=args.epoch, timeout=args.timeout)
    elif args.command == 'batch':
        from .suite import run
        result = run(Client(args.session), read(args.plan))
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
