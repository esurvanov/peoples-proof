"""Карта задач комнаты: какие задачи свободны, по группам, с пересказом каждой в одну строку.

Агент участника строит её перед выбором задачи (agent/AGENTS.md, шаг 4). Запуск из папки agent:
  python3 -I ../tools-local/task_map.py work/tasks.json work/task-map.html

work/tasks.json пишет агент из списка открытых задач комнаты (list_room_tasks, status open):
  {"lang": "ru" | "en",
   "date": "2026-12-14",
   "tasks": [{"title": "<название задачи в комнате>", "free": true | false, "summary": "<суть одной строкой>"}],
   "bounds": [[n, найдено, верхняя граница или null], ...]   -- необязательно, иначе BOUNDS ниже}
free: никто не взял задачу. summary необязателен: без него берётся пересказ из task_summaries.json рядом
со скриптом, а если нет и там — на карте стоит название из комнаты, и скрипт печатает, каких пересказов нет.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Худший случай: n, сколько операций нужно найденному массиву, доказанный предел сверху (None — ответ точный).
BOUNDS = [[15, 117, None], [16, 134, None], [17, 151, None], [18, 170, 194], [19, 190, 219], [20, 211, 243],
          [21, 234, 270], [22, 256, 297], [23, 282, 327], [24, 306, 355], [25, 332, 388]]


def task_number(title):
    m = re.match(r'\s*Task\s+(\d+)', title)
    return int(m.group(1)) if m else 0


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    with open(src, encoding='utf-8') as f:
        data = json.load(f)
    lang = data.get('lang', 'en')
    with open(os.path.join(HERE, 'task_summaries.json'), encoding='utf-8') as f:
        known = json.load(f).get(lang, {})
    tasks, missing = [], []
    for t in data['tasks']:
        r = t.get('summary') or known.get(t['title'])
        if not r:
            missing.append(t['title'])
        tasks.append({'t': t['title'], 'f': bool(t['free']), 'n': task_number(t['title']), 'r': r or ''})
    page = {'lang': lang, 'date': data.get('date', ''), 'tasks': tasks,
            'bounds': [[n, lo, hi] if hi else [n, lo] for n, lo, hi in data.get('bounds', BOUNDS)]}
    with open(os.path.join(HERE, 'task_map.html'), encoding='utf-8') as f:
        html = f.read()
    blob = json.dumps(page, ensure_ascii=False).replace('</', '<\\/')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html.replace('const DATA=__DATA__;', 'const DATA=' + blob + ';', 1))
    free = sum(t['f'] for t in tasks)
    print(f'карта: {out} · задач {len(tasks)}, свободно {free}')
    if missing:
        print(f'нет пересказа ({len(missing)}) — допишите "summary" в {src}:')
        for t in missing:
            print('  ' + t)


if __name__ == '__main__':
    main()
