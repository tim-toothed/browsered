"""Run inside a disposable Linux systemd host with Browsered host units installed."""
import json, os, sys
from pathlib import Path
import importlib

repo = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo.parent))
plugin = importlib.import_module(repo.name)
tool = plugin.tool
port = int(sys.argv[1])
root = '/var/lib/hermes-browser/' + ('chrome-profile' if port == 9222 else 'second')
config = {'browser': {'cdp_url': f'http://127.0.0.1:{port}', 'harness': {
    'executable':'/usr/bin/google-chrome-stable', 'user_data_dir':root, 'profile_directory':'Default'}}}
home = Path('/root/.hermes') if port == 9222 else Path('/root/cold-test') / str(port)
home.mkdir(parents=True, exist_ok=True)
os.environ['HERMES_HOME'] = str(home)
tool._read_config = lambda: config
for i in range(2):
    code = ('js("document.title=\'test'+str(port)+'\'")\n' if not i else '') + 'print(js("document.title"))'
    result = json.loads(tool.handle_browser_exec({'code':code},task_id='parallel-test'))
    assert result.get('success') and result['output'].strip()=='test'+str(port),str(result)[:550]
    print(port, result['output'].strip(), 'OK')
plugin._on_session_end(task_id='parallel-test')
