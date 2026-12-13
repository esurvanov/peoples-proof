"""Головоломка 1959 года (набор ходов Rapaport M2 из библиотеки CayleyPy): ходы и их применение.

Ряд из n карт, позиции 0..n-1. Три хода, каждый меняет местами пары позиций:
  X — пара (0 1);
  E — пары (0 1), (2 3), (4 5), … — все пары, целиком помещающиеся в ряд;
  O — пары (1 2), (3 4), (5 6), … — все пары, целиком помещающиеся в ряд.
Каждый ход, сделанный дважды, возвращает ряд назад.
Источник определения: функция rapaport_m2 в CayleyPy (https://github.com/cayleypy/cayleypy).
"""


def moves(n):
    """Каждый ход — перестановка позиций: новый ряд = [ряд[p] for p in ход]."""
    def swaps(pairs):
        perm = list(range(n))
        for a, b in pairs:
            perm[a], perm[b] = perm[b], perm[a]
        return tuple(perm)
    return {
        'X': swaps([(0, 1)]),
        'E': swaps([(i, i + 1) for i in range(0, n - 1, 2)]),
        'O': swaps([(i, i + 1) for i in range(1, n - 1, 2)]),
    }


def apply(row, move):
    return tuple(row[p] for p in move)
