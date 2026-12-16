"""Deterministic owned-file packaging; compiling is separate from deployment."""
from pathlib import Path
import subprocess
import zipfile
from . import __version__
from .files import sha, tree, write

ROOT = Path(__file__).resolve().parents[1]


def host_sources():
    result = {p.relative_to(ROOT).as_posix():sha(p) for folder in ('bb_agent_bridge','tools')
              for p in sorted((ROOT/folder).glob('*.py'))}
    result.update({p.relative_to(ROOT).as_posix():sha(p) for p in sorted((ROOT/'native').glob('*.cpp'))})
    return result


def compile_script(sq, source, output, *, label=None):
    """Use the same compiler checks for local sources, session payloads and consumer mods."""
    source, output = Path(source), Path(output)
    if output.exists():
        raise FileExistsError(output)
    result = subprocess.run([str(sq), '-c', '-o', str(output), str(source)],
                            capture_output=True, text=True)
    log = result.stdout + result.stderr
    name = label or str(source)
    if result.returncode or result.stderr.strip() or 'AN ERROR HAS' in log or 'COMPILE ERROR' in log:
        raise RuntimeError(f'Squirrel compile failed for {name}\n{log}')
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError(f'Squirrel compiler produced no bytecode for {name}\n{log}')


def compile_sources(sq, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    sources = sorted((ROOT / 'mod').rglob('*.nut'))
    for index, source in enumerate(sources):
        compile_script(sq, source, output / f'{index}.cnut', label=source.relative_to(ROOT).as_posix())
    return len(sources)


def packaged_config_bytes(runtime, plugins):
    """config.nut and plugins.nut bytes for one packaged runtime."""
    config_nut = None
    if runtime is not None:
        config_nut = ('::AgentBridgeConfig <- ' + squirrel(runtime) + ';\n').encode()
    plugins_nut = ('\n'.join('::include("agent_bridge_plugins/plugin_%03d");' % index
                             for index in range(len(plugins))) + '\n').encode()
    return config_nut, plugins_nut


def build(output, *, config=None, plugins=()):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    files = {name: (ROOT / 'mod' / name).read_bytes() for name in tree(ROOT / 'mod')}
    config_nut, plugins_nut = packaged_config_bytes(config, plugins)
    if config is not None:
        files['agent_bridge/config.nut'] = config_nut
    for index, plugin in enumerate(plugins):
        plugin = Path(plugin).resolve()
        name = f'agent_bridge_plugins/plugin_{index:03}.nut'
        files[name] = plugin.read_bytes()
    files['agent_bridge/plugins.nut'] = plugins_nut
    package = output / 'mod_agent_bridge.zip'
    with zipfile.ZipFile(package, 'x', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, raw in sorted(files.items()):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, raw)
    with zipfile.ZipFile(package) as archive:
        failed = archive.testzip()
        if failed is not None:
            raise RuntimeError(f'Bridge package failed its CRC check for {failed}')
    manifest = {'schema': 1, 'version': __version__, 'enabled': bool(config and config.get('Enabled')),
                'source': tree(ROOT / 'mod'), 'package_sha256': sha(package),
                'host_source':host_sources(),
                'plugins': {str(p): sha(p) for p in plugins}, 'payload_files': len(files)}
    write(output / 'manifest.json', manifest, exclusive=True)
    return package


def compile_package(sq, package, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(package) as archive:
        for index, name in enumerate(n for n in archive.namelist() if n.endswith('.nut')):
            source = output / f'{index}.nut'
            source.write_bytes(archive.read(name))
            compile_script(sq, source, output / f'{index}.cnut', label=name)


def squirrel(value):
    """JSON-like config to Squirrel without treating JSON object syntax as Squirrel."""
    import json
    if value is None:
        return 'null'
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, (int, float, str)):
        return json.dumps(value, ensure_ascii=True, allow_nan=False)
    if isinstance(value, list):
        return '[' + ','.join(squirrel(v) for v in value) + ']'
    if isinstance(value, dict):
        return '{' + ','.join('[' + squirrel(k) + ']=' + squirrel(v) for k, v in value.items()) + '}'
    raise TypeError('Unsupported config value')
