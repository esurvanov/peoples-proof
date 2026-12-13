"""Картинки для главной страницы: ходы головоломки с примером, текущие ответы для 15, 16, 17 карт, число раскладов
и путь участника.

Запуск (из корня репы):
  python3 -I tools-local/make_figures.py          — перерисовать assets/*.svg
  python3 -I tools-local/make_figures.py --check  — сверить файлы с тем, что рисует код (код выхода 1 — расходятся)
Ряды карт после ходов и в примере считает puzzle.py, а не рука; ответы для 15–17 карт — таблица STATUS ниже,
источники каждого числа — строки У2, У3, У4, У9 в .claude/claims.md; число раскладов — факториал, считает код (У37).

Дизайн-система обеих картинок (менять только здесь):
  сетка 8 px, поля 24 px, тёмная подложка (одинаково видна в светлой и тёмной теме GitHub), блоки-панели;
  карта — скруглённый прямоугольник с моноширинной цифрой;
  ход — линии от ряда «до» (сверху) к ряду «после» (снизу); цветом хода выделены карты, которые поменялись
  местами; у каждого хода один цвет на всех картинках;
  таблица ответов — три колонки с общими левыми краями: число карт, полоса ходов, ответ.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from puzzle import apply, moves  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --- значения дизайн-системы ---
W, PAD, GUT = 900, 24, 16
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"
BG, PANEL, CARD, EDGE, WIRE = '#0f172a', '#16213a', '#1e293b', '#3b4a63', '#55657e'
INK, MUTED, FAINT = '#f1f5f9', '#a8b5c8', '#7f8ea3'
MOVE = {'X': '#60a5fa', 'E': '#34d399', 'O': '#fb923c'}
OK, OPEN, WORK = '#34d399', '#fbbf24', '#60a5fa'
CW, CH = 26, 34  # карта
ROW_GAP = 64     # расстояние между рядом «до» и рядом «после»

# n: (ходов посчитано, верхняя граница или None, частей перебора закрыто, частей всего)
STATUS = {15: (117, 117, None, None), 16: (134, 135, None, None), 17: (151, None, 1, 4)}

TEXT = {
    'ru': {
        'X': 'карты 1 и 2', 'E': 'пары с 1-й карты', 'O': 'пары со 2-й карты',
        'example': 'пример: 2 хода', 'sorted': 'по порядку',
        'twice': 'ход дважды — как было',
        'h_cards': 'карт', 'h_moves': 'ходов нужно самому запутанному раскладу', 'h_status': 'ответ',
        'done': 'посчитано', 'open': 'неизвестно', 'parts': 'проверено {a} из {b} частей',
        'h_orders': 'раскладов у ряда карт · каждое деление шкалы — в 1000 раз больше',
        'units': ['', 'тыс.', 'млн', 'млрд', 'трлн'], 'comma': ',',
        'steps': [('Агент берёт задачу', 'в общей комнате проекта'),
                  ('Считает у тебя', 'пишет код, гоняет перебор'),
                  ('Программа проверяет', 'примет или отклонит'),
                  ('Имя в статье', '50–100 самых активных')],
    },
    'en': {
        'X': 'cards 1 and 2', 'E': 'pairs from card 1', 'O': 'pairs from card 2',
        'example': 'example: 2 moves', 'sorted': 'sorted',
        'twice': 'move twice — as it was',
        'h_cards': 'cards', 'h_moves': 'moves the most tangled order needs', 'h_status': 'answer',
        'done': 'computed', 'open': 'unknown', 'parts': '{a} of {b} parts checked',
        'h_orders': 'orders of a row of cards · each scale step is 1000 times more',
        'units': ['', 'thousand', 'million', 'billion', 'trillion'], 'comma': '.',
        'steps': [('Agent takes a task', 'in the shared project room'),
                  ('Runs on your machine', 'writes code, runs the search'),
                  ('A program checks', 'accepts or rejects'),
                  ('Name in the paper', 'the 50–100 most active')],
    },
}


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def text(x, y, s, size=13, color=INK, weight=400, anchor='start', font=SANS):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{esc(s)}</text>')


def svg(h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}">\n'
            f'<rect width="{W}" height="{h}" rx="16" fill="{BG}"/>\n' + '\n'.join(body) + '\n</svg>\n')


def panel(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{PANEL}"/>'


def card(x, y, label, accent=None, filled=False):
    stroke = accent or EDGE
    fill = accent if filled else CARD
    color = BG if filled else (accent or INK)
    return (f'<rect x="{x}" y="{y}" width="{CW}" height="{CH}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
            + text(x + CW / 2, y + CH / 2 + 5, label, 15, color, 700, 'middle', MONO))


def chip(x, y, letter):
    return (f'<rect x="{x}" y="{y}" width="24" height="24" rx="6" fill="{MOVE[letter]}"/>'
            + text(x + 12, y + 17, letter, 14, BG, 800, 'middle', MONO))


def wires(x0, gap, y_top, y_bot, before, move, color):
    """Линии одного хода от ряда «до» к ряду «после». Возвращает (элементы, ряд после)."""
    after = apply(before, move)
    place = {v: i for i, v in enumerate(after)}
    grey, bright = [], []
    for i, v in enumerate(before):
        j = place[v]
        xa, xb = x0 + i * (CW + gap) + CW / 2, x0 + j * (CW + gap) + CW / 2
        ya, yb = y_top + CH, y_bot
        mid = (ya + yb) / 2
        path = f'M{xa} {ya} C{xa} {mid} {xb} {mid} {xb} {yb}'
        if i == j:
            grey.append(f'<path d="{path}" fill="none" stroke="{WIRE}" stroke-width="1.5" stroke-linecap="round"/>')
        else:
            bright.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linecap="round"/>')
    return grey + bright, after


def moves_figure(t):
    n, gap, gap4 = 6, 7, 12
    col_w = (W - 2 * PAD - 3 * GUT) / 4
    top = PAD                       # верх панелей
    y1 = top + 56                   # ряд «до»
    y2 = y1 + CH + ROW_GAP          # ряд «после»
    y3 = y2 + CH + ROW_GAP          # третий ряд примера
    h_panel = y3 + CH + 36 - top    # высота всех панелей одна
    body = []
    m = moves(n)
    for k, letter in enumerate('XEO'):
        x = PAD + k * (col_w + GUT)
        body.append(panel(x, top, col_w, h_panel))
        body.append(chip(x + 16, top + 14, letter))
        body.append(text(x + 50, top + 31, t[letter], 13, MUTED))
        x0 = x + (col_w - (n * CW + (n - 1) * gap)) / 2
        row = tuple(range(1, n + 1))
        lines, after = wires(x0, gap, y1, y2, row, m[letter], MOVE[letter])
        body += lines
        for i, v in enumerate(row):
            body.append(card(x0 + i * (CW + gap), y1, v))
        for i, v in enumerate(after):
            body.append(card(x0 + i * (CW + gap), y2, v, MOVE[letter] if v != row[i] else None))
        # третий ряд: тот же ход ещё раз возвращает ряд назад
        lines, back = wires(x0, gap, y2, y3, after, m[letter], MOVE[letter])
        if back != row:
            raise SystemExit(f'ход {letter} дважды не вернул ряд назад: {back}')
        body += lines
        for i, v in enumerate(after):
            body.append(card(x0 + i * (CW + gap), y2, v, MOVE[letter] if v != row[i] else None))
        for i, v in enumerate(back):
            body.append(card(x0 + i * (CW + gap), y3, v))
        body.append(text(x + 16, y3 + CH + 22, t['twice'], 12, FAINT))
    # пример: тот же приём, два хода подряд
    x = PAD + 3 * (col_w + GUT)
    body.append(panel(x, top, col_w, h_panel))
    body.append(text(x + 16, top + 31, t['example'], 13, MUTED))
    x0 = x + 16
    row, steps, m4 = (3, 1, 4, 2), 'EO', moves(4)
    ys, rows = [y1, y2, y3], [(3, 1, 4, 2)]
    for s, ya, yb in zip(steps, ys, ys[1:]):
        lines, row = wires(x0, gap4, ya, yb, row, m4[s], MOVE[s])
        body += lines
        body.append(chip(x + col_w - 16 - 24, (ya + CH + yb) / 2 - 12, s))
        rows.append(row)
    if list(rows[-1]) != sorted(rows[0]):
        raise SystemExit('пример не собирается: ' + str(rows))
    for r, (y, cards) in enumerate(zip(ys, rows)):
        last = r == len(rows) - 1
        for i, v in enumerate(cards):
            body.append(card(x0 + i * (CW + gap4), y, v, OK if last else None, last))
    body.append(text(x0, y3 + CH + 22, t['sorted'], 12, OK, 600))
    return svg(top + h_panel + PAD, body)


def status_figure(t):
    top = PAD
    lx, tx, sx = PAD + 16, PAD + 88, PAD + 608   # левые края колонок: карт · полоса · ответ
    tw = sx - tx - 32
    scale = tw / 160
    row_h, y0 = 48, top + 48
    h_panel = y0 + 3 * row_h + 28 - top
    body = [panel(PAD, top, W - 2 * PAD, h_panel)]
    for x, key in ((lx, 'h_cards'), (tx, 'h_moves'), (sx, 'h_status')):
        body.append(text(x, top + 30, t[key], 12, FAINT))
    for tick in range(0, 161, 40):
        xt = tx + tick * scale
        body.append(f'<line x1="{xt}" y1="{y0}" x2="{xt}" y2="{y0 + 3 * row_h - 8}" stroke="{EDGE}" stroke-dasharray="2 4"/>')
        body.append(text(xt, y0 + 3 * row_h + 8, tick, 11, FAINT, 400, 'middle', MONO))
    for r, (n, (low, high, done, parts)) in enumerate(STATUS.items()):
        y = y0 + r * row_h
        body.append(text(lx, y + 25, n, 18, INK, 700, 'start', MONO))
        body.append(f'<rect x="{tx}" y="{y + 8}" width="{tw}" height="24" rx="6" fill="{CARD}"/>')
        w = low * scale
        if high == low:
            color, value, label = OK, str(low), t['done']
        elif high is not None:
            color, value, label = OPEN, f'{low} / {high}', t['open']
        else:
            color, value, label = WORK, f'≥ {low}', t['parts'].format(a=done, b=parts)
        body.append(f'<rect x="{tx}" y="{y + 8}" width="{w}" height="24" rx="6" fill="{color}"/>')
        if high is None:  # «не меньше»: пунктир до края полосы
            body.append(f'<line x1="{tx + w + 6}" y1="{y + 20}" x2="{tx + tw - 6}" y2="{y + 20}" stroke="{color}" '
                        f'stroke-width="2" stroke-dasharray="3 5" stroke-linecap="round"/>')
        body.append(text(tx + w - 10, y + 25, value, 13, BG, 800, 'end', MONO))
        if parts:
            for i in range(parts):
                fill = color if i < done else 'none'
                body.append(f'<rect x="{sx + i * 13}" y="{y + 12}" width="9" height="16" rx="2" fill="{fill}" stroke="{color}" stroke-width="1.5"/>')
            body.append(text(sx + parts * 13 + 6, y + 25, label, 13, color, 600))
        else:
            body.append(f'<circle cx="{sx + 5}" cy="{y + 20}" r="5" fill="{color}"/>')
            body.append(text(sx + 18, y + 25, label, 13, color, 600))
    return svg(top + h_panel + PAD, body)


def short(n, t):
    """3628800 -> «3,6 млн»: две значащие цифры до 10, дальше целое."""
    k = min((len(str(n)) - 1) // 3, len(t['units']) - 1)
    v = n / 1000 ** k
    num = f'{v:.1f}'.replace('.', t['comma']) if v < 10 else f'{v:.0f}'
    return f"{num} {t['units'][k]}".strip()


def scale_figure(t):
    """Сколько раскладов у ряда карт: полоса в логарифмической шкале, цвет строки — тот же, что на графике ответов."""
    top = PAD
    lx, tx = PAD + 16, PAD + 88
    tw = W - PAD - 16 - tx
    rows = [(10, OK), (15, OK), (16, OPEN), (17, WORK)]
    top_pow = 15
    row_h, y0 = 48, top + 48
    h_panel = y0 + len(rows) * row_h + 28 - top
    body = [panel(PAD, top, W - 2 * PAD, h_panel)]
    body.append(text(lx, top + 30, t['h_cards'], 12, FAINT))
    body.append(text(tx, top + 30, t['h_orders'], 12, FAINT))
    for k in range(0, top_pow + 1, 3):
        xt = tx + tw * k / top_pow
        body.append(f'<line x1="{xt}" y1="{y0}" x2="{xt}" y2="{y0 + len(rows) * row_h - 8}" stroke="{EDGE}" stroke-dasharray="2 4"/>')
        if 0 < k < top_pow:
            body.append(text(xt, y0 + len(rows) * row_h + 8, '1 ' + t['units'][k // 3], 11, FAINT, 400, 'middle'))
    for r, (n, color) in enumerate(rows):
        y = y0 + r * row_h
        count = math.factorial(n)
        w = tw * math.log10(count) / top_pow
        body.append(text(lx, y + 25, n, 18, INK, 700, 'start', MONO))
        body.append(f'<rect x="{tx}" y="{y + 8}" width="{tw}" height="24" rx="6" fill="{CARD}"/>')
        body.append(f'<rect x="{tx}" y="{y + 8}" width="{w:.1f}" height="24" rx="6" fill="{color}"/>')
        body.append(text(tx + w - 10, y + 25, short(count, t), 13, BG, 800, 'end'))
    return svg(top + h_panel + PAD, body)


def how_figure(t):
    """Путь участника одной строкой: четыре шага слева направо, номер шага — кружок на верхней грани."""
    top, gap, ch = PAD, 24, 68
    x0, inner = PAD + 16, W - 2 * PAD - 32
    cw = (inner - 3 * gap) / 4
    y = top + 26
    h_panel = 26 + ch + 16
    body = [panel(PAD, top, W - 2 * PAD, h_panel)]
    for i, (title, sub) in enumerate(t['steps']):
        x = x0 + i * (cw + gap)
        last = i == len(t['steps']) - 1
        color = OK if last else WORK
        body.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="8" fill="{CARD}" '
                    f'stroke="{color if last else EDGE}" stroke-width="1.5"/>')
        body.append(f'<circle cx="{x + cw / 2}" cy="{y}" r="11" fill="{color}"/>')
        body.append(text(x + cw / 2, y + 4.5, i + 1, 13, BG, 800, 'middle', MONO))
        body.append(text(x + cw / 2, y + 33, title, 15, INK, 700, 'middle'))
        body.append(text(x + cw / 2, y + 53, sub, 12, MUTED, 400, 'middle'))
        if not last:
            ax, ay = x + cw + 5, y + ch / 2
            body.append(f'<path d="M{ax} {ay} H{ax + gap - 14}" stroke="{WIRE}" stroke-width="2" stroke-linecap="round"/>')
            body.append(f'<path d="M{ax + gap - 16} {ay - 5} L{ax + gap - 9} {ay} L{ax + gap - 16} {ay + 5}" fill="none" '
                        f'stroke="{WIRE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    return svg(top + h_panel + PAD, body)


def figures():
    out = {}
    for lang, t in TEXT.items():
        out[f'assets/three-moves.{lang}.svg'] = moves_figure(t)
        out[f'assets/answers.{lang}.svg'] = status_figure(t)
        out[f'assets/how.{lang}.svg'] = how_figure(t)
        out[f'assets/scale.{lang}.svg'] = scale_figure(t)
    return out


if __name__ == '__main__':
    bad = 0
    for path, content in figures().items():
        full = os.path.join(ROOT, path)
        if '--check' in sys.argv:
            old = open(full, encoding='utf-8').read() if os.path.exists(full) else None
            if old != content:
                print('РАСХОДИТСЯ', path, '— перерисовать: python3 -I tools-local/make_figures.py')
                bad += 1
        else:
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'w', encoding='utf-8') as f:
                f.write(content)
            print('записано', path)
    if '--check' in sys.argv and not bad:
        print('картинки совпадают с кодом')
    sys.exit(1 if bad else 0)
