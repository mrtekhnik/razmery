"""Резервная копия: одна кнопка, три способа записи (Сохранить как… / Поделиться / Загрузки), отмена и сбои, восстановление."""
import json, re
from common import *

# подмены возможностей браузера: вызываются до действий через page.evaluate
MOCK_PICKER = """(mode)=>{window.__saved=null;window.__pickerCalls=0;window.__builtBeforePicker=null;
  window.showSaveFilePicker=async(o)=>{window.__pickerCalls++;window.__builtBeforePicker=!!document.querySelector('#busy:not(.hidden)');
    window.__suggested=o&&o.suggestedName;
    if(mode==='abort'){const e=new Error('cancel');e.name='AbortError';throw e;}
    if(mode==='fail'){const e=new Error('boom');e.name='SecurityError';throw e;}
    return {name:o.suggestedName,createWritable:async()=>{if(mode==='wfail')throw new Error('Нет места на диске');const ch=[];
      return {write:async b=>ch.push(b),close:async()=>{window.__saved=await new Blob(ch).text();}};}};};}"""
MOCK_SHARE = """(mode)=>{delete window.showSaveFilePicker;window.__shared=null;
  navigator.canShare=()=>mode!=='none';navigator.share=async(d)=>{
    if(mode==='abort'){const e=new Error('x');e.name='AbortError';throw e;}
    if(mode==='fail'){const e=new Error('x');e.name='NotAllowedError';throw e;}
    window.__shared={name:d.files[0].name,text:await d.files[0].text()};};}"""

def last_export(pg): return pg.evaluate("bkInfo.lastExport||0")

def menu_backup(pg):
    pg.tap('#lsMenu'); pg.wait_for_selector('#mbox')
    pg.tap('#mbox button:text-is("Создать резервную копию")'); pg.wait_for_timeout(1200)

def main():
    start_servers(); t = Check('Резервная копия'); errs = []
    with sync_playwright() as pw:
        b, c = phone(pw); pg = open_app(c, errs)
        new_photo(pg)
        pg.evaluate("dims.push({...makeDim({x:200,y:300},{x:900,y:300}),text:'700'});changed()")
        pg.tap('#edBack'); pg.wait_for_timeout(500)

        # в меню одна кнопка копии
        pg.tap('#lsMenu'); pg.wait_for_selector('#mbox')
        items = pg.locator('#mbox button').all_inner_texts()
        t.ok(sum(1 for x in items if 'копи' in x.lower() and 'восстанов' not in x.lower()) == 1, f'в меню одна кнопка копии: {items}')
        pg.tap('#mbox button:text-is("Отмена")'); pg.wait_for_timeout(700)

        # 1. «Сохранить как…»
        pg.evaluate(MOCK_PICKER, 'ok'); t0 = last_export(pg); menu_backup(pg)
        saved = pg.evaluate("window.__saved"); name = pg.evaluate("window.__suggested")
        t.ok(bool(re.fullmatch(r'razmery_backup_\d{4}-\d\d-\d\d_\d\d-\d\d\.json', name or '')), f'имя с датой и временем: {name}')
        t.ok(pg.evaluate("window.__builtBeforePicker") is False, 'окно выбора открылось до сборки данных')
        try: data = json.loads(saved); good = data['app'] == 'razmery-na-foto'
        except Exception: data, good = None, False
        t.ok(good and data and len(data['projects']) == 1 and data['projects'][0]['dims'][0]['text'] == '700', 'файл — корректная копия с проектом')
        t.ok(last_export(pg) > t0, 'дата копии обновилась')

        b.close()

    # отдельные прогоны, где важна загрузка
    with sync_playwright() as pw:
        b, c = phone(pw); pg = open_app(c, errs); new_photo(pg); pg.tap('#edBack'); pg.wait_for_timeout(500)
        downloads = []; pg.on('download', lambda d: downloads.append(d.suggested_filename))

        pg.evaluate(MOCK_PICKER, 'abort'); t0 = last_export(pg); menu_backup(pg)
        t.ok(not downloads and last_export(pg) == t0 and not pg.is_visible('#mbox'), 'отмена окна: ничего не пишется, дата не меняется, без сообщений')

        pg.evaluate(MOCK_PICKER, 'fail'); menu_backup(pg)
        t.ok(len(downloads) == 1, f'сбой окна → скачивание: {downloads}')
        t.ok(pg.is_visible('#mbox') and 'Загрузки' in pg.inner_text('#mbox'), 'сбой окна → сообщение про «Загрузки»')
        pg.tap('#mbox .btn'); pg.wait_for_timeout(300)

        pg.evaluate(MOCK_PICKER, 'wfail'); downloads.clear(); menu_backup(pg)
        t.ok(pg.is_visible('#mbox') and 'Не удалось записать' in pg.inner_text('#mbox') and 'Нет места' in pg.inner_text('#mbox'), 'ошибка записи → диалог с причиной')
        pg.tap('#mbox .dl'); pg.wait_for_timeout(500)
        t.ok(len(downloads) == 1, 'из диалога можно скачать в «Загрузки»')

        # 3. только «Поделиться»
        pg.evaluate(MOCK_SHARE, 'ok'); t0 = last_export(pg); downloads.clear(); menu_backup(pg)
        sh = pg.evaluate("window.__shared")
        t.ok(sh and sh['name'].startswith('razmery_backup_') and json.loads(sh['text'])['projects'], f'«Поделиться»: передан файл копии ({sh and sh["name"]})')
        t.ok(last_export(pg) > t0 and not downloads, '«Поделиться»: дата обновилась, ничего не скачано')

        pg.evaluate(MOCK_SHARE, 'abort'); t0 = last_export(pg); menu_backup(pg)
        t.ok(last_export(pg) == t0 and not downloads, '«Поделиться» отменено: тишина')

        pg.evaluate(MOCK_SHARE, 'fail'); menu_backup(pg)
        t.ok(len(downloads) == 1, 'сбой «Поделиться» → скачивание')
        if pg.is_visible('#mbox'): pg.tap('#mbox .btn'); pg.wait_for_timeout(300)

        # 4. нет ничего — скачивание
        pg.evaluate(MOCK_SHARE, 'none'); downloads.clear(); t0 = last_export(pg)
        with pg.expect_download() as d: menu_backup(pg)
        path = F('_backup_test.json'); d.value.save_as(path)
        t.ok(re.fullmatch(r'razmery_backup_\d{4}-\d\d-\d\d_\d\d-\d\d\.json', d.value.suggested_filename) is not None and last_export(pg) > t0, 'без возможностей → скачивание, дата обновилась')

        # 5. плашка-напоминание вызывает то же
        pg.evaluate("bkInfo.lastExport=0;bkInfo.changed=Date.now();saveBk();renderList()"); pg.wait_for_timeout(400)
        if pg.is_visible('#bkNow'):
            pg.evaluate(MOCK_PICKER, 'ok'); pg.tap('#bkNow'); pg.wait_for_timeout(1200)
            t.ok(pg.evaluate("window.__pickerCalls") == 1, 'плашка-напоминание открывает «Сохранить как…»')
        else:
            t.ok(False, 'плашка-напоминание видна')

        # 6. восстановление из скачанной копии на чистом устройстве
        c2 = b.new_context(viewport={'width': 390, 'height': 800}, has_touch=True, is_mobile=True)
        p2 = open_app(c2, errs); p2.set_input_files('#fBackup', path); p2.wait_for_selector('#mbox')
        p2.tap('#mbox .btn.pri'); p2.wait_for_timeout(1500)
        t.ok(p2.evaluate("dbAll('projects').then(a=>a.length)") == 1, 'копия восстанавливается на другом устройстве')
        b.close()
    os.remove(F('_backup_test.json')) if os.path.exists(F('_backup_test.json')) else None
    return t.done(errs)

if __name__ == '__main__':
    sys.exit(0 if main() else 1)
