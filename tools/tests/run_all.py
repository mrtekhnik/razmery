"""Прогон всех автотестов перед публикацией: python3 tools/tests/run_all.py"""
import sys, os, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import stop_servers

ok = True
for name in ('test_core', 'test_tools', 'test_backup', 'test_sync', 'test_back'):
    print(f'\n=== {name} ===')
    try:
        ok = importlib.import_module(name).main() and ok
    except Exception as e:
        print('  ✗ тест упал:', e); ok = False
stop_servers()
print('\nИТОГ:', 'всё прошло' if ok else 'есть ошибки')
sys.exit(0 if ok else 1)
