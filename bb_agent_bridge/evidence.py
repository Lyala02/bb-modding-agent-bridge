"""Native error rows and driver failures are distinct observations."""
from html.parser import HTMLParser
from pathlib import Path
from . import __version__
from .files import read, sha, write


class Log(HTMLParser):
    def __init__(self):
        super().__init__()
        self.native_errors = 0
        self.messages = []
        self.capture = False
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get('class', '').split()
        if tag == 'div' and 'row' in classes and ('error' in classes or 'critical' in classes):
            self.native_errors += 1
        if tag == 'div' and 'text' in classes:
            self.capture = True
    def handle_endtag(self, tag):
        if tag == 'div':
            self.capture = False
    def handle_data(self, value):
        if self.capture:
            self.messages.append(value)


def require_clean(result):
    """Pipeline hygiene gate, separate from consumer semantic acceptance."""
    if (result['native_error_rows'] or result['driver_failures'] or not result['all_commands_acknowledged']
        or result.get('native_log_fresh') is not True or result.get('game_connection_observed') is not True):
        raise ValueError('Native evidence is not clean: inspect log provenance, connection, errors, driver failures and outstanding commands')
    return result


def provenance(session, config, log, digest):
    """A restored baseline log cannot qualify a process that never connected."""
    launch_path, status_path = session/'launched.json', session/'game-status.json'
    launch = read(launch_path) if launch_path.is_file() else {}
    status = read(status_path) if status_path.is_file() else {}
    started = launch.get('launch_started')
    valid_start = type(started) in (int,float) and started > 0
    received = status.get('HostReceived')
    connected = (valid_start and status.get('Session') == config['session']
                 and type(received) in (int,float) and received >= started)
    baseline = read(Path(config['baseline'])/'manifest.json')
    original = next((row['sha256'] for row in baseline['files']
                     if row['group'] == 'profile' and row['relative'] == 'log.html'),None)
    same = original is not None and digest == original
    modified = log.stat().st_mtime
    fresh = valid_start and modified >= started-2 and not same
    reason = ('owned_launch_unavailable' if not valid_start else 'unchanged_baseline' if same
              else 'predates_owned_launch' if modified < started-2 else 'changed_after_owned_launch')
    return {'native_log_fresh': bool(fresh), 'game_connection_observed': bool(connected),
            'log_provenance': {'reason':reason,'matches_baseline':same,
                               'source_mtime':modified,'launch_started':started}}


def collect(session):
    session = Path(session)
    config = read(session / 'session.json')
    log = Path(config['profile']) / 'log.html'
    parser = Log()
    if log.exists():
        raw = log.read_bytes()
        (session / 'native-log.html').write_bytes(raw)
        parser.feed(raw.decode('utf-8', errors='replace'))
    else:
        raise FileNotFoundError('Native log absent; cannot accept a native session')
    responses = [read(path) for path in sorted((session / 'results').glob('*.json'))]
    commands = list((session / 'commands').glob('*.json'))
    digest = sha(log)
    result = {'schema': 1, 'framework_version': __version__, 'session': config['session'],
              'log_sha256': digest, 'native_error_rows': parser.native_errors,
              'driver_failures': [message for message in parser.messages if '[AgentBridge] FAIL' in message],
              'commands': len(commands), 'responses': len(responses),
              'failed_actions': [r['ID'] for r in responses if not r['Success']],
              'all_commands_acknowledged': len(commands) == len(responses),
              'native_acceptance': False, 'human_visual_approval': False,
              'runtime_manifest_sha256': sha(session / 'build/manifest.json')}
    result.update(provenance(session,config,log,digest))
    write(session / 'evidence.json', result)
    return result
