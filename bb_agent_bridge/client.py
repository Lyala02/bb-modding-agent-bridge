"""Python agent API. A timeout means unknown outcome, not permission to replay."""
from pathlib import Path
import math
import time
from .files import read
from .transport import Mailbox


class ActionError(RuntimeError):
    def __init__(self, response):
        self.response = response
        super().__init__(response.get('Error', 'Native command failed'))


class Client:
    def __init__(self, session):
        self.root = Path(session).resolve()
        self.mailbox = Mailbox(self.root)

    def status(self):
        status=read(self.root / 'game-status.json')
        if time.time()-status.get('HostReceived',0)>5:
            raise TimeoutError('Native heartbeat is stale; inspect the game/host connection')
        return status

    def call(self, action, args=None, *, epoch=None, timeout=30, envelope=False):
        if epoch is None:
            epoch = self.status()['Epoch']
        command = self.mailbox.enqueue(action, {} if args is None else args, epoch)
        response = self.wait(command['ID'], timeout)
        self.last_response=response
        if not response['Success']:
            raise ActionError(response)
        return response if envelope else response.get('Result')

    def wait(self, ident, timeout=30):
        destination = self.root / 'results' / f'{ident:06}.json'
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if destination.exists():
                return read(destination)
            time.sleep(.1)
        raise TimeoutError(f'Command {ident} still pending; inspect/recover this ID before continuing')

    def script(self, code, *, timeout=30, **kwargs):
        return self.call('dev.eval', {'Code': code}, timeout=timeout, **kwargs)

    def capture(self, label='frame', *, timeout=8):
        from .capture import capture
        return capture(self.root,label=label,timeout=timeout)

    def acknowledge_msu_updates(self, *, timeout=10):
        """Inspect once, request one normal acknowledgement, then observe only."""
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('Expected a positive finite acknowledgement timeout')
        if read(self.root / 'session.json').get('allow_msu_updates') is not True:
            raise ValueError('Session does not allow MSU update acknowledgement')
        context = self.status()
        if context.get('Mode') != 'menu':
            raise RuntimeError('MSU update acknowledgement requires the main menu')
        epoch = context['Epoch']
        deadline = time.monotonic() + timeout
        def budget():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('MSU acknowledgement outcome is unknown; inspect the original request without replay')
            return remaining
        view = self.call('menu.msu_updates.inspect', epoch=epoch, timeout=budget())
        budget()
        snapshot = view.get('Snapshot')
        if not isinstance(snapshot, str) or not snapshot or len(snapshot) > 128 or view.get('State') != 'Full':
            raise RuntimeError('Unrecognized MSU update inspection; no acknowledgement requested')
        requested = self.call('menu.msu_updates.ack', {'Snapshot': snapshot}, epoch=epoch, timeout=budget())
        budget()
        if requested != {'Requested': True, 'Snapshot': snapshot}:
            raise RuntimeError('Unexpected MSU acknowledgement; inspect the original request without replay')
        while True:
            observed = self.call('menu.msu_updates.status', {'Snapshot': snapshot}, epoch=epoch, timeout=budget())
            budget()
            if observed.get('Snapshot') != snapshot or observed.get('Requested') is not True:
                raise RuntimeError('Unexpected MSU settlement; inspect without replay')
            if observed.get('Settled') is True:
                return observed
            time.sleep(min(.25, budget()))

    def wait_ready(self, timeout=60, *, after_epoch=None):
        if after_epoch is not None and (type(after_epoch) is not int or after_epoch < 0):
            raise ValueError('after_epoch must be a nonnegative integer')
        started = time.time()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                status = self.status()
                if (status.get('Ready') and status.get('HostReceived', 0) >= started
                    and (after_epoch is None or status.get('Epoch', -1) > after_epoch)):
                    return status
            except (FileNotFoundError,TimeoutError):
                pass
            time.sleep(.25)
        raise TimeoutError('Native bridge did not become ready')
