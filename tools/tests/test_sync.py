"""Синхронизация через имитацию GitHub (tools/ghmock.py): два устройства, перенос проекта, правки в обе стороны, удаление."""
from common import *

SETUP = """()=>{localStorage.setItem('mrtekhnik.sync.api','%s');localStorage.setItem('mrtekhnik.sync',JSON.stringify({repo:'u/sync',token:'test-token'}));}""" % MOCK

def stats():
    r = urllib.request.Request(MOCK + '/repos/u/sync/_stats', headers={'Authorization': 'Bearer test-token'})
    return json.loads(urllib.request.urlopen(r).read())

def device(b, errs):
    c = b.new_context(viewport={'width': 1200, 'height': 800})
    pg = open_app(c, errs); pg.evaluate(SETUP); return pg

def sync(pg):
    pg.evaluate("syncNow()"); pg.wait_for_function("!syncing", timeout=30000); pg.wait_for_timeout(300)

def count(pg, store='projects'):
    return pg.evaluate(f"dbAll('{store}').then(a=>a.filter(x=>!x.deleted&&!x.trashed).length)")

def main():
    start_servers(mock=True); t = Check('Синхронизация'); errs = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        A = device(b, errs); B = device(b, errs)
        new_photo(A)
        A.evaluate("dims.push({...makeDim({x:200,y:300},{x:900,y:300}),text:'700'});changed()")
        A.click('#edBack'); A.wait_for_timeout(600)
        sync(A)
        st = stats()
        t.ok(st.get('blobs', 0) >= 1, f'данные ушли в репозиторий ({st})')

        sync(B)
        t.ok(count(B) == 1, 'проект пришёл на второе устройство')
        t.ok(B.evaluate("dbAll('projects').then(a=>a[0].dims[0].text)") == '700', 'с разметкой')
        t.ok(count(B, 'photos') >= 1, 'и с фото')

        # правка на B → A
        B.locator('.proj:not(.fold)').first.click(); B.wait_for_timeout(700)
        B.evaluate("dims[0].text='750';changed()"); B.click('#edBack'); B.wait_for_timeout(600)
        sync(B); sync(A)
        t.ok(A.evaluate("dbAll('projects').then(a=>a[0].dims[0].text)") == '750', 'правка со второго устройства пришла на первое')

        # одновременные правки разных проектов
        new_photo(A, F('big.jpg')); A.click('#edBack'); A.wait_for_timeout(600)
        new_photo(B); B.click('#edBack'); B.wait_for_timeout(600)
        sync(A); sync(B); sync(A)
        t.ok(count(A) == 3 and count(B) == 3, f'новые проекты с обоих устройств сошлись: {count(A)}/{count(B)}')

        # повторная синхронизация без изменений ничего не грузит
        s0 = stats().get('blobs', 0)
        sync(A)
        s1 = stats().get('blobs', 0)
        t.ok(s1 == s0, 'без изменений фото повторно не отправляются')

        # ошибка токена — понятное сообщение, данные целы
        A.evaluate("localStorage.setItem('mrtekhnik.sync',JSON.stringify({repo:'u/sync',token:'bad'}))")
        A.evaluate("syncNow()"); A.wait_for_function("!syncing", timeout=20000); A.wait_for_timeout(300)
        body = A.inner_text('body')
        t.ok(('токен' in body.lower() or '401' in body) and count(A) == 3, 'неверный токен: сообщение, проекты на месте')
        b.close()
    stop_mock()
    return t.done(errs)

if __name__ == '__main__':
    sys.exit(0 if main() else 1)
