"""Общие помощники для автотестов «Размеры на фото».

Запуск всех тестов:  python3 tools/tests/run_all.py
Нужны: Python 3, playwright (Chromium), Pillow, pypdf, reportlab.
Поднимают локальный сервер приложения (порт 8770) и имитацию GitHub API (tools/ghmock.py, порт 8771).
"""
import os, sys, subprocess, time, socket, json, urllib.request
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
APP = 'http://localhost:8770/index.html'
MOCK = 'http://127.0.0.1:8771'
F = lambda name: os.path.join(HERE, name)   # тестовые файлы рядом с тестами

def _port_open(p):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(('127.0.0.1', p)) == 0

_procs = []
def start_servers(mock=False):
    if not _port_open(8770):
        _procs.append(subprocess.Popen([sys.executable, '-m', 'http.server', '8770'], cwd=ROOT,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    if mock:
        if _port_open(8771):   # каждый прогон синхронизации — с чистой имитацией
            stop_mock()
        _procs.append(subprocess.Popen([sys.executable, os.path.join(ROOT, 'tools', 'ghmock.py'), '8771'],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    for _ in range(50):
        if _port_open(8770) and (not mock or _port_open(8771)): break
        time.sleep(0.1)

def stop_mock():
    subprocess.run(['pkill', '-f', 'ghmock.py 8771'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.3)

def stop_servers():
    for p in _procs:
        p.terminate()

class Check:
    """Собирает проверки: ok(условие, что проверяли)."""
    def __init__(self, name):
        self.name, self.fails, self.n = name, [], 0
    def ok(self, cond, what):
        self.n += 1
        print(('  ✓ ' if cond else '  ✗ ') + what)
        if not cond: self.fails.append(what)
    def done(self, errs=()):
        for e in errs: self.ok(False, 'ошибка JS: ' + str(e)[:200])
        print(f'{self.name}: {self.n - len(self.fails)}/{self.n}')
        return not self.fails

def phone(pw, **kw):
    """Контекст «телефон»: 390×800, касания."""
    b = pw.chromium.launch()
    c = b.new_context(viewport={'width': 390, 'height': 800}, has_touch=True, is_mobile=True,
                      device_scale_factor=2, accept_downloads=True, **kw)
    return b, c

def open_app(c, errs, quiet=True):
    pg = c.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(APP)
    pg.wait_for_timeout(400)
    if quiet:
        pg.evaluate("settings.adjustOnLoad=false;settings.askName=false;settings.hintOff=true")
    return pg

def new_photo(pg, path=None):
    pg.set_input_files('#fGallery', path or F('photo.jpg'))
    pg.wait_for_selector('#editor:not(.hidden)')
    pg.wait_for_timeout(400)

def canvas_xy(pg):
    bb = pg.locator('#cv').bounding_box()
    return bb['x'], bb['y']
