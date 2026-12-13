"""Точный ответ головоломки для малых n полным перебором (поиск в ширину от собранного ряда).

Ответ («число Бога») — сколько ходов нужно в худшем случае, чтобы собрать ряд из n карт.
Перебор обходит все n! раскладов, поэтому быстро работает только для малых n.

Запуск (из корня репы):
  python3 -I tools-local/diameter_bfs.py            n = 3…9, около 10 секунд
  python3 -I tools-local/diameter_bfs.py --max 10   плюс n = 10: 3,6 млн раскладов, около минуты и 1 ГБ памяти
Вывод: строки «n=<n> ответ=<число> раскладов=<n!>»; код выхода 1, если ответ разошёлся с таблицей README.
"""
import math
import sys

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from puzzle import apply, moves  # noqa: E402

KNOWN = {3: 3, 4: 4, 5: 8, 6: 16, 7: 22, 8: 30, 9: 40, 10: 49}  # таблица README, раздел «Прогресс»


def diameter(n):
    gens = list(moves(n).values())
    start = tuple(range(n))
    seen = {start}
    layer = [start]
    depth = 0
    while True:
        nxt = []
        for row in layer:
            for g in gens:
                r = apply(row, g)
                if r not in seen:
                    seen.add(r)
                    nxt.append(r)
        if not nxt:
            return depth, len(seen)
        layer = nxt
        depth += 1


def main():
    top = 9
    if '--max' in sys.argv:
        top = int(sys.argv[sys.argv.index('--max') + 1])
    bad = 0
    for n in range(3, top + 1):
        d, count = diameter(n)
        assert count == math.factorial(n), f'n={n}: обошли {count} раскладов, а должно быть {math.factorial(n)}'
        mark = 'совпало' if KNOWN.get(n) == d else f'РАСХОДИТСЯ с таблицей ({KNOWN.get(n)})'
        bad += KNOWN.get(n) != d
        print(f'n={n} ответ={d} раскладов={count} {mark}', flush=True)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
