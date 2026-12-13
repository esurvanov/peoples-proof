"""Проверка решения: собирает ли цепочка ходов данный расклад и сколько в ней ходов.

Это проверка, которую любой участник может повторить для любого заявленного маршрута.

Запуск (из корня репы):
  python3 -I tools-local/check_route.py "<расклад через запятую>" "<ходы>"
     пример: python3 -I tools-local/check_route.py "1,0,3,2" "E"
     расклад — какая карта лежит на каждой позиции 0..n-1; ходы — строка из букв X, E, O.
     Ход применяется так: новый ряд = [ряд[p] for p in ход] (определения ходов — tools-local/puzzle.py).
     Вывод: «верно: собрано за <k> ходов» и код 0, или «неверно: …» и код 1.
  python3 -I tools-local/check_route.py --selftest
     200 случайных раскладов: верная цепочка должна пройти, испорченная (один ход заменён) — не пройти.
"""
import random
import sys

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from puzzle import apply, moves  # noqa: E402


def check(row, route):
    n = len(row)
    if sorted(row) != list(range(n)):
        return False, f'расклад должен содержать числа 0..{n - 1} по одному разу'
    gens = moves(n)
    bad = set(route) - set(gens)
    if bad:
        return False, f'неизвестные ходы: {"".join(sorted(bad))}; можно только X, E, O'
    row = tuple(row)
    for m in route:
        row = apply(row, gens[m])
    if row != tuple(range(n)):
        return False, f'после {len(route)} ходов ряд не собран: {",".join(map(str, row))}'
    return True, f'собрано за {len(route)} ходов'


def selftest():
    rnd = random.Random(1959)
    caught = 0
    for _ in range(200):
        n = rnd.randint(4, 20)
        scramble = ''.join(rnd.choice('XEO') for _ in range(rnd.randint(5, 60)))
        row = tuple(range(n))
        for m in scramble:
            row = apply(row, moves(n)[m])
        route = scramble[::-1]  # каждый ход отменяет сам себя, поэтому обратный порядок собирает ряд
        ok, msg = check(row, route)
        assert ok, f'верная цепочка не прошла: {msg}'
        i = rnd.randrange(len(route))
        broken = route[:i] + rnd.choice([m for m in 'XEO' if m != route[i]]) + route[i + 1:]
        caught += not check(row, broken)[0]
    print(f'верных цепочек прошло: 200 из 200; испорченных поймано: {caught} из 200')
    return caught


def main():
    if sys.argv[1:] == ['--selftest']:
        sys.exit(0 if selftest() >= 190 else 1)
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    row = [int(x) for x in sys.argv[1].split(',')]
    ok, msg = check(row, sys.argv[2].strip())
    print(('верно: ' if ok else 'неверно: ') + msg)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
