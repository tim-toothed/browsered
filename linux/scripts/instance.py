"""Run as hermes-browser from a root-owned runtime directory."""
import os
import runpy
import signal
import subprocess
import sys
import time
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0, str(here))
from chrome_preferences import apply_profile_preferences

port, root, profile = sys.argv[1:]
load_args = runpy.run_path(str(here / 'browser-chrome-launch'))['load_extra_args']
extra = [arg for arg in load_args() if arg.split('=', 1)[0] != '--profile-directory']
apply_profile_preferences(Path(root), profile)
stop = False

def shutdown(*_):
    global stop
    stop = True

signal.signal(signal.SIGTERM, shutdown)
x = subprocess.Popen(['/usr/bin/Xvfb', '-displayfd', '1', '-screen', '0',
                      '1920x1080x24', '-nolisten', 'tcp'], stdout=subprocess.PIPE)
try:
    display = x.stdout.readline().decode().strip()
    if not display.isdigit():
        raise RuntimeError('Xvfb failed')
    os.environ['DISPLAY'] = ':' + display
    chrome = subprocess.Popen(['/usr/bin/google-chrome-stable',
        '--remote-debugging-address=127.0.0.1', '--remote-debugging-port='+port,
        '--user-data-dir='+root, '--profile-directory='+profile,
        '--no-first-run', '--no-default-browser-check', '--window-size=1920,1080', *extra, 'about:blank'])
    while not stop and chrome.poll() is None and x.poll() is None:
        time.sleep(.5)
    if chrome.poll() is None:
        chrome.terminate()
        chrome.wait(timeout=12)
    sys.exit(chrome.poll() or 0)
finally:
    if x.poll() is None:
        x.terminate()
