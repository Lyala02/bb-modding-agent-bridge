"""Share verified immutable payloads across complete sibling baselines."""

import os
from pathlib import Path
import stat
from uuid import uuid4

from .files import read, sha


if os.name == 'nt':
    import ctypes
    from ctypes import wintypes

    class _StreamData(ctypes.Structure):
        _fields_ = [('size', ctypes.c_longlong), ('name', wintypes.WCHAR * 296)]

    _kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    _first_stream = _kernel.FindFirstStreamW
    _first_stream.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(_StreamData), wintypes.DWORD]
    _first_stream.restype = wintypes.HANDLE
    _next_stream = _kernel.FindNextStreamW
    _next_stream.argtypes = [wintypes.HANDLE, ctypes.POINTER(_StreamData)]
    _next_stream.restype = wintypes.BOOL
    _close_stream = _kernel.FindClose
    _close_stream.argtypes = [wintypes.HANDLE]
    _close_stream.restype = wintypes.BOOL
    _get_security = ctypes.WinDLL('advapi32', use_last_error=True).GetFileSecurityW
    _get_security.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.LPVOID,
                              wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    _get_security.restype = wintypes.BOOL

    def _windows_security(path):
        path = str(path)
        path = '\\\\?\\UNC\\' + path[2:] if path.startswith('\\\\') else '\\\\?\\' + path
        data = _StreamData()
        handle = _first_stream(path, 0, ctypes.byref(data), 0)
        if handle == ctypes.c_void_p(-1).value:
            return None
        try:
            if (data.name != '::$DATA' or _next_stream(handle, ctypes.byref(data))
                    or ctypes.get_last_error() != 38):  # ERROR_HANDLE_EOF
                return None
        finally:
            _close_stream(handle)
        size = wintypes.DWORD()
        flags = 0x7  # Owner, group and discretionary ACL.
        _get_security(path, flags, None, 0, ctypes.byref(size))
        if not size.value:
            return None
        descriptor = ctypes.create_string_buffer(size.value)
        if _get_security(path, flags, descriptor, len(descriptor), ctypes.byref(size)):
            return descriptor.raw
        return None


def _identity(info):
    return info.st_dev, info.st_ino


def _version(info):
    return _identity(info), info.st_size, info.st_mtime_ns


def _regular(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or not info.st_ino
            or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or path.resolve(strict=True) != path):
        return None
    return info


def _shareable_metadata(path, info):
    metadata = (stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid, info.st_mtime_ns)
    if os.name == 'nt':
        attributes = info.st_file_attributes
        unsupported = (stat.FILE_ATTRIBUTE_READONLY | stat.FILE_ATTRIBUTE_SPARSE_FILE
                       | stat.FILE_ATTRIBUTE_ENCRYPTED | stat.FILE_ATTRIBUTE_OFFLINE)
        security = None if attributes & unsupported else _windows_security(path)
        return None if security is None else (*metadata, attributes, security)
    if hasattr(os, 'listxattr') and os.listxattr(path, follow_symlinks=False):
        return None
    return metadata


def catalog(game, profile, output):
    """Only sealed, matching baselines can supply donor paths."""
    candidates = {}
    try:
        siblings = sorted(output.parent.iterdir(), reverse=True)
    except OSError:
        return candidates
    for sibling in siblings:
        try:
            if (sibling == output or sibling.is_symlink() or not sibling.is_dir()
                    or sibling.resolve() != sibling
                    or sibling.is_relative_to(game) or sibling.is_relative_to(profile)):
                continue
            manifest_path = sibling / 'manifest.json'
            if _regular(manifest_path) is None:
                continue
            manifest = read(manifest_path)
            if (manifest.get('schema'), manifest.get('game'), manifest.get('profile')) != (1, str(game), str(profile)):
                continue
            rows = {}
            for row in manifest['files']:
                group, relative = row['group'], Path(row['relative'])
                if group not in ('mods', 'profile') or not relative.parts or relative.anchor or '..' in relative.parts:
                    raise ValueError('Invalid baseline path')
                path = sibling / group / relative
                if path in rows:
                    raise ValueError('Repeated baseline path')
                rows[path] = (row['sha256'], row['bytes'])
            for path, key in rows.items():
                candidates.setdefault(key, []).append(path)
        except (OSError, RuntimeError, KeyError, AttributeError, TypeError, ValueError):
            # A missing or unreadable older baseline is never needed for a fresh snapshot.
            continue
    return candidates


def reuse_copy(backup, digest, size, candidates):
    """Keep the ordinary verified copy unless an eligible donor can replace it atomically."""
    if not candidates:
        return
    try:
        staged = backup.stat()
        metadata = _shareable_metadata(backup, staged)
    except OSError:
        return
    if metadata is None:
        return
    identities = {}
    for path in candidates:
        try:
            info = _regular(path)
        except (OSError, RuntimeError):
            continue
        if info is not None and info.st_size == size and info.st_dev == staged.st_dev:
            identities.setdefault(_identity(info), []).append((path, info))

    for aliases in identities.values():
        donor, info = aliases[0]
        if info.st_nlink != len(aliases) or info.st_nlink >= 1000:
            continue
        temporary = backup.with_name(f'.bridge-backup-{uuid4().hex}.tmp')
        linked = False
        try:
            if _shareable_metadata(donor, info) != metadata or sha(donor) != digest:
                continue
            current = donor.lstat()
            if _version(current) != _version(info) or current.st_nlink != len(aliases):
                continue
            os.link(donor, temporary)
            linked = True
            if _version(temporary.lstat()) != _version(info) or _version(backup.lstat()) != _version(staged):
                continue
            os.replace(temporary, backup)
            return
        except OSError:
            # Permission, link count or filesystem limitations leave the staged copy valid.
            continue
        finally:
            if linked:
                temporary.unlink(missing_ok=True)
