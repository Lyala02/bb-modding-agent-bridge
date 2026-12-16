"""Explicit local configuration and source-bound disposable sessions."""
from pathlib import Path
import hashlib
import os
import re
import secrets
import shutil
import socket
import uuid
import zipfile
from . import build, preserve, process
from .files import read, sha, tree, write, copy_verified, safe_checkpoint_part


def _checkpoint_path(root, relative, *, regular=False):
    """Private fixed-root paths only; never accept a caller source/destination path."""
    relative = Path(relative)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('Checkpoint path leaves its owned root')
    root = Path(root).absolute()
    path = root / relative
    if path == root or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('Checkpoint path leaves its owned root')
    current = path
    while True:
        if current.is_symlink() or (hasattr(current, 'is_junction') and current.is_junction()):
            raise ValueError('Checkpoint links/reparse paths are not supported')
        if current.exists() and getattr(current.stat(), 'st_file_attributes', 0) & 0x400:
            raise ValueError('Checkpoint links/reparse paths are not supported')
        if current == root:
            break
        current = current.parent
    if regular and (not path.is_file() or path.stat().st_size == 0):
        raise ValueError('Owned checkpoint must be a nonempty regular file')
    return path


def _checkpoint_requests(requests, companies):
    if type(requests) is not list or not 1 <= len(requests) <= 32:
        raise ValueError('checkpoint_inputs requires one to 32 explicit records')
    if len({name.casefold() for name in companies}) != len(companies):
        raise ValueError('Checkpoint company aliases are ambiguous')
    seen = set()
    for row in requests:
        if type(row) is not dict or set(row) != {'company', 'name', 'sha256'}:
            raise ValueError('Checkpoint records require only company, name and sha256')
        company, name = row['company'], row['name']
        if (company not in companies or not safe_checkpoint_part(name, 154)
                or not name.endswith('.sav')):
            raise ValueError('Expected an explicitly owned plain save filename')
        matches = [owner for owner in companies if name.startswith(owner+' ') or name.startswith(owner+'_')]
        if matches != [company]:
            raise ValueError('Checkpoint filename owner is foreign or ambiguous')
        suffix = name[len(company)+1:-4]
        if not suffix or (name.startswith(company+' ') and not safe_checkpoint_part(suffix, 50)):
            raise ValueError('Invalid owned checkpoint suffix')
        if name.casefold() in seen:
            raise ValueError('Duplicate checkpoint destination')
        seen.add(name.casefold())
        if not isinstance(row['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', row['sha256']):
            raise ValueError('Checkpoint needs a pinned SHA-256')


def _checkpoint_destination(profile, name):
    destination = _checkpoint_path(profile, 'savegames/'+name)
    if destination.parent.exists() and any(p.name.casefold() == name.casefold() for p in destination.parent.iterdir()):
        raise ValueError('Checkpoint destination already exists')
    return destination


def _checkpoint_build_metadata(root, state, manifest):
    """Bind recorded lineage to the actual packaged runtime/config/plugin bytes."""
    if list(manifest['plugins']) != state['plugins'] or manifest.get('enabled') is not True:
        raise ValueError('Checkpoint build plugin metadata differs')
    runtime = {'Enabled': True, 'Session': state['session'], 'Token': state['token'], 'Company': state['company'],
               'Port': state['port'], 'AllowScripts': state['allow_scripts'], 'AllowMSUUpdates': state['allow_msu_updates'],
               'Protocol': 1, 'Companies': state['companies']}
    config_nut, plugins_nut = build.packaged_config_bytes(runtime, state['plugins'])
    generated = {'agent_bridge/config.nut': config_nut, 'agent_bridge/plugins.nut': plugins_nut}
    plugins = {'agent_bridge_plugins/plugin_%03d.nut' % index: digest
               for index, digest in enumerate(manifest['plugins'].values())}
    expected = (set(state['runtime_source']) | set(generated) | set(plugins))
    with zipfile.ZipFile(Path(root)/'build/mod_agent_bridge.zip') as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) != expected:
            raise ValueError('Checkpoint build payload inventory differs')
        for name, raw in generated.items():
            if archive.read(name) != raw:
                raise ValueError('Checkpoint packaged config/plugin lineage differs')
        for name, digest in {**state['runtime_source'], **plugins}.items():
            if name not in generated and hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise ValueError('Checkpoint packaged source/plugin bytes differ')


def _checkpoint_package_map(value):
    return {r.get('name', Path(r['path']).name): r['sha256'] for r in value['packages']}


def _checkpoint_packages_differ(parent, state):
    return _checkpoint_package_map(parent) != _checkpoint_package_map(state)


def _checkpoint_load_lineage_differs(parent, state, old_doctor, report):
    return (parent.get('exclude_packages', []) != state.get('exclude_packages', [])
            or old_doctor['installed_packages'] != report['installed_packages']
            or old_doctor['compiler_sha256'] != report['compiler_sha256']
            or parent['baseline_sha256'] != sha(Path(state['baseline'])/'manifest.json'))


def _checkpoint_build_lineage_differs(parent, state, old_build, child_build, bridge, child_root):
    return (old_build['source'] != parent['runtime_source'] or old_build['host_source'] != parent['host_source']
            or old_build['package_sha256'] != parent['bridge_sha256'] or sha(bridge) != parent['bridge_sha256']
            or list(old_build['plugins'].values()) != list(child_build['plugins'].values())
            or child_build['source'] != state['runtime_source'] or child_build['host_source'] != state['host_source']
            or child_build['package_sha256'] != sha(Path(child_root)/'build/mod_agent_bridge.zip'))


def _checkpoint_lineage(parent_root, parent, state, report, child_build, child_root):
    """Strict new-path lineage; legacy selectors retain their existing contract."""
    parent_root = Path(parent_root)
    files = {name: _checkpoint_path(parent_root, relative, regular=True) for name, relative in (
        ('session_manifest_sha256', 'session.json'), ('build_manifest_sha256', 'build/manifest.json'),
        ('restoration_sha256', 'restored.json'), ('doctor_sha256', 'doctor.json'),
        ('bridge_sha256', 'build/mod_agent_bridge.zip'))}
    old_build, restored, old_doctor = (read(files[k]) for k in ('build_manifest_sha256', 'restoration_sha256', 'doctor_sha256'))
    baseline = read(Path(parent['baseline'])/'manifest.json')
    if (type(restored.get('original_files_verified')) is not int or restored['original_files_verified'] != len(baseline['files'])
            or restored.get('extra_profile_files') != [] or restored.get('temporary_packages_removed') is not True):
        raise ValueError('Parent restoration is not verified')
    preserve.verify(parent['baseline'], originals=False)
    for key in ('company', 'companies', 'runtime_source', 'host_source'):
        if parent.get(key) != state.get(key):
            raise ValueError('Checkpoint parent lineage differs: '+key)
    for owner in (parent, state):
        if len({str(Path(p).resolve()).casefold() for p in owner['plugins']}) != len(owner['plugins']):
            raise ValueError('Checkpoint plugin list contains ambiguous duplicate sources')
    for key in ('game', 'profile', 'baseline'):
        if Path(parent[key]).resolve() != Path(state[key]).resolve():
            raise ValueError('Checkpoint parent installation/baseline differs')
    for flag in ('allow_scripts', 'allow_capture', 'allow_msu_updates'):
        if type(parent.get(flag)) is not bool or type(state.get(flag)) is not bool or parent[flag] is not state[flag]:
            raise ValueError('Checkpoint parent capability differs: '+flag)
    if (_checkpoint_packages_differ(parent, state)
            or _checkpoint_load_lineage_differs(parent, state, old_doctor, report)
            or _checkpoint_build_lineage_differs(parent, state, old_build, child_build, files['bridge_sha256'], child_root)):
        raise ValueError('Checkpoint parent build/load lineage differs')
    _checkpoint_build_metadata(parent_root, parent, old_build)
    _checkpoint_build_metadata(child_root, state, child_build)
    if state['allow_capture']:
        old_capture, new_capture = parent['capture_helper'], state['capture_helper']
        for key in ('source_sha256', 'compiler_sha256', 'sdk'):
            if old_capture[key] != new_capture[key]:
                raise ValueError('Checkpoint capture build contract differs')
        if new_capture['source_sha256'] != sha(build.ROOT/'native/window_capture.cpp'):
            raise ValueError('Checkpoint capture source changed')
        for owner_root, capture in ((parent_root, old_capture), (Path(child_root), new_capture)):
            try:
                relative = Path(capture['path']).absolute().relative_to(owner_root.absolute())
            except ValueError:
                raise ValueError('Checkpoint capture helper leaves session') from None
            if sha(_checkpoint_path(owner_root, relative, regular=True)) != capture['sha256']:
                raise ValueError('Checkpoint capture helper changed')
    return {'root': str(parent_root.resolve()), 'session': parent['session'], **{key: sha(path) for key, path in files.items()}}


def _checkpoint_rows(parent_root, requests, companies, profile):
    _checkpoint_requests(requests, companies)
    rows = []
    for index, request in enumerate(requests):
        source = _checkpoint_path(parent_root, 'owned-profile/savegames/'+request['name'], regular=True)
        if sha(source) != request['sha256']:
            raise ValueError('Preserved checkpoint changed from its pinned source hash')
        _checkpoint_destination(profile, request['name'])
        rows.append({**request, 'bytes': source.stat().st_size, 'prepared_relative': 'checkpoint-inputs/%03d.sav' % index})
    return rows


def _checkpoint_preinstall(root, state):
    _checkpoint_path(state['profile'], 'savegames')
    preserve.verify(state['baseline'])
    if doctor(state) != read(root/'doctor.json'):
        raise ValueError('Checkpoint current installation/compiler differs from preparation')
    baseline = read(Path(state['baseline'])/'manifest.json')
    expected_profile = {r['relative'] for r in baseline['files'] if r['group']=='profile'}
    expected_mods = {r['relative'] for r in baseline['files'] if r['group']=='mods'}
    rows = state['resume_inputs']
    if type(rows) is not list or not 1 <= len(rows) <= 32:
        raise ValueError('Malformed prepared checkpoint input list')
    if sha(root/'build/manifest.json') != state['resume_build_sha256']:
        raise ValueError('Prepared checkpoint build metadata changed')
    requests = []
    for index, row in enumerate(rows):
        if (set(row) != {'company', 'name', 'sha256', 'bytes', 'prepared_relative'}
                or row['prepared_relative'] != 'checkpoint-inputs/%03d.sav' % index
                or type(row['bytes']) is not int or row['bytes'] <= 0):
            raise ValueError('Malformed prepared checkpoint input')
        requests.append({key: row[key] for key in ('company', 'name', 'sha256')})
    parent_root = Path(state['resume_parent']['root'])
    actual = _checkpoint_lineage(parent_root, read(parent_root/'session.json'), state,
                                 read(root/'doctor.json'), read(root/'build/manifest.json'), root)
    if actual != state['resume_parent']:
        raise ValueError('Checkpoint parent metadata changed after preparation')
    if _checkpoint_rows(parent_root, requests, state['companies'], state['profile']) != rows:
        raise ValueError('Checkpoint source inventory changed after preparation')
    for row in rows:
        source = _checkpoint_path(root, row['prepared_relative'], regular=True)
        if sha(source) != row['sha256'] or source.stat().st_size != row['bytes']:
            raise ValueError('Prepared checkpoint input changed')
    if (set(tree(state['profile'])) != expected_profile
            or {p.name for p in (Path(state['game'])/'data').glob('*.zip')} != expected_mods):
        raise ValueError('Checkpoint original inventory changed before installation')


def _copy_checkpoint_exclusive(source, destination, expected):
    """Only called with the fixed, validated session input and owned save path."""
    _checkpoint_path(Path(source).parent.parent, 'checkpoint-inputs/'+Path(source).name, regular=True)
    if sha(source) != expected:
        raise ValueError('Prepared checkpoint input changed before copy')
    _checkpoint_path(destination.parent.parent, 'savegames/'+destination.name)
    destination.parent.mkdir(parents=True, exist_ok=True)
    _checkpoint_path(destination.parent.parent, 'savegames/'+destination.name)
    with Path(source).open('rb') as incoming, destination.open('xb') as outgoing:
        shutil.copyfileobj(incoming, outgoing)
    if sha(source) != expected or sha(destination) != expected:
        raise ValueError('Checkpoint copy verification failed')


def config(path):
    value = read(path)
    base = Path(path).resolve().parent
    for key in ('game', 'profile', 'sq'):
        if key not in value:
            raise ValueError('Missing configuration: ' + key)
        expanded = Path(os.path.expandvars(os.path.expanduser(value[key])))
        value[key] = str((base / expanded).resolve())
    return value


def doctor(value):
    game, profile, sq = (Path(value[key]) for key in ('game', 'profile', 'sq'))
    problems = []
    for name, path in [('game executable', game / 'win32/BattleBrothers.exe'), ('compiler', sq)]:
        if not path.is_file():
            problems.append('Missing ' + name)
    if not profile.is_dir():
        problems.append('Missing profile directory')
    packages = list((game / 'data').glob('*.zip'))
    if not any(p.name.startswith('mod_modern_hooks') for p in packages):
        problems.append('Modern Hooks package not found')
    if not any(p.name.startswith('mod_msu') for p in packages):
        problems.append('MSU package not found')
    if any(p.name in ('mod_hooks.zip', 'mod_modding_script_hooks.zip') or p.name.startswith('mod_hooks-') for p in packages):
        problems.append('Standalone legacy Script Hooks is outside this toolkit support')
    for path in packages:
        with zipfile.ZipFile(path) as archive:
            if archive.testzip() is not None:
                problems.append('Damaged installed package: ' + path.name)
    return {'ready': not problems, 'problems': problems, 'compiler_sha256': sha(sq) if sq.is_file() else None,
            'installed_packages': {p.name: sha(p) for p in packages}}


def _prepare_baseline_port_package(value, *, company, allow_scripts, allow_capture, allow_msu_updates, plugins, resume, checkpoint_inputs):
    process.require_closed()
    if (Path(value['game'])/'data/.agent-bridge.lock').exists():
        raise ValueError('Another or interrupted session owns the installation; restore it before preparing a new baseline')
    ident = uuid.uuid4().hex
    parent=read(Path(resume)/'session.json') if resume else None
    if parent:
        if parent.get('allow_msu_updates', False) is not allow_msu_updates:
            raise ValueError('Cold continuation must retain the MSU update acknowledgement capability')
        if company is not None and company!=parent['company']:
            raise ValueError('Cold continuation must retain the exact source company')
        company=parent['company']
    company = company or 'AB ' + ident[:12]
    if not safe_checkpoint_part(company,70):
        raise ValueError('Company must be a safe checkpoint prefix')
    additional=value.get('companies',[])
    if not isinstance(additional,list) or any(not safe_checkpoint_part(name,70) for name in additional):
        raise ValueError('Invalid additional disposable company name')
    companies=list(dict.fromkeys([company]+additional))
    if checkpoint_inputs is not None:
        _checkpoint_requests(checkpoint_inputs, companies)
    root = build.ROOT / 'artifacts/sessions' / ident
    root.mkdir(parents=True, exist_ok=False)
    baseline_name=value.get('baseline_name',sha(Path(value['game'])/'win32/BattleBrothers.exe')[:12])
    if not isinstance(baseline_name,str) or not baseline_name or len(baseline_name)>64 or any(not (ch.isalnum() or ch in '-_') for ch in baseline_name):
        raise ValueError('baseline_name must be a safe plain label')
    baseline = build.ROOT / 'artifacts/baselines' / baseline_name
    if baseline.exists():
        manifest = read(baseline / 'manifest.json')
        if manifest['game'] != value['game'] or manifest['profile'] != value['profile']:
            raise ValueError('Existing baseline belongs to another installation/profile')
        preserve.verify(baseline)
    else:
        preserve.snapshot(value['game'], value['profile'], baseline)
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        port = value.get('port', listener.getsockname()[1])
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError('Invalid loopback port')
    state = {**value, 'schema': 1, 'session': ident, 'token': secrets.token_hex(32), 'company': company,
             'port': port, 'allow_scripts': allow_scripts, 'allow_capture': allow_capture, 'allow_msu_updates': allow_msu_updates, 'baseline': str(baseline),
             'plugins': [str(Path(p).resolve()) for p in plugins], 'packages': value.get('packages', []),
             'runtime_source': tree(build.ROOT / 'mod'),'host_source':build.host_sources(),'companies':companies}
    if allow_capture:
        from .capture import build_helper
        state['capture_helper'] = build_helper(root/'capture-tool')
    runtime = {'Enabled': True, 'Session': ident, 'Token': state['token'], 'Company': company,
               'Port': port, 'AllowScripts': allow_scripts, 'AllowMSUUpdates': allow_msu_updates, 'Protocol': 1,'Companies':companies}
    package=build.build(root / 'build', config=runtime, plugins=state['plugins'])
    build.compile_package(value['sq'],package,root/'compiled')
    for row in state['packages']:
        row['path'] = str(Path(row['path']).resolve())
        row['sha256'] = sha(row['path'])
    return root, state, parent, baseline


def _prepare_strict_resume(state, resume, parent, report, checkpoint_inputs, companies, profile, root):
    state['resume_parent'] = _checkpoint_lineage(resume, parent, state, report, read(root/'build/manifest.json'), root)
    state['resume_inputs'] = _checkpoint_rows(resume, checkpoint_inputs, companies, profile)
    state['resume_build_sha256'] = sha(root/'build/manifest.json')
    for row in state['resume_inputs']:
        copy_verified(_checkpoint_path(resume, 'owned-profile/savegames/'+row['name'], regular=True), root/row['prepared_relative'])
        if sha(root/row['prepared_relative']) != row['sha256']:
            raise ValueError('Checkpoint input changed while staging')


def _prepare_legacy_resume(state, resume, parent, report, checkpoint, checkpoint_file, company, root):
    if checkpoint_file:
        if checkpoint or not safe_checkpoint_part(checkpoint_file,154) or not checkpoint_file.endswith('.sav') or not checkpoint_file.startswith(company+'_'):
            raise ValueError('Expected an exact owned native Ironman filename')
        name=checkpoint_file
    else:
        if not safe_checkpoint_part(checkpoint,50):
            raise ValueError('A safe owned checkpoint suffix is required')
        name=company+' '+checkpoint+'.sav'
    old_packages={row.get('name',Path(row['path']).name):row['sha256'] for row in parent['packages']}
    new_packages={row.get('name',Path(row['path']).name):row['sha256'] for row in state['packages']}
    if (parent['runtime_source']!=state['runtime_source'] or old_packages!=new_packages
        or parent.get('exclude_packages',[])!=state.get('exclude_packages',[])
        or list(read(Path(resume)/'build/manifest.json')['plugins'].values())!=list(read(root/'build/manifest.json')['plugins'].values())
        or read(Path(resume)/'doctor.json')['installed_packages']!=report['installed_packages']):
        raise ValueError('Cold checkpoint runtime/load composition differs')
    if not (Path(resume)/'restored.json').is_file():
        raise ValueError('Parent session must be closed, preserved and restored before cold continuation')
    source=Path(resume)/'owned-profile/savegames'/name
    if not source.is_file():raise FileNotFoundError('Owned parent checkpoint absent')
    copy_verified(source,root/'checkpoint-input.sav')
    state['resume']={'name':name,'sha256':sha(source),'parent_manifest_sha256':sha(Path(resume)/'session.json')}


def prepare(config_path, *, company=None, allow_scripts=False, allow_capture=False, allow_msu_updates=False, plugins=(), resume=None, checkpoint=None, checkpoint_file=None, checkpoint_inputs=None):
    if type(allow_msu_updates) is not bool:
        raise ValueError('MSU update acknowledgement capability must be a boolean')
    if checkpoint_inputs is not None and (resume is None or checkpoint is not None or checkpoint_file is not None):
        raise ValueError('checkpoint_inputs requires resume and excludes legacy selectors')
    value = config(config_path)
    report = doctor(value)
    if not report['ready']:
        raise ValueError('; '.join(report['problems']))
    root, state, parent, baseline = _prepare_baseline_port_package(value, company=company, allow_scripts=allow_scripts, allow_capture=allow_capture, allow_msu_updates=allow_msu_updates, plugins=plugins, resume=resume, checkpoint_inputs=checkpoint_inputs)
    if parent and checkpoint_inputs is not None:
        _prepare_strict_resume(state, resume, parent, report, checkpoint_inputs, state['companies'], value['profile'], root)
    elif parent:
        _prepare_legacy_resume(state, resume, parent, report, checkpoint, checkpoint_file, state['company'], root)
    state['bridge_sha256'] = sha(root / 'build/mod_agent_bridge.zip')
    state['baseline_sha256'] = sha(baseline / 'manifest.json')
    write(root / 'session.json', state, exclusive=True)
    write(root / 'doctor.json', report, exclusive=True)
    return root


def _install_strict_checkpoints(root, value):
    journal=read(root/'install.json')
    journal['profile_inputs']=[{**row, 'destination':'savegames/'+row['name'], 'state':'pending'} for row in value['resume_inputs']]
    write(root/'install.json', journal)
    for row in journal['profile_inputs']:
        source=_checkpoint_path(root,row['prepared_relative'],regular=True)
        destination=_checkpoint_destination(value['profile'],row['name'])
        row['state']='copying';write(root/'install.json',journal)
        _copy_checkpoint_exclusive(source,destination,row['sha256'])
        row['state']='installed';write(root/'install.json',journal)


def _install_legacy_checkpoint(root, value):
    source=root/'checkpoint-input.sav';destination=Path(value['profile'])/'savegames'/value['resume']['name']
    if destination.exists() or sha(source)!=value['resume']['sha256']:
        raise ValueError('Cold checkpoint destination exists or input changed')
    journal=read(root/'install.json');journal['profile_input']=value['resume'];write(root/'install.json',journal)
    copy_verified(source,destination)


def install(root):
    root = Path(root)
    value = read(root / 'session.json')
    process.require_closed()
    if tree(build.ROOT / 'mod') != value['runtime_source']:
        raise ValueError('Bridge runtime changed since preparation')
    if build.host_sources()!=value['host_source']:
        raise ValueError('Framework host changed since preparation')
    package = root / 'build/mod_agent_bridge.zip'
    if sha(package) != value['bridge_sha256'] or sha(Path(value['baseline']) / 'manifest.json') != value['baseline_sha256']:
        raise ValueError('Prepared package/baseline changed')
    inputs = [(package, 'mod_agent_bridge.zip')]
    for row in value['packages']:
        if sha(row['path']) != row['sha256']:
            raise ValueError('Candidate package changed')
        inputs.append((row['path'], row.get('name', Path(row['path']).name)))
    if 'resume_inputs' in value:
        _checkpoint_preinstall(root, value)
    lock = Path(value['game']) / 'data/.agent-bridge.lock'
    write(lock, {'session': value['session'], 'root': str(root.resolve())}, exclusive=True)
    try:
        preserve.install(value['baseline'], root, inputs, value.get('exclude_packages',[]))
        if 'resume_inputs' in value:
            _install_strict_checkpoints(root, value)
        if value.get('resume'):
            _install_legacy_checkpoint(root, value)
    except Exception:
        # Keep the lock if the journal exists: a partial installation needs restore.
        if not (root / 'install.json').exists():
            lock.unlink()
        raise
    return {'installed': True, 'session': value['session']}


def restore(root):
    root = Path(root)
    value = read(root / 'session.json')
    process.require_closed()
    lock = Path(value['game']) / 'data/.agent-bridge.lock'
    if not lock.is_file() or read(lock)['session'] != value['session']:
        raise ValueError('Session does not own the installation lock')
    result = preserve.restore(value['baseline'], root, [name+separator for name in value.get('companies',[value['company']]) for separator in (' ','_')])
    lock.unlink()
    return result
