"""Only explicit process operations; never desktop input or credential dialogs."""
import csv
import io
import os
from pathlib import Path
import subprocess
import time
import ctypes
from ctypes import wintypes


def game_pids():
    if os.name != 'nt':
        raise RuntimeError('Native process discovery is supported on Windows only')
    output = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq BattleBrothers.exe', '/FO', 'CSV', '/NH'],
                            check=True, capture_output=True, text=True).stdout
    return [int(row[1]) for row in csv.reader(io.StringIO(output))
            if len(row) > 1 and row[0].lower() == 'battlebrothers.exe']


def require_closed():
    # Steam can replace the launch process. Reject an active game and require a
    # stable absence, rather than accepting a momentary parent/child handoff gap.
    for _ in range(7):
        if game_pids():
            raise RuntimeError('Close the game before changing or restoring installed inputs')
        time.sleep(.5)


class NativeHandle:
    def __init__(self, pid, exe, started):
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
        kernel.OpenProcess.restype=wintypes.HANDLE
        kernel.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
        kernel.QueryFullProcessImageNameW.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)]
        kernel.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
        kernel.TerminateProcess.argtypes=[wintypes.HANDLE,wintypes.UINT]
        kernel.CloseHandle.argtypes=[wintypes.HANDLE]
        self.kernel=kernel;self.handle=kernel.OpenProcess(0x100000|0x1000|0x0001,False,pid);self.pid=pid
        if not self.handle:raise OSError('Could not inspect owned game process')
        try:
            image=ctypes.create_unicode_buffer(32768);size=wintypes.DWORD(len(image))
            if not kernel.QueryFullProcessImageNameW(self.handle,0,image,ctypes.byref(size)):
                raise OSError('Could not verify process image')
            times=[wintypes.FILETIME() for _ in range(4)]
            if not kernel.GetProcessTimes(self.handle,*[ctypes.byref(value) for value in times]):
                raise OSError('Could not verify process creation')
            self.created=((times[0].dwHighDateTime<<32)|times[0].dwLowDateTime)/10000000-11644473600
            self.created_ticks=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime
            if Path(image.value).resolve()!=exe.resolve() or not started-2<=self.created<=started+60:
                raise ValueError('Process is outside the owned launch window/image')
        except Exception:
            kernel.CloseHandle(self.handle);self.handle=None;raise

    def poll(self):
        code=wintypes.DWORD()
        if not self.kernel.GetExitCodeProcess(self.handle,ctypes.byref(code)):
            raise OSError('Could not read game process state')
        return None if code.value==259 else code.value

    def terminate(self):
        if self.poll() is None and not self.kernel.TerminateProcess(self.handle,1):
            raise OSError('Could not stop owned game handle')


class OwnedGameProcess:
    """Retain exact native handles across Steam's same-image process replacement."""
    def __init__(self, parent, exe, started):
        self.parent,self.exe,self.started=parent,exe,started
        self.handles={};self.last_active=time.monotonic();self.closing=False
        self.connected_game=None
        # A launcher may exit well before the platform starts the real child.
        # Keep discovery and exit classification on the same bounded clock.
        self.discovery_deadline=self.last_active+65

    def discover(self):
        if time.monotonic()<=self.discovery_deadline:
            for pid in game_pids():
                if pid not in self.handles:
                    try:self.handles[pid]=NativeHandle(pid,self.exe,self.started)
                    except OSError:pass  # A parent can exit between enumeration and OpenProcess.

    @property
    def pid(self):
        if self.connected_game is not None:
            return self.connected_game.pid
        self.discover()
        alive=[value for value in self.handles.values() if value.poll() is None]
        return max(alive,key=lambda value:value.created).pid if alive else self.parent.pid

    def poll(self):
        self.discover()
        if self.parent.poll() is None or any(value.poll() is None for value in self.handles.values()):
            self.last_active=time.monotonic();return None
        now=time.monotonic()
        if not self.closing and (now<=self.discovery_deadline or now-self.last_active<10):return None
        return self.connected_game.poll() if self.connected_game is not None else self.parent.returncode

    def bind_connected_game(self):
        """Bind once, after a fresh session heartbeat and a unique verified game PID."""
        if self.connected_game is not None:
            return True
        self.discover()
        pids=game_pids()
        if len(pids)!=1:
            return False
        candidate=self.handles.get(pids[0])
        if candidate is None or candidate.poll() is not None:
            return False
        self.connected_game=candidate
        return True

    def begin_close(self):
        """Mark an acknowledged native quit; this does not send or infer a quit."""
        self.closing=True

    def terminate(self):
        self.discover()
        for handle in self.handles.values():handle.terminate()
        if self.parent.poll() is None:self.parent.terminate()
        # Even a verified same-image launcher can leave a queued child behind.
        # Only an acknowledged native quit may release startup discovery early.
        if time.monotonic()>self.discovery_deadline:self.begin_close()

    def terminate_and_wait(self):
        self.terminate()
        # A queued Steam replacement can arrive up to the discovery deadline.
        # Allow its inactivity grace without issuing a second termination.
        startup_budget=self.discovery_deadline-time.monotonic()+10.5
        return self.wait(timeout=max(15,startup_budget))

    def wait(self,timeout=30):
        deadline=time.monotonic()+timeout
        while self.poll() is None:
            if time.monotonic()>deadline:raise subprocess.TimeoutExpired('owned game',timeout)
            time.sleep(.25)
        return self.poll()


def launch(game, *, return_handle=False):
    require_closed()
    exe = Path(game) / 'win32/BattleBrothers.exe'
    if not exe.is_file():
        raise FileNotFoundError(exe)
    started=time.time()
    parent = subprocess.Popen([str(exe)], cwd=exe.parent,
                              creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    handle=OwnedGameProcess(parent,exe,started)
    return handle if return_handle else handle.pid


def launch_receipt(handle):
    pid=handle.pid
    game=handle.connected_game
    return {'pid':pid,'launch_started':handle.started,
            'launcher_pid':handle.parent.pid,'launcher_exit_code':handle.parent.poll(),
            'game_pid':None if game is None else game.pid,'game_exit_code':None if game is None else game.poll(),
            'verified_processes':[{'pid':value.pid,'created':value.created,'created_ticks':value.created_ticks,
                                   'exit_code':value.poll()}
                                  for value in handle.handles.values()]}


def await_connection(handle, read_status, session, *, timeout=90):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if handle.poll() is not None:
            receipt=launch_receipt(handle)
            raise RuntimeError(f"Game exited before Bridge bound the connection (launcher {receipt['launcher_exit_code']}, "
                               f"verified processes {[(row['pid'],row['exit_code']) for row in receipt['verified_processes']]})")
        try:
            status=read_status()
        except (FileNotFoundError,TimeoutError):
            pass
        else:
            if (status.get('Session')==session and status.get('HostReceived',0)>=handle.started
                    and handle.bind_connected_game()):
                return status
        time.sleep(.25)
    raise TimeoutError('No fresh Bridge heartbeat with exactly one verified game process')
