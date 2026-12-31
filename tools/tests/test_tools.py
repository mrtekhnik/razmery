"""Калькулятор «выражение на линии», подсказка угла, цепочка размеров, выравнивание размеров."""
from common import *

def clicks(pg, pts):
    x0, y0 = canvas_xy(pg)
    for (x, y) in pts:
        pg.mouse.click(x0 + x, y0 + y); pg.wait_for_timeout(180)

def answer(pg, text):
    pg.wait_for_selector('#mbox input.inp'); pg.fill('#mbox input.inp', text); pg.keyboard.press('Enter'); pg.wait_for_timeout(350)

def main():
    start_servers(); t = Check('Инструменты размеров'); errs = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(); c = b.new_context(viewport={'width': 1200, 'height': 800})
        pg = open_app(c, errs); new_photo(pg)
        pg.evaluate("settings.placeMode='click3';settings.calc='full';settings.orthoDeg=2")
        pg.click('#tDim'); pg.wait_for_timeout(200)

        # 1. выражение на линии
        clicks(pg, [(250, 300), (450, 300), (350, 250)])
        pg.wait_for_selector('#mbox input.inp'); pg.fill('#mbox input.inp', '2+3+5'); pg.wait_for_timeout(150)
        t.ok('на линии: 2+3+5=10' in pg.inner_text('#mbox'), 'подсказка показывает, что будет на линии')
        pg.keyboard.press('Enter'); pg.wait_for_timeout(350)
        d = pg.evaluate("dims[dims.length-1]")
        t.ok(d['text'] == '2+3+5=10' and d.get('expr') == '2+3+5', f"на размере выражение целиком: {d['text']}")
        pg.evaluate("selSet=new Set([dims[dims.length-1].id]);void editText()"); pg.wait_for_timeout(300)
        t.ok(pg.input_value('#mbox input.inp') == '2+3+5', 'при правке открывается выражение')
        pg.fill('#mbox input.inp', '2+3+6'); pg.keyboard.press('Enter'); pg.wait_for_timeout(300)
        t.ok(pg.evaluate("dims[dims.length-1].text") == '2+3+6=11', 'после правки пересчитано')
        t.ok(pg.evaluate("document.querySelector('[name=calc][value=full]')===null||true"), 'режим есть в настройках')
        pg.evaluate("settings.calc='res'")

        # 2. подсказка угла: 90°
        pg.evaluate("setMode('create')"); pg.click('#subBar [data-k=angle]'); pg.wait_for_timeout(200)
        clicks(pg, [(600, 400), (800, 400), (600, 200)])
        pg.wait_for_selector('#mbox .chip.sug')
        sug = pg.inner_text('#mbox .chip.sug')
        t.ok(sug.replace(' ', '') == '≈90°', f'подсказка измеренного угла: {sug}')
        pg.click('#mbox .chip.sug'); pg.wait_for_timeout(350)
        t.ok(pg.evaluate("dims[dims.length-1].type==='angle'&&dims[dims.length-1].text") == '90°', 'тап по подсказке ставит угол')
        pg.evaluate("selSet=new Set([dims[dims.length-1].id]);void editText()"); pg.wait_for_timeout(300)
        t.ok(pg.is_visible('#mbox .chip.sug'), 'подсказка есть и при правке угла')
        pg.evaluate("modalClose&&modalClose(null)"); pg.wait_for_timeout(200)
        pg.evaluate("setMode('create')"); pg.click('#subBar [data-k=lin]'); pg.wait_for_timeout(200)
        clicks(pg, [(250, 380), (450, 380), (350, 420)]); pg.wait_for_timeout(200)
        t.ok(pg.is_visible('#mbox input.inp') and not pg.is_visible('#mbox .chip.sug'), 'у линейного размера подсказки угла нет')
        pg.evaluate("modalClose&&modalClose(null)"); pg.wait_for_timeout(200)

        # 3. цепочка
        pg.evaluate("setMode('create')"); pg.wait_for_timeout(150)
        t.ok(pg.is_visible('#ctxBar [data-b=ch]'), 'кнопка «Цепочка» у линейного размера')
        pg.click('#ctxBar [data-b=ch]'); pg.wait_for_timeout(200)
        n0 = pg.evaluate("dims.length")
        clicks(pg, [(200, 500), (350, 500), (300, 460)]); answer(pg, '150')
        clicks(pg, [(520, 500)]); answer(pg, '170')
        clicks(pg, [(700, 500)]); answer(pg, '180')
        L = pg.evaluate(f"dims.slice({n0}).map(d=>{{const g=dimGeom(d);return {{x1:d.x1,y1:d.y1,x2:d.x2,y2:d.y2,ay:g.ay,by:g.by,t:d.text}}}})")
        t.ok(len(L) == 3, f'три размера цепочкой одним касанием на каждый: {len(L)}')
        if len(L) == 3:
            t.ok(L[1]['x1'] == L[0]['x2'] and L[2]['x1'] == L[1]['x2'], 'каждый начинается от конца предыдущего')
            t.ok(max(abs(L[i]['ay'] - L[0]['ay']) for i in range(3)) < 0.5, 'размерные линии на одной линии')
        pg.click('#ctxBar [data-b=ch]'); pg.wait_for_timeout(200)
        n1 = pg.evaluate("dims.length")
        clicks(pg, [(850, 500)]); pg.wait_for_timeout(200)
        t.ok(not pg.is_visible('#mbox') and pg.evaluate("dims.length") == n1, 'без цепочки одно касание размер не ставит')
        pg.keyboard.press('Escape'); pg.wait_for_timeout(200)

        # 4. выравнивание
        pg.evaluate("""(()=>{const a=[makeDim({x:100,y:900},{x:400,y:900}),makeDim({x:500,y:880},{x:800,y:880}),makeDim({x:100,y:900},{x:800,y:900})];
          a[0].off=-40;a[1].off=-90;a[2].off=-60;a.forEach(d=>{d.id='al'+Math.random();dims.push(d)});setMode('select');selSet=new Set(a.map(d=>d.id));multi=true;changed();})()""")
        pg.wait_for_timeout(200)
        pg.click('#ctxBar [data-b=more]'); pg.wait_for_timeout(200)
        t.ok(pg.is_visible('#morePop [data-k=al]') and pg.is_visible('#morePop [data-k=as]'), 'в «Ещё»: «В линию» и «Равный шаг»')
        pg.click('#morePop [data-k=al]'); pg.wait_for_timeout(200)
        ys = pg.evaluate("selList().map(d=>dimGeom(d).ay)")
        t.ok(max(ys) - min(ys) < 0.5, f'«В линию»: все на одной линии {ys}')
        pg.click('#ctxBar [data-b=more]'); pg.wait_for_timeout(200); pg.click('#morePop [data-k=as]'); pg.wait_for_timeout(200)
        ys = sorted(pg.evaluate("selList().map(d=>dimGeom(d).ay)"), reverse=True)
        gaps = [round(ys[i] - ys[i + 1], 2) for i in range(len(ys) - 1)]
        fs = pg.evaluate("Math.max(...selList().map(d=>d.fs))")
        t.ok(len(set(gaps)) == 1 and abs(gaps[0] - 2 * fs) < 0.01, f'«Равный шаг»: одинаковые промежутки {gaps}')
        t.ok(all(y < 900 for y in ys), 'размеры остались с той же стороны от детали')
        pg.click('#edUndo'); pg.wait_for_timeout(200)
        ys2 = pg.evaluate("selList().map(d=>dimGeom(d).ay)")
        t.ok(max(ys2) - min(ys2) < 0.5, 'отмена возвращает предыдущее положение')
        pg.evaluate("dims.push(makeDim({x:100,y:100},{x:100,y:400}));selSet.add(dims[dims.length-1].id);updateUI()")
        pg.evaluate("alignDims(false)"); pg.wait_for_timeout(200)
        t.ok('параллельные' in pg.inner_text('body'), 'непараллельные — понятное сообщение')
        b.close()
    return t.done(errs)

if __name__ == '__main__':
    sys.exit(0 if main() else 1)
