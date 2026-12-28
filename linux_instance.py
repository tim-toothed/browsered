"""On-demand headed Chrome services for non-primary CDP ports."""
import fcntl
import os
from pathlib import Path
import pwd
import socket
import subprocess
import time


def start(port, launch, ready, timeout):
    root = Path(launch['user_data_dir'])
    managed = Path('/var/lib/hermes-browser')
    if (root.parent != managed or root.resolve() != root or root.name == 'chrome-profile'
            or not root.name.replace('-', '').replace('_', '').isalnum()):
        return 'Additional Chrome requires a dedicated /var/lib/hermes-browser/<name> directory'
    if not Path(launch['executable']).samefile('/usr/bin/google-chrome-stable'):
        return 'Additional Chrome requires managed Google Chrome'
    if not launch['profile_directory'] or any(c in launch['profile_directory'] for c in '/%$'):
        return 'Invalid Chrome profile directory'
    account = pwd.getpwnam('hermes-browser')
    runtime = Path('/run/hermes-browser') / str(port)
    with (runtime / 'start.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if ready():
            return None
        if not root.exists():
            root.mkdir(mode=0o700)
            os.chown(root, account.pw_uid, account.pw_gid)
        if root.stat().st_uid != account.pw_uid or not root.is_dir():
            return 'Unexpected Chrome profile owner'
        # Chrome handles stale SingletonLock symlinks after crashes itself.
        for proc in Path('/proc').glob('[0-9]*/cmdline'):
            try:
                args = proc.read_bytes().split(b'\0')
            except OSError:
                continue
            if os.fsencode('--user-data-dir=' + str(root)) in args:
                return 'Chrome profile in use; check the configured port'
        with socket.socket() as sock:
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind(('127.0.0.1', port))
            except OSError:
                return 'Additional Chrome port is occupied'
        # Stage a root-owned script: the service account cannot traverse /root/.hermes.
        source = Path(__file__).resolve().parent
        for asset in ('chrome_preferences.py', 'linux/scripts/browser-chrome-launch',
                      'linux/scripts/instance.py'):
            dest = runtime / Path(asset).name
            temp = dest.with_suffix('.tmp')
            temp.write_bytes((source / asset).read_bytes())
            temp.chmod(0o644)
            temp.replace(dest)
        script = runtime / 'instance.py'
        unit = f'hermes-chrome-{port}.service'
        command = ['systemd-run', '--collect', '--unit='+unit, '--uid=hermes-browser',
                   '--gid=hermes-browser', '--property=PrivateTmp=yes', '--property=Type=exec',
                   '--property=KillMode=mixed', '--property=TimeoutStopSec=16',
                   '--setenv=HOME='+str(root), '/usr/bin/python3', '-I', str(script),
                   str(port), str(root), launch['profile_directory']]
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
        if result.returncode:
            return f'{unit}: {result.stderr[:300]}'
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if ready():
                return None
            time.sleep(.15)
        return f'Chrome did not start; inspect journalctl -u {unit}'
