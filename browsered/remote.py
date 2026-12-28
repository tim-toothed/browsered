"""On-demand Browserface session bound to the verified browser."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import time
import re
from urllib.parse import urlparse, urlsplit

from . import handoff, _ipc


def settings():
    from viewer_runtime import node_path
    cfg = {}
    remote = json.loads(os.environ.get('BH_REMOTE_ACCESS', '{}'))
    if not remote.get('public_url'):
        raise RuntimeError('Remote Access disabled; local handoff is available')
    base = remote.get('public_url', '')
    if not isinstance(base, str) or not re.fullmatch(r'https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?/?', base):
        raise ValueError('Set browser.harness.remote_access.public_url to https://host[:port]')
    url = urlsplit(base)
    if not url.hostname or url.port == 0:
        raise ValueError('Invalid remote origin')
    port = remote.get('port', 6080)
    if type(port) is not int or not 1024 <= port <= 65535 or port == urlparse(handoff.endpoint()).port:
        raise ValueError('Invalid or conflicting remote port')
    cfg['port'] = port
    cfg['base'] = 'https://' + url.hostname + (f':{url.port}' if url.port not in (443, None) else '')
    cfg['node'] = node_path()
    return cfg


def share(key):
    from viewer_runtime import prepare
    cfg = settings()
    home = Path(os.environ['BH_HOME'])
    script = prepare(home / 'viewer', cfg['node'])
    data = handoff.read(key)
    path = handoff.location(key)
    lock = path.with_suffix('.shared')
    ready = path.with_suffix('.ready')
    ws = os.environ['BH_VERIFIED_WS']
    if urlparse(ws).port != urlparse(handoff.endpoint()).port:
        raise RuntimeError('Browser endpoint changed')
    until = min(data['expires'] - 2, time.time()+600)
    if until <= time.time()+10:
        raise RuntimeError('Handoff expiring')
    route = '/access/' + secrets.token_urlsafe(32)
    otp = f'{secrets.randbelow(1000000):06d}'

    payload = dict(base=cfg['base'], port=cfg['port'], ws=ws, target=data['target'],
                   lock=str(lock), ready=str(ready), config=str(script), path=route,
                   otp=otp, until=int(until*1000))
    path.rename(lock)
    proc = None
    try:
        proc = subprocess.Popen([cfg['node'], str(script)], cwd=script.parent,
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            **_ipc.spawn_kwargs())
        with proc.stdin:
            proc.stdin.write((json.dumps(payload)+'\n').encode())
        deadline = time.monotonic()+10
        while not ready.exists():
            if proc.poll() is not None or time.monotonic() >= deadline:
                raise RuntimeError('Viewer startup failed; check port and Browserface installation')
            time.sleep(.05)
        return dict(url=cfg['base']+route, otp=otp, expires_at=until)
    except Exception:
        if proc and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=3)
        ready.unlink(missing_ok=True)
        lock.rename(path)
        raise


def revoke(key):
    path = handoff.location(key)
    lock = path.with_suffix('.shared')
    ready = path.with_suffix('.ready')
    if lock.exists():
        data = json.loads(lock.read_text())
        if data['home'] != os.environ['BH_HOME'] or data['endpoint'] != handoff.endpoint():
            raise ValueError('Wrong browser or profile')
        stop = path.with_suffix('.stop')
        stop.touch()
        deadline = time.monotonic()+4
        while ready.exists():
            if time.monotonic() >= deadline:
                raise RuntimeError('Viewer shutdown not confirmed')
            time.sleep(.05)
        lock.rename(path)
        stop.unlink(missing_ok=True)
    handoff.read(key)
    return 'revoked'
