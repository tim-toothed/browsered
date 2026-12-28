"""Exercise the actual PM download with neither managed nor system Node available."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import viewer_runtime

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    store = root / 'tools'
    os.environ['HERMES_RUNTIME_DIR'] = str(store)
    os.environ['PATH'] = os.pathsep.join(
        item for item in os.get_exec_path() if item and not shutil.which('node', path=item))
    import pm
    from pm import paths
    assert paths.store_root() == paths.writable_store_root() == store
    assert not store.exists() and not shutil.which('node') and not pm.installed_package('node')
    print('Empty PM store; no Node on PATH', flush=True)
    node = Path(viewer_runtime.node_path()).resolve()
    assert node.is_relative_to(store) and node.is_file()
    gate = viewer_runtime.prepare(root / 'viewer', str(node))
    subprocess.run([node, '--check', gate], check=True)
    assert Path(viewer_runtime.node_path()).samefile(node)
    print('Browserface ready; reused', subprocess.check_output([node, '-v'], text=True).strip())
