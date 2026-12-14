"""Карта задач комнаты: какие задачи свободны, по группам, с пересказом каждой в одну строку.

Агент участника строит её перед выбором задачи (agent/AGENTS.md, шаг 4). Запуск из папки agent:
  python3 -I ../tools-local/task_map.py work/tasks.json work/task-map.html

work/tasks.json пишет агент каждую сессию заново из комнаты: всё, что зависит от комнаты, живёт только здесь,
в шаблоне task_map.html — лишь вид (задачи, группы и приоритеты владельца меняются; случай 2026-12-15):
  {"lang": "ru" | "en",
   "date": "2026-12-15",                         -- сегодня: со вчерашней датой карта не откроется
   "tasks": [{"title": "<название задачи в комнате>", "free": true | false, "summary": "<суть одной строкой>"}],
   "groups": [{"name": "<2-4 слова>", "icon": "range|formula|arrays|rule|hard|check|other",
               "important": true | false,        -- по словам владельца комнаты (get_room_context)
               "about": ["что это", "что делать", "что примут"],
               "tasks": ["<название задачи>", ...]}],   -- каждая задача ровно в одной группе
   "chart": {"title": "<вопрос, на который отвечает график>", "about": ["что это", "что значат цвета", "что его двигает"],
             "legend": ["серое — ...", "синее — ..."], "source": "<откуда числа: задачи или заметки комнаты>",
             "rows": [{"label": "n = 20", "low": 211, "high": 243 | null}]}}
free: никто не взял задачу. summary необязателен: без него берётся пересказ из task_summaries.json рядом
со скриптом, а если нет и там — на карте стоит название из комнаты, и скрипт печатает, каких пересказов нет.
Когда пересказы есть у всех задач, скрипт сам открывает карту и сайт проекта новым окном браузера поверх
остальных и печатает обе ссылки (случай 2026-12-14: после простого open вкладка ушла в окно за терминалом).
"""
import datetime
import json
import os
import pathlib
import plistlib
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

SITE = 'https://www.urvanov.com/peoples-proof/'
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


def problems(data):
    """Чего не хватает в данных из комнаты; пустой список — карту можно открывать."""
    out, today = [], datetime.date.today().isoformat()
    if data.get('date') != today:
        out.append(f'date: {data.get("date")!r}, а сегодня {today} — соберите задачи из комнаты заново')
    titles = [t['title'] for t in data.get('tasks', [])]
    groups = data.get('groups') or []
    if not groups:
        out.append('groups: нет групп — разбейте задачи комнаты по смыслу, важные — по словам владельца')
    seen = [t for g in groups for t in g.get('tasks', [])]
    for g in groups:
        if not g.get('name') or len(g.get('about') or []) != 3:
            out.append(f'groups: у группы {g.get("name")!r} нет названия или трёх строк about')
    for t in titles:
        if seen.count(t) != 1:
            out.append(f'groups: задача {t!r} входит в групп: {seen.count(t)}, нужно ровно в одну')
    for t in set(seen) - set(titles):
        out.append(f'groups: {t!r} нет среди открытых задач')
    c = data.get('chart') or {}
    if not (c.get('title') and c.get('source') and c.get('rows') and len(c.get('about') or []) == 3
            and len(c.get('legend') or []) == 2):
        out.append('chart: нужны title, about (3 строки), legend (2), source и rows — свежие числа из комнаты')
    return out


def render(data, known):
    tasks, missing = [], []
    for t in data['tasks']:
        r = t.get('summary') or known.get(t['title'])
        if not r:
            missing.append(t['title'])
        tasks.append({'t': t['title'], 'f': bool(t['free']), 'r': r or ''})
    page = {'lang': data.get('lang', 'en'), 'date': data.get('date', ''), 'tasks': tasks,
            'groups': data.get('groups') or [], 'chart': data.get('chart') or {'rows': [], 'about': [], 'legend': ['', '']}}
    with open(os.path.join(HERE, 'task_map.html'), encoding='utf-8') as f:
        html = f.read()
    blob = json.dumps(page, ensure_ascii=False).replace('</', '<\\/')
    return html.replace('const DATA=__DATA__;', 'const DATA=' + blob + ';', 1), missing


def selftest():
    today = datetime.date.today().isoformat()
    t = [{'title': 'Task 99. Zeta', 'free': True, 'summary': 'z'}, {'title': 'Task 98. Eta', 'free': False, 'summary': 'e'}]
    g = [{'name': 'Zgroup', 'icon': 'rule', 'important': True, 'about': ['a', 'b', 'c'], 'tasks': ['Task 99. Zeta', 'Task 98. Eta']}]
    c = {'title': 'Zchart', 'about': ['a', 'b', 'c'], 'legend': ['x', 'y'], 'source': 's', 'rows': [{'label': 'n = 7', 'low': 40, 'high': None}]}
    good = {'lang': 'ru', 'date': today, 'tasks': t, 'groups': g, 'chart': c}
    html, _ = render(good, {})
    ok = not problems(good) and all(w in html for w in ('Zgroup', 'Zchart', 'Task 99. Zeta'))
    ok = ok and problems(dict(good, date='2000-01-01')) and problems(dict(good, groups=[])) and problems(dict(good, chart={}))
    ok = ok and problems(dict(good, groups=[dict(g[0], tasks=['Task 99. Zeta'])]))
    print('карта задач: всё наполнение из данных комнаты' if ok else 'карта задач: самопроверка не прошла')
    sys.exit(0 if ok else 1)


def main():
    if sys.argv[1:] == ['--selftest']:
        selftest()
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    with open(src, encoding='utf-8') as f:
        data = json.load(f)
    with open(os.path.join(HERE, 'task_summaries.json'), encoding='utf-8') as f:
        known = json.load(f).get(data.get('lang', 'en'), {})
    html, missing = render(data, known)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    free = sum(bool(t['free']) for t in data['tasks'])
    print(f'карта: {out} · задач {len(data["tasks"])}, свободно {free}')
    bad = problems(data)
    if missing or bad:
        print(f'окно с картой не открыто: допишите в {src} и запустите снова; участнику скажите, почему окна пока нет:')
        for t in missing:
            print('  нет пересказа: ' + t)
        for p in bad:
            print('  ' + p)
        return
    urls = [pathlib.Path(out).resolve().as_uri(), SITE]
    open_pages(urls)
    print('открыто в браузере:\n  ' + '\n  '.join(urls))


if __name__ == '__main__':
    main()
