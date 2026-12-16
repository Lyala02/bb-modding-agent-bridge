"""Immutable baselines and journaled, owned-file restoration."""
from pathlib import Path
from . import backup_reuse
from .files import copy_verified, read, sha, tree, within, write


def snapshot(game, profile, output):
    game, profile, output = Path(game).resolve(), Path(profile).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError('Baseline already exists')
    if not (game / 'data').is_dir() or not profile.is_dir():
        raise ValueError('Game data and profile directories must already exist')
    if output.is_relative_to(profile) or output.is_relative_to(game):
        raise ValueError('Baseline must be outside protected inputs')
    output.mkdir(parents=True)
    candidates = backup_reuse.catalog(game, profile, output)
    rows = []
    inputs = [('profile', profile, path) for path in sorted(profile.rglob('*')) if path.is_file()]
    inputs += [('mods', game / 'data', path) for path in sorted((game / 'data').glob('*.zip'))]
    for group, root, path in inputs:
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError('Protected path is not a regular contained file')
        relative = path.relative_to(root).as_posix()
        backup = within(output, group + '/' + relative)
        digest = copy_verified(path, backup)
        size = backup.stat().st_size
        backup_reuse.reuse_copy(backup, digest, size, candidates.get((digest, size)))
        rows.append({'group': group, 'relative': relative, 'sha256': digest, 'bytes': size})
    manifest = {'schema': 1, 'game': str(game), 'profile': str(profile), 'files': rows}
    write(output / 'manifest.json', manifest, exclusive=True)
    return manifest


def verify(baseline, *, originals=True):
    baseline = Path(baseline)
    manifest = read(baseline / 'manifest.json')
    for row in manifest['files']:
        if sha(within(baseline, row['group'] + '/' + row['relative'])) != row['sha256']:
            raise ValueError('Baseline backup changed')
        if originals:
            root = Path(manifest['profile']) if row['group'] == 'profile' else Path(manifest['game']) / 'data'
            path = within(root, row['relative'])
            if not path.is_file() or sha(path) != row['sha256']:
                raise ValueError('Original differs: ' + row['group'] + '/' + row['relative'])
    return len(manifest['files'])


def install(baseline, session, packages, exclude=()):
    """Journal every exact destination before touching it. An interrupted install is restorable."""
    baseline, session = Path(baseline), Path(session)
    verify(baseline)
    manifest=read(baseline / 'manifest.json')
    data = Path(manifest['game']) / 'data'
    original_mods={row['relative']:row for row in manifest['files'] if row['group']=='mods'}
    expected_profile={row['relative'] for row in manifest['files'] if row['group']=='profile'}
    if set(tree(manifest['profile']))!=expected_profile or {p.name for p in data.glob('*.zip')}!=set(original_mods):
        raise ValueError('Original file inventory changed before installation')
    plan = []
    for source, name in packages:
        source = Path(source).resolve()
        if Path(name).name != name or not name.endswith('.zip'):
            raise ValueError('Package name must be a plain ZIP filename')
        plan.append({'name': name, 'source': str(source), 'sha256': sha(source)})
    for name in exclude:
        if name not in original_mods or Path(name).name!=name:
            raise ValueError('Excluded package is not an original owned baseline entry')
        plan.append({'name':name,'remove':True,'sha256':original_mods[name]['sha256']})
    if len({row['name'] for row in plan}) != len(plan):
        raise ValueError('Duplicate install destination')
    journal={'packages':plan}
    for row in plan:row['state']='pending'
    write(session / 'install.json', journal, exclusive=True)
    for row in plan:
        row['state']='copying';write(session/'install.json',journal)
        if row.get('remove'):
            within(data,row['name']).unlink()
        else:
            copy_verified(row['source'], within(data, row['name']))
        row['state']='removed' if row.get('remove') else 'installed';write(session/'install.json',journal)
    return plan


def restore(baseline, session, save_prefixes):
    baseline, session = Path(baseline), Path(session)
    verify(baseline, originals=False)
    manifest = read(baseline / 'manifest.json')
    profile, data = Path(manifest['profile']), Path(manifest['game']) / 'data'
    originals = {(row['group'], row['relative']): row for row in manifest['files']}
    known = {name for group, name in originals if group == 'profile'}
    extra = set(tree(profile)) - known
    permitted = set()
    for name in extra:
        if name.startswith('savegames/') and any(Path(name).name.startswith(prefix) for prefix in save_prefixes):
            permitted.add(name)
        else:
            raise ValueError('Unknown new profile file; preserve/review explicitly: ' + name)
    plan = read(session / 'install.json')['packages'] if (session / 'install.json').exists() else []
    names = {row['name'] for row in plan}
    original_mods = {name for group, name in originals if group == 'mods'}
    unexpected = {p.name for p in data.glob('*.zip')} - original_mods - names
    if unexpected:
        raise ValueError('Unknown new mod package; stop before restoration')
    for row in plan:
        path = within(data, row['name'])
        if path.exists() and sha(path) != row['sha256'] and row.get('state')!='copying':
            raise ValueError('Installed test package changed; preserve before restoration')
    # Retain changed originals and owned new files before restoring anything.
    for row in manifest['files']:
        root = profile if row['group'] == 'profile' else data
        path = within(root, row['relative'])
        if path.exists() and sha(path) != row['sha256']:
            copy_verified(path, within(session / 'changed-inputs', row['group'] + '/' + row['relative']))
    for name in permitted:
        path = within(profile, name)
        copy_verified(path, within(session / 'owned-profile', name))
    for row in plan:
        path=within(data,row['name'])
        if path.exists() and sha(path)!=row['sha256']:
            copy_verified(path,within(session/'changed-inputs','mods/'+row['name']))
    for row in manifest['files']:
        root = profile if row['group'] == 'profile' else data
        copy_verified(within(baseline, row['group'] + '/' + row['relative']), within(root, row['relative']))
    for name in permitted:
        within(profile, name).unlink()
    for row in plan:
        if ('mods', row['name']) not in originals:
            within(data, row['name']).unlink(missing_ok=True)
    count = verify(baseline)
    if set(tree(profile)) != known:
        raise ValueError('Profile inventory did not restore')
    result = {'original_files_verified': count, 'extra_profile_files': [], 'temporary_packages_removed': True}
    write(session / 'restored.json', result)
    return result
