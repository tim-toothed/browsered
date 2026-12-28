"""Prepare Browserface from the current plugin, without a separate install."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
from viewer_bundle import DIGEST, unpack

ROOT = Path(__file__).resolve().parent


def _compatible(node):
    if not node:
        return False
    try:
        version = subprocess.check_output([node, '--version'], timeout=5)
        return int(version.strip().lstrip(b'v').split(b'.')[0]) >= 20
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def _managed_node(install=False):
    try:
        from pm import installed_package
        from pm.install import ensure
    except ImportError:
        import json
        hermes = shutil.which('hermes')
        if not hermes:
            return None
        if install:
            subprocess.run([hermes, 'pm', 'install', 'node'], check=True, stdout=subprocess.DEVNULL)
        env = json.loads(subprocess.check_output([hermes, 'pm', 'env', 'node'], timeout=20))
        return shutil.which('node', path=env['PATH']) if env.get('PATH') else None
    if install:
        ensure('node', explicit=True)
    package = installed_package('node', allow_outdated=not install)
    return str(package.binary) if package and package.binary else None


def node_path():
    try:
        node = _managed_node()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        node = None
    if _compatible(node):
        return node
    node = shutil.which('node')
    if _compatible(node):
        return node
    node = _managed_node(install=True)
    if _compatible(node):
        return node
    raise RuntimeError('Remote Access requires Node.js 20+ or Hermes PM')


def configure(home, args):
    node_path()


def prepare(root, node):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    digest = hashlib.sha256(DIGEST.encode())
    for src in (Path(__file__), ROOT/'remote-access/gate.mjs', ROOT/'remote-access/router.mjs', ROOT/'remote-access/payload/otp.html'):
        digest.update(src.read_bytes())
    viewer = root / digest.hexdigest()[:24]
    if not viewer.is_dir():
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            src = Path(tmp) / 'viewer'
            unpack(src)
            protect(src, node)
            try:
                src.rename(viewer)
            except OSError:
                if not viewer.is_dir():
                    raise
    return viewer / 'dist/server/gate.mjs'


def protect(viewer, node):
    client = viewer / 'dist/client/main.js'
    js = client.read_text(encoding='utf8')
    if js.count('${location.host}/ws') != 1:
        raise RuntimeError('Unexpected Browserface client')
    client.write_text(js.replace('${location.host}/ws', '${location.host}${location.pathname}ws')
                      .replace('"/api/extensions', '"./api/extensions'), encoding='utf8')
    # Gate the pinned bridge itself: no second, unauthenticated upstream port.
    server = viewer / 'dist/server'
    bridge = (server / 'bridge.js').read_text(encoding='utf8')
    for anchor, replacement in [
        # Multiple Chrome windows can all report visible. Keep the parked target.
        ('await session.syncToActiveTab();', 'if (!opts.targetId) await session.syncToActiveTab();'),
        ('createServer((req, res) => {','createServer((req, res) => {\n        if (!gate.http(req,res)) return;'),
        ('server: httpServer, path: "/ws"','server: httpServer, path: gate.wsPath(), verifyClient: gate.socket'),
    ]:
        if bridge.count(anchor) != 1:
            raise RuntimeError('Unexpected Browserface build; refusing unprotected viewer')
        bridge = bridge.replace(anchor, replacement)
    (server / 'protected.js').write_text('import { gate } from "./gate.mjs";\n'+bridge, encoding='utf8')
    shutil.copyfile(ROOT/'remote-access/router.mjs',server/'router.mjs')
    shutil.copyfile(ROOT/'remote-access/gate.mjs',server/'gate.mjs')
    shutil.copyfile(ROOT/'remote-access/payload/otp.html',server/'otp.html')
    subprocess.run([node,'--check',str(server/'gate.mjs')],check=True)
