"""Explicit local native pipeline; never invoked automatically on pull requests."""
import argparse
from pathlib import Path
import sys
import threading
import time
import importlib.util

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from bb_agent_bridge import evidence, process, session
from bb_agent_bridge.client import Client
from bb_agent_bridge.files import read, write, copy_verified, sha
from bb_agent_bridge.suite import run, require_passed
from bb_agent_bridge.transport import server


FINISH_PROBE = '''local b=::AgentBridge,w=b.unwrap(b.State);
if(b.Mode!="world" || !b.owned() || w==null || w!=b.unwrap(::World.State))throw "Exact owned native world required";
local s=b.unwrap(w.m.WorldGameFinishScreen);
return {Mode=b.Mode,Owned=b.owned(),Epoch=b.Epoch,Ready=b.ready(),
 GameOver=w.m.IsGameOver,ExitRequested=w.m.ExitGame,Loading=w.isInLoadingScreen() || ::MSU.Serialization.IsLoading,
 Visible=s!=null && s.isVisible(),Animating=s!=null && s.isAnimating(),
 QuitListener=s!=null && b.method(s,"onQuitButtonPressed") && typeof s.m.OnQuitButtonPressedListener=="function"};'''

FINISH_QUIT = '''local b=::AgentBridge,w=b.unwrap(b.State);
if(b.Mode!="world" || !b.owned() || w==null || w!=b.unwrap(::World.State)
 || ::MSU.Serialization.IsLoading || w.isInLoadingScreen() || !w.m.IsGameOver || w.m.ExitGame)
 throw "Only the actual owned settled native finish screen may quit";
local s=b.unwrap(w.m.WorldGameFinishScreen);
if(s==null || !s.isVisible() || s.isAnimating() || !b.method(s,"onQuitButtonPressed")
 || typeof s.m.OnQuitButtonPressedListener!="function")throw "Native finish Quit is not settled";
s.onQuitButtonPressed();return {Requested=true,Route="native-finish-quit"};'''


def close_campaign(client, *, allow_scripts, timeout=30):
    """One native exit intent, then observation only; never replay an outcome."""
    status = client.status()
    if status['Mode'] == 'menu':
        return {'Route': 'already-menu', 'MenuEpoch': status['Epoch']}
    if status['Mode'] != 'world' or status.get('Owned') is not True:
        raise RuntimeError('Close requires the owned world or native main menu')
    deadline = time.monotonic() + timeout
    def budget():
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('Native close deadline expired before another request; inspect without replay')
        return remaining
    epoch = status['Epoch']
    def native_observation():
        observed = client.script(FINISH_PROBE, epoch=epoch, timeout=budget())
        if observed.get('Mode') != 'world' or observed.get('Owned') is not True or observed.get('Epoch') != epoch:
            raise RuntimeError('Fresh native closing context does not match the owned source world/epoch')
        return observed
    # Heartbeats can precede an acknowledged finish callback. An opted-in
    # session must select its route using actual native state, even when the
    # last heartbeat still advertises Ready=true.
    observed = native_observation() if allow_scripts else None
    idle = (observed.get('Ready') is True and observed.get('GameOver') is False) if allow_scripts else status.get('Ready') is True
    route = 'campaign.exit'
    if idle:
        client.call('campaign.exit', epoch=epoch, timeout=budget())
    else:
        if not allow_scripts:
            raise RuntimeError('Non-idle world requires inspection; finish detection needs opted-in scripts')
        while True:
            if observed.get('GameOver') is not True:
                raise RuntimeError('Owned world has a non-finish modal; inspect it before closing')
            if observed.get('ExitRequested') is True:
                route = 'native-exit-already-requested'
                break
            if observed.get('QuitListener') is not True:
                raise RuntimeError('Actual native finish Quit listener is unavailable')
            if (observed.get('Visible') is True and observed.get('Animating') is False
                    and observed.get('Loading') is False):
                result = client.script(FINISH_QUIT, epoch=epoch, timeout=budget())
                if result != {'Requested': True, 'Route': 'native-finish-quit'}:
                    raise RuntimeError('Unexpected native finish Quit acknowledgement; inspect original request')
                route = result['Route']
                break
            if time.monotonic() >= deadline:
                raise TimeoutError('Native finish screen did not settle; no exit was dispatched')
            time.sleep(.25)
            observed = native_observation()
    while True:
        try:
            settled = client.status()
            if (settled['Mode'] == 'menu' and type(settled.get('Epoch')) is int
                    and settled['Epoch'] > epoch):
                return {'Route': route, 'SourceEpoch': epoch, 'MenuEpoch': settled['Epoch']}
        except (TimeoutError, FileNotFoundError):
            pass
        if time.monotonic() >= deadline:
            raise TimeoutError('Original campaign exit did not settle; inspect it without replay')
        time.sleep(.25)


def close_application(client,handle,*,timeout=30):
    """Release startup grace only after the actual application quit acknowledges."""
    if client.call('application.quit')!={'Requested':True}:
        raise RuntimeError('Unexpected application Quit acknowledgement; inspect without replay')
    handle.begin_close()
    return handle.wait(timeout=timeout)


def record_launch(root, handle):
    write(root / 'launched.json', process.launch_receipt(handle))


def restore_closed_session(root, handle):
    if handle is not None and handle.poll() is None:
        print('Owned game still open; preserve evidence, close it, then restore this exact session.', flush=True)
        return
    if not (root / 'install.json').exists():
        return
    try:
        log = Path(read(root / 'session.json')['profile']) / 'log.html'
        if log.exists() and not (root / 'evidence.json').exists():
            evidence.collect(root)
    finally:
        print('RESTORED', session.restore(root), flush=True)


def recover_failed_process(root, handle):
    recovery={'termination_requested':False,'exit_code':None}
    try:
        recovery['exit_code']=handle.poll()
        if recovery['exit_code'] is None:
            recovery['termination_requested']=True
            recovery['exit_code']=handle.terminate_and_wait()
    except Exception as error:
        recovery['error']={'type':type(error).__name__,'message':str(error)}
    write(root/'failure-process-cleanup.json',recovery)
    return recovery


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',type=Path,required=True)
    sources=parser.add_mutually_exclusive_group(required=True)
    sources.add_argument('--plan',type=Path)
    sources.add_argument('--scenario',type=Path,help='Trusted Python module exposing run(client, session_directory)')
    parser.add_argument('--company',required=True)
    parser.add_argument('--plugin',type=Path,action='append',default=[])
    parser.add_argument('--allow-scripts',action='store_true')
    parser.add_argument('--allow-capture',action='store_true')
    parser.add_argument('--allow-msu-updates',action='store_true')
    parser.add_argument('--resume-session',type=Path)
    parser.add_argument('--checkpoint')
    parser.add_argument('--checkpoint-file',help='Exact preserved native Ironman .sav filename, instead of a synthetic suffix')
    parser.add_argument('--run-game',action='store_true',help='Explicitly install and launch on this authorized PC')
    parser.add_argument('--terminate-owned-on-failure',action='store_true')
    args=parser.parse_args()
    if not args.run_game:parser.error('Native work requires the explicit --run-game switch')
    root=session.prepare(args.config,company=args.company,allow_scripts=args.allow_scripts,allow_capture=args.allow_capture,allow_msu_updates=args.allow_msu_updates,plugins=args.plugin,
                         resume=args.resume_session,checkpoint=args.checkpoint,checkpoint_file=args.checkpoint_file)
    frozen=None
    if args.scenario:
        frozen=root/'scenario.py';copy_verified(args.scenario,frozen)
        write(root/'scenario-source.json',{'sha256':sha(frozen),'original':str(args.scenario.resolve())},exclusive=True)
    else:
        frozen=root/'plan.json';copy_verified(args.plan,frozen)
    print('SESSION',root,'CHECKPOINT PREFIX',args.company,flush=True)
    host=server(root)
    thread=threading.Thread(target=host.serve_forever,daemon=True);thread.start()
    handle=None
    failed=False
    try:
        session.install(root)
        handle=process.launch(read(root/'session.json')['game'],return_handle=True)
        record_launch(root, handle)
        process.await_connection(handle,Client(root).status,root.name)
        record_launch(root, handle)
        if args.scenario:
            spec=importlib.util.spec_from_file_location('native_scenario',frozen)
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            report=module.run(Client(root),root)
            write(root/'scenario-report.json',report)
            require_passed(report)
        else:
            report=run(Client(root),read(frozen))
        if handle.poll() is None:
            client=Client(root)
            write(root/'campaign-exit.json',close_campaign(client,allow_scripts=args.allow_scripts),exclusive=True)
            exit_code = close_application(client, handle)
        else:
            raise RuntimeError('Owned game exited before the native quit sequence')
        if exit_code != 0:
            raise RuntimeError(f'Owned game exited with code {exit_code}')
        evidence.require_clean(evidence.collect(root))
        print('NATIVE PLAN COMPLETE',len(report['cases']),'cases',flush=True)
    except Exception as error:
        failed=True
        write(root/'pipeline-failure.json',{'error':str(error),'type':type(error).__name__})
        if handle is not None and args.terminate_owned_on_failure:
            try:
                recover_failed_process(root,handle)
            except OSError as recovery_error:
                print('Failed to save process recovery receipt:',recovery_error,flush=True)
        raise
    finally:
        try:
            try:
                try:
                    if handle is not None:
                        record_launch(root, handle)
                finally:
                    host.shutdown()
                    host.server_close()
            finally:
                restore_closed_session(root, handle)
        except Exception as recovery_error:
            if not failed:
                raise
            print('Cleanup after the original failure:',recovery_error,flush=True)
            try:
                write(root/'pipeline-recovery-failure.json',
                      {'type':type(recovery_error).__name__,'message':str(recovery_error)})
            except OSError as receipt_error:
                print('Failed to save cleanup receipt:',receipt_error,flush=True)


if __name__=='__main__':main()
