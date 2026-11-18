"""Воспроизводимая проверка с сохранением фактического вывода команд."""
import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
output = root / 'docs' / 'evidence'
output.mkdir(parents=True, exist_ok=True)
env = {**os.environ, 'PYTHONIOENCODING': 'utf-8'}
env.pop('ROOMLY_DB_PATH', None)
env.pop('ENABLE_DEBUG_TOOLBAR', None)
commands = [
    ['manage.py', 'check'],
    ['manage.py', 'makemigrations', '--check', '--dry-run'],
    ['manage.py', 'showmigrations'],
    ['manage.py', 'test', 'rooms', 'bookings', '-v', '2'],
    ['-m', 'ruff', 'check', 'rooms', 'bookings', 'roomly'],
    ['-m', 'ruff', 'format', '--check', 'rooms', 'bookings', 'roomly'],
]
with (output / 'verification.txt').open('w', encoding='utf-8') as log:
    for args in commands:
        result = subprocess.run([sys.executable, *args], cwd=root, env=env, capture_output=True, text=True, encoding='utf-8')
        log.write('$ python ' + ' '.join(args) + '\n' + result.stdout + result.stderr + f'\nExit code: {result.returncode}\n\n')
        print(' '.join(args), 'PASS' if result.returncode == 0 else 'FAIL')
        if result.returncode:
            raise SystemExit(result.returncode)
result = subprocess.run([sys.executable, 'manage.py', 'audit_orm'], cwd=root, env=env, capture_output=True, text=True, encoding='utf-8', check=True)
(output / 'orm_queries.json').write_text(result.stdout, encoding='utf-8')
log_path = output / 'verification.txt'
log_path.write_text(log_path.read_text(encoding='utf-8').rstrip() + '\n', encoding='utf-8')
