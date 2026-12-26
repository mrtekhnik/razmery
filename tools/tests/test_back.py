"""Системная «Назад»: закрывает окна и панели, а не приложение. Проверка внутри имитации лаунчера (приложение во фрейме)
и при отдельном запуске."""
from common import *

LAUNCHER = 'http://localhost:8770/tools/tests/launcher_mock.html'

# счётчик pushState и popstate во фрейме приложения
SPY = """(()=>{if(window.top===window||window.__spy)return;window.__spy=1;window.__pushes=0;window.__pops=0;
  const o=history.pushState.bind(history);history.pushState=function(...a){window.__pushes++;return o(...a);};
  addEventListener('popstate',()=>window.__pops++,true);})()"""
PUSH_IN_POP = []   # шаги, где при «Назад» был pushState

def back(top, what=''):
    f = top.frame(url=lambda u: 'index.html' in u)
    n0 = f.evaluate("window.__pushes") if f else 0
    top.evaluate("history.back()"); top.wait_for_timeout(1200)   # popstate и «сразу после» — без касаний
    f = top.frame(url=lambda u: 'index.html' in u)
    if f and f.evaluate("window.__pushes") != n0: PUSH_IN_POP.append(what or '?')

def main():
    start_servers(); t = Check('Кнопка «Назад»'); errs = []
    with sync_playwright() as pw:
        b, c = phone(pw); c.add_init_script(SPY)
        top = c.new_page(); top.on('pageerror', lambda e: errs.append(str(e)))
        top.goto(LAUNCHER)
        tiles = lambda: top.is_visible('#tile')
        def launch():
            top.tap('#tile'); top.wait_for_selector('#fr'); fr = top.frame_locator('#fr')
            fr.locator('#lsMenu').wait_for(); top.wait_for_timeout(500)
            f = top.frame(url=lambda u: 'index.html' in u)
            f.evaluate("settings.adjustOnLoad=false;settings.askName=false;settings.hintOff=true")
            pass
            return fr, f
        fr, f = launch()
        f.page.on('pageerror', lambda e: errs.append(str(e))) if False else None

        # главный экран: с первого нажатия — к плиткам
        back(top)
        t.ok(tiles(), 'с главного экрана «Назад» с первого нажатия ведёт к плиткам')

        # меню открыто → «Назад» закрывает меню, приложение остаётся
        fr, f = launch()
        fr.locator('#lsMenu').tap(); top.wait_for_timeout(300)
        t.ok(f.is_visible('#mbox'), 'меню открыто')
        back(top)
        t.ok(not f.is_visible('#mbox') and not tiles(), '«Назад» закрыла меню, приложение на месте')
        back(top)
        t.ok(tiles(), 'следующее «Назад» — к плиткам')

        # «Отмена» убирает запись: потом одно «Назад» — к плиткам
        fr, f = launch()
        fr.locator('#lsMenu').tap(); top.wait_for_timeout(300)
        fr.locator('#mbox button:text-is("Отмена")').tap(); top.wait_for_timeout(500)
        t.ok(not f.is_visible('#mbox'), '«Отмена» закрыла меню')
        back(top)
        t.ok(tiles(), 'после «Отмены» лишних записей нет — «Назад» ведёт к плиткам')

        # окно сменяется окном: меню → Настройки
        fr, f = launch()
        fr.locator('#lsMenu').tap(); top.wait_for_timeout(300)
        fr.locator('#mbox button:text-is("Настройки")').tap(); top.wait_for_timeout(600)
        t.ok(f.is_visible('#mbox') and 'Настройки' in f.inner_text('#mbox'), 'из меню открыты настройки')
        back(top)
        t.ok(not f.is_visible('#mbox') and not tiles(), '«Назад» закрыла настройки')
        back(top)
        t.ok(tiles(), 'и затем — к плиткам')

        # режим выбора проектов
        fr, f = launch()
        f.set_input_files('#fGallery', F('photo.jpg')); f.wait_for_selector('#editor:not(.hidden)'); top.wait_for_timeout(400)
        # редактор: окно экспорта закрывается «Назад», затем выход к списку, затем к плиткам
        fr.locator('#edExport').tap(); top.wait_for_timeout(300)
        back(top)
        t.ok(not f.is_visible('#mbox') and f.is_visible('#editor'), 'в редакторе «Назад» закрыла окно экспорта, фото открыто')
        f.evaluate("setMode('create')"); top.wait_for_timeout(200)
        fr.locator('#subBar [data-b=st]').tap(); top.wait_for_timeout(300)
        t.ok(f.is_visible('#stylePanel'), 'панель стиля открыта')
        back(top)
        t.ok(not f.is_visible('#stylePanel') and f.is_visible('#editor'), '«Назад» закрыла панель стиля')
        back(top)
        t.ok(f.is_visible('#listScreen') and not tiles(), '«Назад» из редактора — к списку проектов')
        fr.locator('#lsChips button:text-is("Выбрать")').tap(); top.wait_for_timeout(300)
        t.ok(f.evaluate("selMode"), 'режим выбора включён')
        f.locator('.proj:not(.fold)').first.tap(); top.wait_for_timeout(200)
        fr.locator('#massBar button:text-is("Переместить")').tap(); top.wait_for_timeout(400)
        t.ok(f.is_visible('#mbox') and f.evaluate("selMode"), 'в режиме выбора открыто окно «Переместить»')
        back(top, 'выбор → окно')
        t.ok(not f.is_visible('#mbox') and f.evaluate("selMode") and f.evaluate("selProj.size") == 1, '«Назад» закрыла только окно, режим выбора и отметка на месте')
        back(top, 'режим выбора')
        t.ok(not f.evaluate("selMode") and not tiles(), '«Назад» вышла из режима выбора')
        back(top)
        t.ok(tiles(), 'затем — к плиткам')

        # стрелка «назад» в редакторе при открытой панели стиля — сразу к списку
        fr, f = launch()
        f.locator('.proj:not(.fold)').first.tap(); f.wait_for_selector('#editor:not(.hidden)'); top.wait_for_timeout(400)
        f.evaluate("setMode('create')"); top.wait_for_timeout(200)
        fr.locator('#subBar [data-b=st]').tap(); top.wait_for_timeout(300)
        fr.locator('#edExport').tap(); top.wait_for_timeout(400)
        t.ok(f.is_visible('#mbox') and not f.is_visible('#stylePanel') and f.evaluate("HL.lv.join()") == 'modal', 'экспорт сменил панель стиля на той же записи')
        back(top, 'экспорт после стиля')
        t.ok(not f.is_visible('#mbox') and f.is_visible('#editor'), '«Назад» закрыла экспорт, фото открыто')
        fr.locator('#subBar [data-b=st]').tap(); top.wait_for_timeout(300)
        fr.locator('#edBack').tap(); top.wait_for_timeout(600)
        t.ok(f.is_visible('#listScreen'), 'стрелка «назад» при открытой панели — сразу к списку')
        back(top)
        t.ok(tiles(), 'и затем «Назад» — к плиткам')
        b.close()

    # отдельный запуск (не во фрейме): окно закрывается, приложение остаётся
    with sync_playwright() as pw:
        b, c = phone(pw); pg = open_app(c, errs)
        pg.evaluate("folders.push({id:'f1',name:'Папка',parent:null});saveFolders().then(renderList)"); pg.wait_for_timeout(400)
        pg.tap('.proj.fold'); pg.wait_for_timeout(400)
        t.ok(pg.evaluate("curFolder") == 'f1', 'папка открыта')
        pg.tap('#lsMenu'); pg.wait_for_timeout(300)
        pg.evaluate("history.back()"); pg.wait_for_timeout(400)
        t.ok(not pg.is_visible('#mbox') and pg.evaluate("curFolder") == 'f1', 'в папке «Назад» закрыла меню, папка открыта')
        pg.tap('#lsBack'); pg.wait_for_timeout(400)
        t.ok(pg.evaluate("curFolder") is None, 'стрелка «назад» — из папки к списку')
        h0 = pg.evaluate("history.length")
        pg.tap('#lsMenu'); pg.wait_for_timeout(300)
        t.ok(pg.evaluate("!!(history.state&&history.state.ly)"), 'окно ставит запись в истории')
        pg.evaluate("history.back()"); pg.wait_for_timeout(400)
        t.ok(not pg.is_visible('#mbox') and pg.url.endswith('index.html'), 'отдельный запуск: «Назад» закрыла окно')
        # окно, открытое без касания, записи не ставит
        pg.evaluate("setTimeout(()=>alertBox('Проверка','без касания'),6000)"); pg.wait_for_timeout(6600)  # касание «гаснет» через 5 с
        t.ok(pg.is_visible('#mbox'), 'окно без касания открылось')
        t.ok(pg.evaluate("history.state&&history.state.ly") in (None, False), 'окно без касания записи не ставит')
        b.close()
    t.ok(not PUSH_IN_POP, f'при «Назад» ни одного pushState (popstate и сразу после): {PUSH_IN_POP or "нет"}')
    return t.done(errs)

if __name__ == '__main__':
    sys.exit(0 if main() else 1)
