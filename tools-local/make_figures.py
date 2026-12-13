"""Картинки для главной страницы: ходы головоломки с примером и текущие ответы для 15, 16, 17 карт.

Запуск (из корня репы):
  python3 -I tools-local/make_figures.py          — перерисовать assets/*.svg
  python3 -I tools-local/make_figures.py --check  — сверить файлы с тем, что рисует код (код выхода 1 — расходятся)
Ряды карт в примере считает puzzle.py, а не рука; ответы для 15–17 карт — таблица STATUS ниже, источники
каждого числа — строки У2, У3, У4, У9 в .claude/claims.md.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from puzzle import apply, moves  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
COLOR = {'X': '#2563eb', 'E': '#16a34a', 'O': '#ea580c'}
INK, MUTED, LINE, CARD = '#1f2328', '#59636e', '#d1d9e0', '#f6f8fa'
OK, OPEN, WORK = '#16a34a', '#d97706', '#2563eb'

# n: (посчитано ходов, верхняя граница или None, частей перебора закрыто, частей всего)
STATUS = {15: (117, 117, None, None), 16: (134, 135, None, None), 17: (151, None, 1, 4)}

TEXT = {
    'ru': {
        'moves_title': 'Три хода',
        'X': 'первые две карты', 'E': 'каждая пара с 1-й', 'O': 'каждая пара со 2-й',
        'example': 'Пример: 4 карты, 2 хода',
        'sorted': 'по порядку',
        'status_title': 'Сколько ходов нужно самому запутанному раскладу',
        'cards': 'карт',
        'done': 'посчитано', 'open': '134 или 135 — неизвестно', 'work': 'не меньше 151',
        'parts': 'перебор, хватит ли 151 хода: готова {a} часть из {b}',
        'axis': 'ходов',
    },
    'en': {
        'moves_title': 'Three moves',
        'X': 'first two cards', 'E': 'every pair from 1st', 'O': 'every pair from 2nd',
        'example': 'Example: 4 cards, 2 moves',
        'sorted': 'sorted',
        'status_title': 'Moves the most tangled order needs',
        'cards': 'cards',
        'done': 'computed', 'open': '134 or 135 — unknown', 'work': 'at least 151',
        'parts': 'search for whether 151 moves are enough: {a} of {b} parts done',
        'axis': 'moves',
    },
}


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def text(x, y, s, size=14, color=INK, weight=400, anchor='start'):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{esc(str(s))}</text>')


def card(x, y, label, w=40, h=50, fill=CARD, stroke=LINE, color=INK):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
            + text(x + w / 2, y + h / 2 + 7, label, 20, color, 600, 'middle'))


def chip(x, y, letter):
    return (f'<rect x="{x}" y="{y}" width="40" height="40" rx="8" fill="{COLOR[letter]}"/>'
            + text(x + 20, y + 28, letter, 22, '#ffffff', 700, 'middle'))


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}">\n<rect width="{w}" height="{h}" rx="12" fill="#ffffff" stroke="{LINE}"/>\n'
            + '\n'.join(body) + '\n</svg>\n')


def moves_figure(t):
    n, cw, gap, x0 = 8, 40, 10, 250
    m = moves(n)
    body = [text(24, 40, t['moves_title'], 20, INK, 700)]
    y = 70
    for letter in 'XEO':
        body.append(chip(24, y + 18, letter))
        body.append(text(76, y + 44, t[letter], 15, MUTED))
        for i in range(n):
            body.append(card(x0 + i * (cw + gap), y + 22, i + 1))
        perm = m[letter]
        for a in range(n):
            b = perm[a]
            if a < b:  # пара (a b) меняется местами — дуга над картами
                xa, xb = x0 + a * (cw + gap) + cw / 2, x0 + b * (cw + gap) + cw / 2
                body.append(f'<path d="M{xa} {y + 18} Q{(xa + xb) / 2} {y - 4} {xb} {y + 18}" fill="none" '
                            f'stroke="{COLOR[letter]}" stroke-width="3" stroke-linecap="round"/>')
                for xe in (xa, xb):
                    body.append(f'<path d="M{xe - 5} {y + 10} L{xe} {y + 19} L{xe + 5} {y + 10}" fill="none" '
                                f'stroke="{COLOR[letter]}" stroke-width="3" stroke-linecap="round"/>')
        y += 95
    # пример: ряды считает puzzle.apply
    y += 10
    body.append(f'<line x1="24" y1="{y - 12}" x2="736" y2="{y - 12}" stroke="{LINE}"/>')
    body.append(text(24, y + 20, t['example'], 17, INK, 700))
    row = (3, 1, 4, 2)
    m4 = moves(4)
    rows, steps = [row], 'EO'
    for s in steps:
        row = apply(row, m4[s])
        rows.append(row)
    if list(rows[-1]) != sorted(rows[0]):
        raise SystemExit('пример не собирается: ' + str(rows))
    x, yc = 24, y + 40
    for k, r in enumerate(rows):
        last = k == len(rows) - 1
        for i, v in enumerate(r):
            body.append(card(x + i * 34, yc, v, 30, 40, '#dcfce7' if last else CARD, OK if last else LINE))
        x += 4 * 34
        if not last:
            s = steps[k]
            body.append(f'<line x1="{x + 4}" y1="{yc + 20}" x2="{x + 66}" y2="{yc + 20}" stroke="{COLOR[s]}" stroke-width="3"/>')
            body.append(f'<path d="M{x + 58} {yc + 13} L{x + 67} {yc + 20} L{x + 58} {yc + 27}" fill="none" stroke="{COLOR[s]}" stroke-width="3"/>')
            body.append(f'<rect x="{x + 22}" y="{yc - 8}" width="26" height="22" rx="5" fill="{COLOR[s]}"/>')
            body.append(text(x + 35, yc + 9, s, 15, '#ffffff', 700, 'middle'))
            x += 76
    body.append(text(x + 6, yc + 27, t['sorted'], 15, OK, 600))
    return svg(760, y + 100, body)


def status_figure(t):
    x0, xmax, scale = 110, 160, 2.3  # ось от 0 до 160 ходов
    body = [text(24, 34, t['status_title'], 18, INK, 700)]
    for tick in range(0, xmax + 1, 40):
        xt = x0 + tick * scale
        body.append(f'<line x1="{xt}" y1="68" x2="{xt}" y2="228" stroke="{LINE}" stroke-dasharray="3 4"/>')
        body.append(text(xt, 62, tick, 12, MUTED, 400, 'middle'))
    body.append(text(x0 + xmax * scale + 12, 62, t['axis'], 12, MUTED, 400, 'start'))
    y = 70
    for n, (low, high, done, parts) in STATUS.items():
        body.append(text(24, y + 34, f'{n} {t["cards"]}', 17, INK, 700))
        w = low * scale
        if high == low:
            body.append(f'<rect x="{x0}" y="{y + 12}" width="{w}" height="34" rx="6" fill="{OK}"/>')
            body.append(text(x0 + w - 10, y + 35, low, 16, '#ffffff', 700, 'end'))
            body.append(text(x0 + w + 12, y + 35, t['done'], 14, OK, 600))
        elif high is not None:
            body.append(f'<rect x="{x0}" y="{y + 12}" width="{w}" height="34" rx="6" fill="{OPEN}"/>')
            body.append(f'<rect x="{x0 + w}" y="{y + 12}" width="6" height="34" rx="6" '
                        f'fill="#fef3c7" stroke="{OPEN}" stroke-width="2" stroke-dasharray="4 3"/>')
            body.append(text(x0 + w + 20, y + 35, '?', 18, OPEN, 800, 'middle'))
            body.append(text(x0 + w + 34, y + 35, t['open'], 14, OPEN, 700))
        else:
            body.append(f'<rect x="{x0}" y="{y + 12}" width="{w}" height="34" rx="6" fill="{WORK}"/>')
            body.append(f'<path d="M{x0 + w + 2} {y + 29} L{x0 + w + 26} {y + 29}" stroke="{WORK}" stroke-width="3" '
                        f'stroke-dasharray="4 4"/><path d="M{x0 + w + 22} {y + 22} L{x0 + w + 30} {y + 29} L{x0 + w + 22} {y + 36}" '
                        f'fill="none" stroke="{WORK}" stroke-width="3"/>')
            body.append(text(x0 + w - 10, y + 35, t['work'], 14, '#ffffff', 700, 'end'))
            px = x0 + w + 40
            for i in range(parts):
                fill = WORK if i < done else '#ffffff'
                body.append(f'<rect x="{px + i * 18}" y="{y + 20}" width="14" height="18" rx="3" fill="{fill}" stroke="{WORK}" stroke-width="1.5"/>')
            body.append(text(x0, y + 66, t['parts'].format(a=done, b=parts), 13, WORK, 600))
        y += 58
    return svg(760, 270, body)


def figures():
    out = {}
    for lang, t in TEXT.items():
        out[f'assets/moves.{lang}.svg'] = moves_figure(t)
        out[f'assets/status.{lang}.svg'] = status_figure(t)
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
