"""Authenticated loopback mailbox. Mutations are never retried under a new identity."""
from __future__ import annotations
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import threading
import time
from urllib.parse import parse_qs, urlsplit
from .files import read, write

MAX_BODY = 1024 * 1024


def request_hash(request):
    content = {key: value for key, value in request.items() if key not in ('Token', 'RequestHash')}
    return hashlib.sha256(json.dumps(content, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


class Mailbox:
    def __init__(self, session):
        self.root = Path(session)
        self.config = read(self.root / 'session.json')
        self.lock = threading.Lock()
        for directory in ('commands', 'results'):
            (self.root / directory).mkdir(exist_ok=True)

    def enqueue(self, action, args, epoch):
        with self.lock:
            if any(not (self.root / 'results' / path.name).exists() for path in (self.root / 'commands').glob('*.json')):
                raise RuntimeError('A command remains pending; inspect its outcome before sending another')
            ident = 1 + max([int(p.stem) for p in (self.root / 'commands').glob('*.json')] + [0])
            command = {'Protocol': 1, 'Session': self.config['session'], 'ID': ident,
                       'Epoch': epoch, 'Action': action, 'Args': args}
            command['RequestHash'] = request_hash(command)
            if len(json.dumps(command).encode()) > MAX_BODY:
                raise ValueError('Command exceeds transport bound')
            write(self.root / 'commands' / f'{ident:06}.json', command, exclusive=True)
            return command

    def pending(self):
        with self.lock:
            for path in sorted((self.root / 'commands').glob('*.json')):
                if not (self.root / 'results' / path.name).exists():
                    return read(path)
        return None

    def complete(self, response):
        if type(response.get('ID')) is not int or response['ID'] < 1:
            raise ValueError('Invalid result identity')
        path = self.root / 'commands' / f"{response['ID']:06}.json"
        if not path.exists():
            raise ValueError('Result has no matching command')
        command = read(path)
        if response.get('Session') != command['Session'] or response.get('RequestHash') != command['RequestHash']:
            raise ValueError('Result belongs to another request/session')
        if type(response.get('Success')) is not bool:
            raise ValueError('Result must declare success')
        destination = self.root / 'results' / path.name
        with self.lock:
            if destination.exists():
                if read(destination) != response:
                    raise ValueError('Conflicting duplicate result')
            else:
                write(destination, response, exclusive=True)


def server(session, port=None):
    mailbox = Mailbox(session)

    class Handler(BaseHTTPRequestHandler):
        def handle(self):
            try:super().handle()
            except (ConnectionResetError,BrokenPipeError):pass  # Expected when Coherent closes/reconnects.

        def log_message(self, *_args):
            pass  # URLs contain a per-session credential; never log them.

        def reply(self, value, status=200):
            raw = json.dumps(value, ensure_ascii=False, allow_nan=False).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(raw)

        def do_OPTIONS(self):
            self.reply({})

        def authenticated(self):
            supplied = parse_qs(urlsplit(self.path).query).get('token', [''])[0]
            return secrets.compare_digest(supplied, mailbox.config['token'])

        def do_GET(self):
            if not self.authenticated():
                return self.reply({'Error': 'Unauthorized'}, 403)
            if urlsplit(self.path).path != '/poll':
                return self.reply({'Error': 'Unknown endpoint'}, 404)
            self.reply(mailbox.pending())

        def do_POST(self):
            if not self.authenticated():
                return self.reply({'Error': 'Unauthorized'}, 403)
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if size < 1 or size > MAX_BODY:
                    return self.reply({'Error': 'Body bound'}, 413)
                value = json.loads(self.rfile.read(size))
                if not isinstance(value, dict):
                    raise ValueError('Expected object')
                endpoint = urlsplit(self.path).path
                if endpoint == '/result':
                    mailbox.complete(value)
                elif endpoint == '/heartbeat':
                    if value.get('Session') != mailbox.config['session'] or type(value.get('Epoch')) is not int:
                        raise ValueError('Invalid heartbeat')
                    write(mailbox.root / 'game-status.json', {**value,'HostReceived':time.time()})
                else:
                    return self.reply({'Error': 'Unknown endpoint'}, 404)
                self.reply({'OK': True})
            except (ValueError, KeyError, TypeError, json.JSONDecodeError):
                self.reply({'Error': 'Invalid or conflicting payload'}, 400)

    host = ThreadingHTTPServer(('127.0.0.1', mailbox.config['port'] if port is None else port), Handler)
    host.daemon_threads = True
    return host
