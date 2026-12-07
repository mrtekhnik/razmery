"""Основные функции: проект из фото, размер касаниями, отмена/повтор, стиль файла, калькулятор, сохранение,
PDF (импорт листов, экспорт), несколько фото в проекте, защита паролем, полный экран, офлайн-запуск."""
from common import *

def tap3(pg, a, b, c):
    x0, y0 = canvas_xy(pg)
    for (x, y) in (a, b, c):
        pg.mouse.click(x0 + x, y0 + y); pg.wait_for_timeout(150)

def main():
    start_servers(); t = Check('Основные функции'); errs = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        c = b.new_context(viewport={'width': 1200, 'height': 800}, accept_downloads=True)
        pg = open_app(c, errs)
        t.ok('Размеры на фото' in pg.inner_text('body'), 'название приложения в шапке')

        # проект из фото, размер тремя щелчками
        new_photo(pg)
        t.ok(pg.evaluate("!!proj&&!!img"), 'проект из фото открыт')
        pg.evaluate("settings.placeMode='click3';settings.calc='res'")
        pg.click('#tDim'); pg.wait_for_timeout(200)
        n0 = pg.evaluate("dims.length")
        tap3(pg, (300, 300), (700, 300), (500, 250)); pg.wait_for_timeout(500)
        if pg.is_visible('#mbox'):
            pg.fill('#mbox input', '2+3+5'); pg.keyboard.press('Enter'); pg.wait_for_timeout(400)
        t.ok(pg.evaluate("dims.length") == n0 + 1, 'размер поставлен тремя щелчками')
        txt = pg.evaluate("dims[dims.length-1].text")
        t.ok(txt == '10', f'калькулятор в строке размера: 2+3+5 → {txt}')
        t.ok(pg.evaluate("calcParse('2×3')") in (None, False) or pg.evaluate("String(calcParse('2×3'))") != '6', '«×» не считается умножением')

        pg.click('#edUndo'); pg.wait_for_timeout(200)
        t.ok(pg.evaluate("dims.length") == n0, 'отмена')
        pg.click('#edRedo'); pg.wait_for_timeout(200)
        t.ok(pg.evaluate("dims.length") == n0 + 1, 'повтор')

        # стиль файла не трогает глобальные настройки
        g0 = pg.evaluate("JSON.stringify(settings.style||settings.dimStyle||null)")
        pg.evaluate("proj.style=proj.style||{};proj.style.dim={...(proj.style.dim||{}),color:'#00aa00'};changed()")
        t.ok(pg.evaluate("JSON.stringify(settings.style||settings.dimStyle||null)") == g0, 'стиль файла не меняет стиль по умолчанию')

        # копирование и вставка разметки
        pg.evaluate("selSet.clear();selSet.add(dims[dims.length-1].id);copySel()")
        pg.evaluate("pasteClip()"); pg.wait_for_timeout(300)
        t.ok(pg.evaluate("dims.length") == n0 + 2, 'копирование и вставка разметки')

        # сохранение и повторное открытие
        pg.click('#edBack'); pg.wait_for_timeout(700)
        t.ok(pg.evaluate("dbAll('projects').then(a=>a.length)") == 1, 'проект сохранён в списке')
        pg.reload(); pg.wait_for_timeout(600)
        pg.locator('.proj:not(.fold)').first.click(); pg.wait_for_timeout(700)
        t.ok(pg.evaluate("proj&&dims.length") == n0 + 2, 'после перезапуска разметка на месте')

        # экспорт картинки
        pg.click('#edExport'); pg.wait_for_selector('#mbox')
        btns = pg.locator('#mbox button').all_inner_texts()
        t.ok(any('JPG' in x or 'PNG' in x or 'Сохран' in x or 'Скач' in x for x in btns), f'окно экспорта: {btns[:6]}')
        pg.evaluate("modalClose&&modalClose(null)"); pg.wait_for_timeout(300)
        pg.click('#edBack'); pg.wait_for_timeout(500)

        # PDF: два листа в один проект
        pg.set_input_files('#fPdf', F('drawing.pdf')); pg.wait_for_selector('#mbox .go', timeout=15000)
        pg.wait_for_timeout(800); pg.click('#mbox .ra'); pg.click('#mbox .go')
        pg.wait_for_selector('#editor:not(.hidden)', timeout=20000); pg.wait_for_timeout(800)
        t.ok(pg.evaluate("dbAll('projects').then(a=>a.length)") >= 2, 'PDF открыт')
        t.ok(pg.evaluate("dbAll('photos').then(a=>a.length)") >= 3, 'оба листа PDF загружены')
        pg.click('#edBack'); pg.wait_for_timeout(500)
        t.ok('Сохранить PDF' in pg.inner_text('#mbox'), 'неизменённый PDF: спрашивает, сохранять ли')
        pg.click('#mbox .btn.pri'); pg.wait_for_timeout(600)

        # большое фото
        new_photo(pg, F('big.jpg'))
        t.ok(pg.evaluate("img.naturalWidth||img.width") >= 1500, 'большое фото открыто')
        pg.click('#edBack'); pg.wait_for_timeout(500)

        # несколько фото: листами и склейкой
        pg.set_input_files('#fGallery', [F('photo.jpg'), F('big.jpg')]); pg.wait_for_selector('#mbox')
        pg.click('#mbox button:text-is("Одним проектом — листами")'); pg.wait_for_selector('#editor:not(.hidden)'); pg.wait_for_timeout(600)
        t.ok(pg.is_visible('#sheetNav'), 'два фото — один проект листами')
        pg.click('#edBack'); pg.wait_for_timeout(500)
        np = pg.evaluate("dbAll('projects').then(a=>a.length)")
        pg.set_input_files('#fGallery', [F('photo.jpg'), F('big.jpg')]); pg.wait_for_selector('#mbox')
        pg.click('#mbox button:text-is("Склеить в одно фото")'); pg.wait_for_timeout(500)
        pg.locator('#mbox .mkp:visible').first.click()
        pg.wait_for_selector('#editor:not(.hidden)', timeout=15000); pg.wait_for_timeout(600)
        t.ok(pg.evaluate("dbAll('projects').then(a=>a.length)") == np + 1 and pg.evaluate("img.width") > 1600, 'склейка двух фото в одно')
        pg.click('#edBack'); pg.wait_for_timeout(500)

        # защита паролем
        pg.evaluate("setPassword('1234')"); pg.wait_for_timeout(1500)
        pg.reload(); pg.wait_for_timeout(800)
        t.ok(pg.is_visible('#lockScr .lkp'), 'при запуске просит PIN')
        t.ok(pg.get_attribute('#lockScr .lkp', 'type') == 'text' and pg.get_attribute('#lockScr .lkp', 'inputmode') == 'numeric', 'поле PIN — цифры, не пароль для менеджера паролей')
        pg.fill('#lockScr .lkp', '0000'); pg.click('#lockScr .lkg'); pg.wait_for_timeout(1500)
        t.ok(pg.is_visible('#lockScr .lkp') and 'Неверно' in pg.inner_text('#lockScr'), 'неверный PIN не пускает')
        pg.fill('#lockScr .lkp', '1234'); pg.click('#lockScr .lkg'); pg.wait_for_timeout(1500)
        t.ok(not pg.is_visible('#lockScr'), 'верный PIN открывает')
        pg.evaluate("saveLock(null)")

        # полный экран (кнопка в меню)
        pg.click('#lsMenu'); pg.wait_for_selector('#mbox')
        t.ok('На весь экран' in pg.inner_text('#mbox'), 'в меню есть «На весь экран»')
        pg.locator('#mbox button:text-is("Отмена")').click(); pg.wait_for_timeout(300)
        b.close()

    # офлайн-запуск через service worker
    with sync_playwright() as pw:
        b = pw.chromium.launch(); c = b.new_context()
        pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(APP); pg.wait_for_function("navigator.serviceWorker.controller!==null||navigator.serviceWorker.ready", timeout=10000)
        pg.wait_for_timeout(2500); pg.reload(); pg.wait_for_timeout(1000)
        c.set_offline(True)
        pg2 = c.new_page(); pg2.goto(APP); pg2.wait_for_timeout(800)
        t.ok('Размеры на фото' in pg2.inner_text('body') and pg2.is_visible('#fGallery') is not None, 'запуск без сети (из кэша)')
        pg3 = c.new_page(); pg3.goto('http://localhost:8770/'); pg3.wait_for_timeout(800)
        t.ok('Размеры на фото' in pg3.inner_text('body'), 'запуск без сети по корневому адресу')
        ver = pg2.evaluate("APP_VERSION"); sw = open(os.path.join(ROOT, 'sw.js')).read()
        t.ok(f"'{ver}'" in sw, f'версия приложения и sw.js совпадают ({ver})')
        b.close()
    return t.done(errs)

if __name__ == '__main__':
    sys.exit(0 if main() else 1)
