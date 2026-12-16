"""Read-only capture of the exact game window owned by a prepared session."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import struct
import subprocess
import time
import uuid
import zlib
from . import build
from .files import read, sha, write, safe_checkpoint_part


def build_helper(output):
    """Local Windows SDK build only; no install, network or game launch."""
    if os.name != 'nt':
        raise RuntimeError('Game-window capture requires Windows')
    output = Path(output).resolve()
    artifacts = (build.ROOT / 'artifacts').resolve()
    if not output.is_relative_to(artifacts) or output.exists():
        raise ValueError('Choose a fresh capture build directory below artifacts/')
    base = Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'))
    vswhere = base / 'Microsoft Visual Studio/Installer/vswhere.exe'
    if not vswhere.is_file():
        raise FileNotFoundError('Install the Visual C++ Build Tools and Windows SDK to build capture')
    discovery = subprocess.run([str(vswhere), '-latest', '-products', '*', '-requires',
        'Microsoft.VisualStudio.Component.VC.Tools.x86.x64', '-property', 'installationPath'],
        check=True, capture_output=True, text=True, timeout=15).stdout.strip()
    if not discovery:
        raise FileNotFoundError('Visual C++ toolchain not found')
    versions = sorted((Path(discovery) / 'VC/Tools/MSVC').glob('*'), key=lambda p: tuple(map(int,p.name.split('.'))))
    sdk = base / 'Windows Kits/10'
    kits = sorted((sdk/'Include').glob('*'), key=lambda p: tuple(map(int,p.name.split('.'))))
    if not versions or not kits:
        raise FileNotFoundError('Visual C++ toolchain or Windows SDK headers missing')
    vc, kit = versions[-1], kits[-1]
    compiler = vc/'bin/Hostx64/x64/cl.exe'
    source = build.ROOT/'native/window_capture.cpp'
    output.mkdir(parents=True, exist_ok=False)
    target = output/'window_capture.exe'
    environment = dict(os.environ)
    environment['PATH'] = str(compiler.parent) + os.pathsep + environment.get('PATH','')
    includes = [vc/'include'] + [kit/p for p in ('ucrt','shared','um','winrt','cppwinrt')]
    libraries = [vc/'lib/x64', sdk/'Lib'/kit.name/'ucrt/x64', sdk/'Lib'/kit.name/'um/x64']
    environment['LIB'] = os.pathsep.join(map(str,libraries))
    command = [str(compiler), '/nologo', '/std:c++20', '/EHsc', '/W4', '/O2', '/MT',
        '/DUNICODE', '/D_UNICODE', '/D_WIN32_WINNT=0x0A00', '/DWINVER=0x0A00',
        *['/I'+str(p) for p in includes], str(source), '/Fo'+str(output/'window_capture.obj'),
        '/Fe'+str(target), '/link', '/SUBSYSTEM:CONSOLE', 'd3d11.lib', 'dxgi.lib', 'dwmapi.lib',
        'windowsapp.lib', 'windowscodecs.lib', 'ole32.lib', 'user32.lib']
    result = subprocess.run(command, cwd=output, env=environment, capture_output=True, text=True, timeout=180)
    (output/'compile.log').write_text(result.stdout+result.stderr,encoding='utf8')
    if result.returncode or not target.is_file():
        raise RuntimeError('Window capture build failed; see ' + str(output/'compile.log') + '\n' + (result.stdout+result.stderr)[-6000:])
    record = {'path':str(target),'sha256':sha(target),'source_sha256':sha(source),
              'compiler_sha256':sha(compiler),'sdk':kit.name}
    write(output/'build.json',record,exclusive=True)
    return record


def _process(pid):
    """Inspect only; never request write, injection or termination rights."""
    if os.name != 'nt':
        raise RuntimeError('Game-window capture requires Windows')
    kernel = ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    kernel.QueryFullProcessImageNameW.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)]
    kernel.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
    kernel.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
    handle=kernel.OpenProcess(0x1000|0x100000,False,pid)
    if not handle:
        raise OSError('Owned process is unavailable')
    try:
        image=ctypes.create_unicode_buffer(32768);size=wintypes.DWORD(len(image));code=wintypes.DWORD()
        values=[wintypes.FILETIME() for _ in range(4)]
        if not kernel.QueryFullProcessImageNameW(handle,0,image,ctypes.byref(size)) or not kernel.GetProcessTimes(handle,*map(ctypes.byref,values)) or not kernel.GetExitCodeProcess(handle,ctypes.byref(code)) or code.value!=259:
            raise OSError('Cannot verify live owned process')
        ticks=(values[0].dwHighDateTime<<32)|values[0].dwLowDateTime
        return {'exe':str(Path(image.value).resolve()),'ticks':ticks,'created':ticks/10000000-11644473600}
    finally:
        kernel.CloseHandle(handle)


def _windows(pid):
    user=ctypes.WinDLL('user32',use_last_error=True)
    callback_type=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    user.EnumWindows.argtypes=[callback_type,wintypes.LPARAM]
    user.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    user.IsWindowVisible.argtypes=[wintypes.HWND];user.IsIconic.argtypes=[wintypes.HWND]
    user.GetWindow.argtypes=[wintypes.HWND,wintypes.UINT];user.GetWindow.restype=wintypes.HWND
    windows=[]
    @callback_type
    def visit(window,_):
        owner=wintypes.DWORD();user.GetWindowThreadProcessId(window,ctypes.byref(owner))
        if owner.value==pid and user.IsWindowVisible(window) and not user.IsIconic(window) and not user.GetWindow(window,4):
            windows.append(int(window))
        return True
    if not user.EnumWindows(visit,0):
        raise OSError('Cannot enumerate the owned game window')
    return windows


def _bound_window(root, config):
    launch=read(root/'launched.json');expected=Path(config['game'])/'win32/BattleBrothers.exe'
    matches=[]
    for row in launch.get('verified_processes',[]):
        if type(row.get('pid')) is not int or not isinstance(row.get('created'),(int,float)):
            raise ValueError('Malformed owned process receipt')
        try:actual=_process(row['pid'])
        except OSError:continue  # Steam may have closed the recorded launch parent.
        if Path(actual['exe']).resolve()!=expected.resolve() or abs(actual['created']-row['created'])>.000001 or ('created_ticks' in row and actual['ticks']!=row['created_ticks']):
            raise ValueError('Game PID was reused or the process image changed')
        for hwnd in _windows(row['pid']):
            matches.append({'pid':row['pid'],'hwnd':hwnd,'ticks':actual['ticks'],'exe':actual['exe']})
    if len(matches)!=1:
        raise ValueError('Expected exactly one visible owned game window; found '+str(len(matches)))
    return matches[0]


def _context(root):
    state=read(root/'game-status.json')
    if time.time()-state.get('HostReceived',0)>5:
        raise TimeoutError('Capture requires a fresh native heartbeat')
    return {key:state.get(key) for key in ('Session','Epoch','Mode','Company','Day','Ready','EventID','EventVisible')}


def _run_helper(helper,binding,path,timeout):
    result=subprocess.run([str(helper),str(binding['hwnd']),str(binding['pid']),str(binding['ticks']),
        binding['exe'],str(path),str(round(timeout*1000))],capture_output=True,text=True,timeout=timeout+5,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:
        raise RuntimeError('Game-window capture refused: '+result.stderr.strip()[:2000])
    return json.loads(result.stdout)


def _png_size(raw):
    if raw[:8]!=b'\x89PNG\r\n\x1a\n' or len(raw)<64 or len(raw)>128*1024*1024:
        raise ValueError('Capture did not produce a complete bounded PNG')
    offset=8;size=None;data=False
    while offset+12<=len(raw):
        length=struct.unpack('>I',raw[offset:offset+4])[0]
        end=offset+12+length
        if end>len(raw) or zlib.crc32(raw[offset+4:end-4])!=struct.unpack('>I',raw[end-4:end])[0]:
            raise ValueError('Capture PNG is truncated or has an invalid checksum')
        kind=raw[offset+4:offset+8]
        if size is None:
            if kind!=b'IHDR' or length!=13:
                raise ValueError('Capture PNG has no valid header')
            size=struct.unpack('>II',raw[offset+8:offset+16])
        if kind==b'IDAT':data=True
        if kind==b'IEND':
            if length or end!=len(raw) or not data:
                raise ValueError('Capture PNG has an invalid ending')
            return size
        offset=end
    raise ValueError('Capture PNG has no complete ending')


def capture(root, *, label='frame', timeout=8):
    """Return a PNG path/receipt. Never capture a monitor or move/activate a window."""
    if not safe_checkpoint_part(label,64) or type(timeout) not in (int,float) or not .1<=timeout<=15:
        raise ValueError('Use a plain capture label and timeout between 0.1 and 15 seconds')
    root=Path(root).resolve();config=read(root/'session.json')
    if config.get('allow_capture') is not True:
        raise PermissionError('Prepare this session with --allow-capture')
    if not (root/'install.json').is_file() or (root/'restored.json').exists():
        raise ValueError('Capture requires the current installed session')
    lock=read(Path(config['game'])/'data/.agent-bridge.lock')
    if lock.get('session')!=config['session'] or Path(lock.get('root','')).resolve()!=root:
        raise ValueError('Session no longer owns the game installation')
    if build.host_sources()!=config['host_source']:
        raise ValueError('Capture host sources changed after session preparation')
    tool=config['capture_helper'];helper=Path(tool['path']).resolve()
    if not helper.is_relative_to(root) or helper.is_symlink() or sha(helper)!=tool['sha256'] or sha(build.ROOT/'native/window_capture.cpp')!=tool['source_sha256']:
        raise ValueError('Prepared capture helper changed')
    before=_context(root)
    if before['Session']!=config['session']:
        raise ValueError('Native heartbeat belongs to another session')
    binding=_bound_window(root,config)
    destination=root/'captures'/uuid.uuid4().hex
    if destination.parent.is_symlink():
        raise ValueError('Capture directory must not redirect to another location')
    destination.mkdir(parents=True,exist_ok=False);path=destination/(label+'.png')
    started=time.time()
    try:
        frame=_run_helper(helper,binding,path,timeout)
        after=_context(root)
        if any(before[key]!=after[key] for key in ('Session','Epoch','Mode','Company')):
            raise ValueError('Game context changed during capture; retained image is not a qualified screenshot')
        if _bound_window(root,config)!=binding:
            raise ValueError('Owned game window changed during capture')
        raw=path.read_bytes()
        width,height=_png_size(raw)
        if not 320<=width<=8192 or not 200<=height<=8192 or width*height>20000000 or (width,height)!=(frame.get('width'),frame.get('height')) or frame.get('frames',0)<1 or frame.get('clientOnly') is not True or frame.get('backend')!='windows-graphics-capture-window':
            raise ValueError('Invalid game frame dimensions or backend receipt')
        record={'schema':1,'status':'captured','session':config['session'],'label':label,'path':str(path),
                'sha256':sha(path),'startedUTC':started,'finishedUTC':time.time(),'gameWindow':binding,
                'frame':frame,'before':before,'after':after,'scope':'Current game client only; no desktop/monitor capture, input, injection or engine-frame-export claim'}
        write(destination/'capture.json',record,exclusive=True)
        return record
    except Exception as error:
        write(destination/'failed.json',{'status':'failed','error':str(error),'startedUTC':started})
        raise
