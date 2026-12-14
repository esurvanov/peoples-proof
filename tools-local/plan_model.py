"""План задачи одной страницей-моделью: участник сам пробует задачу на маленьком массиве до того, как агент её начнёт.

Агент участника строит её перед началом задачи (agent/AGENTS.md, шаг 4). Запуск из папки agent:
  python3 -I ../tools-local/plan_model.py work/plan.json work/plan.html
  python3 -I ../tools-local/plan_model.py --selftest

work/plan.json пишет агент:
  {"lang": "ru" | "en",
   "task": "Task 2.3",          -- как задача называется в комнате, коротко
   "n": 20,                     -- сколько чисел в массиве в настоящей задаче
   "record": 211,               -- сколько ходов нужно самому трудному из найденных массивов
   "target": 212,               -- что ищем
   "swaps": "2+",               -- сколько обменов от известного массива пробуем и почему, словами участника
   "budget": "4 core-hours",    -- сколько считаем; у числа должен быть источник, который агент может назвать
   "map": "task-map.html"}      -- необязательно: карта задач рядом, тогда на странице две вкладки

Это один образец — для задачи «найти массив труднее рекорда»; под задачу другого вида агент строит
страницу сам по тем же правилам (agent/AGENTS.md, шаг 4). На странице одна модель: слева массив и три хода X, E, O, справа карта всех массивов из 4-7 чисел (центр —
отсортированный, кольцо — сколько ходов нужно), поиск массива труднее рекорда прыжками по той же карте и четыре
независимых параметра, под каждым — значение из настоящей задачи. Скрипт открывает страницу новым окном браузера
и печатает ссылку. Согласие участника — вопросом в чате, на странице кнопок согласия нет.
"""
import json
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from task_map import open_pages  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
NEED = ('task', 'n', 'record', 'target', 'swaps', 'budget')


def render(data):
    missing = [k for k in NEED if data.get(k) in (None, '')]
    if missing:
        sys.exit('в плане нет полей: ' + ', '.join(missing))
    page = {'lang': data.get('lang', 'en'), 'map': data.get('map', '')}
    page.update({k: data[k] for k in NEED})
    with open(os.path.join(HERE, 'plan_model.html'), encoding='utf-8') as f:
        html = f.read()
    if html.count('const DATA=__DATA__;') != 1:
        sys.exit('plan_model.html: нет места для данных')
    blob = json.dumps(page, ensure_ascii=False).replace('</', '<\\/')
    return html.replace('const DATA=__DATA__;', 'const DATA=' + blob + ';', 1)


def selftest():
    sample = {'lang': 'ru', 'task': 'Task 2.3', 'n': 20, 'record': 211, 'target': 212, 'swaps': '2+', 'budget': '4'}
    html = render(sample)
    ok = '"record": 211' in html and '__DATA__;' not in html.split('<script>', 1)[1].split('const TXT', 1)[0]
    for move in ('data-op="X"', 'data-op="E"', 'data-op="O"', 'id="sn"', 'id="sr"', 'id="sk"', 'id="sb"'):
        ok = ok and move in html
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'plan.html')
        with open(out, 'w', encoding='utf-8') as f:
            f.write(html)
        ok = ok and os.path.getsize(out) > 5000
    print('модель плана собирается' if ok else 'модель плана: ошибка сборки')
    sys.exit(0 if ok else 1)


def main():
    if sys.argv[1:] == ['--selftest']:
        selftest()
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    with open(src, encoding='utf-8') as f:
        data = json.load(f)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(render(data))
    url = pathlib.Path(out).resolve().as_uri()
    open_pages([url])
    print('план открыт в браузере:\n  ' + url)


if __name__ == '__main__':
    main()
