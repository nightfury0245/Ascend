"""Persist only the old web container's extra frontend network; do not recreate it."""
from pathlib import Path
import json
import os
import re
import subprocess

assert os.geteuid() == 0 and os.uname().nodename == 'alpha'
root = Path('/opt/ascend-public')
path = Path('/home/admim/Ascend/deploy/docker-compose.yml')
before = path.read_text()
assert 'ascend-public-edge' not in before, 'Network declaration already present; inspect rather than overwrite'
match = re.search(r'(?ms)^  web:\n.*?(?=^  backup:)', before)
assert match and match.group().count('    networks: [internal]') == 1
assert before.endswith('networks:\n  internal:\n')
web = match.group().replace('    networks: [internal]', '    networks: [internal, public_edge]', 1)
after = before[:match.start()] + web + before[match.end():]
after += '  public_edge:\n    name: ascend-public-edge\n    external: true\n'
baseline = Path((root / 'baseline-path').read_text().strip())
(baseline / 'existing-compose-original.yml').write_text(before)
try:
    path.write_text(after)
    subprocess.run(['docker', 'compose', '-f', str(path), 'config', '--quiet'], check=True)
except Exception:
    path.write_text(before)
    raise
(root / 'edge-network-persistence.json').write_text(json.dumps({'configured': True, 'old_container_recreated': False}))
print('Old web network attachment persisted in Compose; no old service restarted or recreated.')
