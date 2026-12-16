"""Sequential named-action plans, independent expected facts and retained failures."""
from .files import write
from .client import ActionError
import time


def require_passed(report):
    """A summary cannot override a failed, missing or malformed named case."""
    if (not isinstance(report, dict) or report.get('schema') != 1
        or report.get('all_passed') is not True or not isinstance(report.get('cases'), list)
        or not report['cases'] or any(not isinstance(row, dict)
            or not isinstance(row.get('case'), str) or not row['case'].strip()
            or row.get('passed') is not True for row in report['cases'])):
        raise ValueError('Scenario must explicitly pass every named case in a nonempty schema-1 report')
    return report


def lookup(value, path):
    for key in path.split('.') if path else []:
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def wait_settled(result, step, started, previous):
    return (result.get('HostReceived',0)>=started
        and (not step.get('epoch_after_previous') or result['Epoch']>previous)
        and all(lookup(result,path)==expected for path,expected in step['wait'].items()))


def accept_settings_defaults(client, step, result, started, defaults_accepted, remaining):
    if not (step.get('accept_defaults') and not defaults_accepted
            and result.get('HostReceived',0)>=started and result.get('Mode')=='menu'
            and result.get('SettingsVisible') and not result.get('SettingsAnimating')):
        return False
    # One explicit acceptance per wait. A still-fresh old
    # heartbeat cannot authorize another mutation after ack.
    client.call('settings.accept_defaults',epoch=result['Epoch'],timeout=remaining)
    return True


def run(client, plan):
    if plan.get('schema') != 1 or not isinstance(plan.get('steps'), list):
        raise ValueError('Unsupported plan schema')
    rows = []
    observations={}
    for step in plan['steps']:
        row = {'case': step['case'], 'action': step.get('action','wait'), 'passed': False}
        try:
            if 'wait' in step:
                deadline=time.monotonic()+step.get('timeout',60)
                started=time.time()
                previous=getattr(client,'last_response',{}).get('Epoch',-1)
                defaults_accepted=False
                while True:
                    if time.monotonic()>=deadline:raise TimeoutError('Native context condition did not settle')
                    try:result=client.status()
                    except (FileNotFoundError,TimeoutError):
                        if time.monotonic()>=deadline:raise TimeoutError('Native heartbeat did not resume during wait')
                        time.sleep(.25);continue
                    remaining=deadline-time.monotonic()
                    if remaining<=0:raise TimeoutError('Native context condition did not settle')
                    if accept_settings_defaults(client, step, result, started, defaults_accepted, remaining):
                        defaults_accepted=True
                        started=time.time()
                        time.sleep(.25);continue
                    if wait_settled(result, step, started, previous):break
                    if time.monotonic()>=deadline:raise TimeoutError('Native context condition did not settle')
                    time.sleep(.25)
            else:
                try:
                    result = client.call(step['action'], step.get('args', {}), timeout=step.get('timeout', 30))
                except ActionError as error:
                    if 'expect_error' not in step or step['expect_error'] not in str(error):raise
                    result={'ExpectedError':str(error)}
                else:
                    if 'expect_error' in step:raise AssertionError('Expected refusal did not occur')
            for path, expected in step.get('expect', {}).items():
                actual = lookup(result, path)
                if type(actual) is not type(expected) or actual != expected:
                    raise AssertionError('Independent expectation differs: ' + path)
            if 'same_as' in step and result!=observations[step['same_as']]:
                raise AssertionError('Observed result differs from retained pre-operation facts')
            if 'save_as' in step:observations[step['save_as']]=result
            row.update(passed=True, result=result)
        except Exception as error:
            row['error'] = str(error)
            rows.append(row)
            write(client.root / 'suite-report.json', {'schema': 1, 'all_passed': False, 'cases': rows})
            raise
        rows.append(row)
        write(client.root / 'suite-report.json', {'schema': 1, 'all_passed': False, 'cases': rows})
    report = {'schema': 1, 'all_passed': bool(rows), 'cases': rows}
    write(client.root / 'suite-report.json', report)
    return report
