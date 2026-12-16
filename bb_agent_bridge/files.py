"""Content identity, bounded paths and atomic JSON; no game dependencies."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import shutil
import uuid
import time
from contextlib import contextmanager


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    for attempt in range(51):
        try:
            return json.loads(Path(path).read_text(encoding='utf-8-sig'))
        except PermissionError:
            if attempt==50:raise
            time.sleep(.02)


def write(path, value, *, exclusive=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        temporary.write_bytes(raw)
        for attempt in range(51):
            try:
                if exclusive:
                    os.link(temporary,path)  # Atomic publish, refusing an existing destination.
                else:
                    os.replace(temporary,path)
                break
            except PermissionError:
                # Windows readers/virus scanners can briefly hold a no-delete share.
                if attempt==50:raise
                time.sleep(.02)
    finally:
        temporary.unlink(missing_ok=True)


def within(root, relative):
    root = Path(root).resolve()
    path = (root / relative).resolve()
    if path == root or not path.is_relative_to(root):
        raise ValueError('Path leaves its declared root')
    return path


def safe_checkpoint_part(value, maximum=150):
    """Same portable Windows component rules on every host running the SDK."""
    if not isinstance(value, str) or not value or len(value.encode('utf-8')) > maximum:
        return False
    if value.startswith(' ') or value.endswith((' ','.')) or any(ord(ch) < 32 or ord(ch) == 127 or ch in '<>:"/\\|?*' for ch in value):
        return False
    stem = value.split('.', 1)[0].upper()
    return stem not in {'CON', 'PRN', 'AUX', 'NUL', *(f'{kind}{n}' for kind in ('COM', 'LPT') for n in '123456789¹²³')}


def copy_verified(source, destination):
    source, destination = Path(source), Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    digest = sha(destination)
    if sha(source) != digest:
        raise ValueError('Copy verification failed')
    return digest


def tree(root):
    root = Path(root).resolve()
    result = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('Symlinks are not supported in protected inputs')
        if path.is_file():
            result[path.relative_to(root).as_posix()] = sha(path)
    return result


@contextmanager
def temporary_directory(root):
    """Ordinary workspace ACLs also let the separate native compiler write here."""
    root = Path(root).resolve()
    path = root / uuid.uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    try:
        yield path
    finally:
        resolved = path.resolve()
        if path.is_symlink() or resolved == root or not resolved.is_relative_to(root):
            raise ValueError('Temporary cleanup target leaves declared workspace')
        shutil.rmtree(resolved)
