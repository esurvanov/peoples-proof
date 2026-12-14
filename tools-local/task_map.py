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
Когда пересказы есть у всех задач, скрипт сам открывает карту и сайт проекта новым окном браузера поверх
остальных и печатает обе ссылки (случай 2026-12-14: после простого open вкладка ушла в окно за терминалом).
"""
import json
import os
import pathlib
import plistlib
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Худший случай: n, сколько операций нужно найденному массиву, доказанный предел сверху (None — ответ точный).
BOUNDS = [[15, 117, None], [16, 134, None], [17, 151, None], [18, 170, 194], [19, 190, 219], [20, 211, 243],
          [21, 234, 270], [22, 256, 297], [23, 282, 327], [24, 306, 355], [25, 332, 388]]


SITE = 'https://esurvanov.github.io/peoples-proof/'
# Браузеры на Chromium: ключ --new-window открывает новое окно на текущем рабочем столе.
CHROMIUM = {'com.google.chrome', 'com.google.chrome.beta', 'com.google.chrome.canary', 'org.chromium.chromium',
            'com.microsoft.edgemac', 'com.brave.browser', 'com.vivaldi.vivaldi', 'com.operasoftware.opera',
            'com.yandex.desktop.yandexbrowser'}


def mac_browser():
    """Bundle id браузера по умолчанию на macOS или None."""
    path = os.path.expanduser('~/Library/Preferences/com.apple.LaunchServices/com.apple.launchservices.secure.plist')
    try:
        with open(path, 'rb') as f:
            handlers = plistlib.load(f).get('LSHandlers', [])
    except (OSError, plistlib.InvalidFileException):
        return None
    for h in handlers:
        if h.get('LSHandlerURLScheme') == 'https':
            return h.get('LSHandlerRoleAll')
    return None


def mac_executable(bid):
    """Путь к исполняемому файлу приложения с этим bundle id из папок «Программы» или None."""
    for apps in ('/Applications', os.path.expanduser('~/Applications')):
        try:
            names = [n for n in os.listdir(apps) if n.endswith('.app')]
        except OSError:
            continue
        for name in names:
            try:
                with open(os.path.join(apps, name, 'Contents', 'Info.plist'), 'rb') as f:
                    info = plistlib.load(f)
            except (OSError, plistlib.InvalidFileException):
                continue
            if str(info.get('CFBundleIdentifier', '')).lower() == bid.lower():
                exe = os.path.join(apps, name, 'Contents', 'MacOS', info.get('CFBundleExecutable', ''))
                return exe if os.access(exe, os.X_OK) else None
    return None


def open_pages(urls):
    """Открыть страницы новым окном браузера поверх остальных; не вышло — тихо, ссылки всё равно напечатаны."""
    try:
        if sys.platform == 'darwin':
            bid = mac_browser()
            exe = mac_executable(bid) if bid and bid.lower() in CHROMIUM else None
            if exe:
                # Сам исполняемый файл: запущенный браузер получает --new-window и открывает новое окно
                # (open --args до уже запущенного браузера не доходит).
                subprocess.Popen([exe, '--new-window', *urls], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(['open', '-b', bid], timeout=20)  # вывести окно браузера вперёд
            else:
                for u in urls:
                    subprocess.run(['open', u], timeout=20)
        elif sys.platform.startswith('win'):
            for u in urls:
                os.startfile(u)
        else:
            for u in urls:
                subprocess.run(['xdg-open', u], timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        pass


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
        print(f'окно с картой не открыто: нет пересказа у задач ({len(missing)}) — допишите "summary" в {src}'
              ' и запустите снова; участнику скажите, почему окна пока нет:')
        for t in missing:
            print('  ' + t)
        return
    urls = [pathlib.Path(out).resolve().as_uri(), SITE]
    open_pages(urls)
    print('открыто в браузере:\n  ' + '\n  '.join(urls))


if __name__ == '__main__':
    main()
