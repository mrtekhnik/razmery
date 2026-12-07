"""Системная «Назад»: закрывает окна и панели, а не приложение. Проверка внутри имитации лаунчера (приложение во фрейме)
и при отдельном запуске."""
from common import *

LAUNCHER = 'http://localhost:8770/tools/tests/launcher_mock.html'

def back(top):
    top.evaluate("history.back()"); top.wait_for_timeout(450)

def main():
    start_servers(); t = Check('Кнопка «Назад»'); errs = []
    with sync_playwright() as pw:
        b, c = phone(pw)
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
        back(top)
        t.ok(not f.evaluate("selMode") and not tiles(), '«Назад» вышла из режима выбора')
        back(top)
        t.ok(tiles(), 'затем — к плиткам')

        # стрелка «назад» в редакторе при открытой панели стиля — сразу к списку
        fr, f = launch()
        f.locator('.proj:not(.fold)').first.tap(); f.wait_for_selector('#editor:not(.hidden)'); top.wait_for_timeout(400)
        f.evaluate("setMode('create')"); top.wait_for_timeout(200)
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
    return t.done(errs)

if __name__ == '__main__':
    sys.exit(0 if main() else 1)
