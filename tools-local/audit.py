"""Проверка репы People's Proof — всё, что закрывается конечным списком признаков.

Запуск (из корня репы):
  python3 -I tools-local/audit.py
Код выхода 1 — есть ошибки (коммит блокируется хуком .githooks/pre-commit).

Проверки:
  1. обязательные файлы на месте;
  2. каждая относительная ссылка [текст](файл#якорь) ведёт на существующий файл и заголовок;
  3. эмодзи нет ни в .md, ни в tools-local/*.py;
  4. сразу после каждой схемы Mermaid есть строка-подпись «*Схема:», «*График:», «*Diagram:» или «*Chart:»;
  5. у каждой строки со статусом [?] есть [LINK|…] — что сделать для проверки;
  6. главная на русском и на английском называет одни и те же ответы (117, 134, 135, 151),
     а график в VERIFY.md совпадает с таблицей ответов diameter_bfs.py;
  7. check_route.py --selftest и diameter_bfs.py (n = 3…9) завершаются без ошибки;
  8. у таблиц нет пустых заголовков столбцов.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = ['README.md', 'README.en.md', 'JOIN.md', 'VERIFY.md', 'ROADMAP.md',
            'tools-local/puzzle.py', 'tools-local/diameter_bfs.py', 'tools-local/check_route.py']
EMOJI = re.compile('[' + chr(0x2600) + '-' + chr(0x27BF) + chr(0x1F000) + '-' + chr(0x1FAFF) + chr(0xFE0F) + ']')
LINK = re.compile(r'\[[^\]]*\]\(([^)\s]+)\)')
CAPTION = ('*Схема:', '*График:', '*Diagram:', '*Chart:')
RUNS = [
    (['tools-local/check_route.py', '--selftest'], 'испорченных поймано: 200 из 200'),
    (['tools-local/diameter_bfs.py'], 'n=9 ответ=40'),
]

errors = []


def read(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        return f.read()


def slug(heading):
    s = ''.join(ch for ch in heading.strip().lower() if ch.isalnum() or ch in ' -_')
    return s.replace(' ', '-')


def md_files():
    out = subprocess.run(['git', 'ls-files', '*.md'], cwd=ROOT, capture_output=True, text=True).stdout.split()
    return sorted(f for f in out if '/' not in f) or sorted(f for f in os.listdir(ROOT) if f.endswith('.md') and not f.startswith('CLAUDE'))


for path in REQUIRED:
    if not os.path.isfile(os.path.join(ROOT, path)):
        errors.append(f'нет обязательного файла: {path}')

for md in md_files():
    text = read(md)
    lines = text.splitlines()
    for target in LINK.findall(text):
        if target.startswith(('http://', 'https://', 'mailto:')):
            continue
        file_part, _, anchor = target.partition('#')
        dest = file_part or md
        if not os.path.isfile(os.path.join(ROOT, dest)):
            errors.append(f'{md}: ссылка на несуществующий файл {target}')
        elif anchor and anchor not in {slug(h) for h in re.findall(r'(?m)^#+\s+(.*)$', read(dest))}:
            errors.append(f'{md}: нет заголовка для якоря {target}')
    for i, line in enumerate(lines, 1):
        if EMOJI.search(line):
            errors.append(f'{md}:{i}: эмодзи')
        if '`[?]`' in line and '[LINK' not in line:
            errors.append(f'{md}:{i}: [?] без [LINK|что сделать для проверки]')
    for i in range(len(lines) - 1):
        # строка заголовка таблицы: следующая — разделитель |---|, предыдущая — не строка таблицы
        if re.match(r'^\|[\s:|-]+\|$', lines[i + 1]) and lines[i].startswith('|') and not (i and lines[i - 1].startswith('|')):
            cells = lines[i].strip().strip('|').split('|')
            if any(not c.strip() for c in cells):
                errors.append(f'{md}:{i + 1}: у таблицы пустой заголовок столбца — на GitHub это пустая полоса')
    in_mermaid = False
    for i, line in enumerate(lines):
        if line.strip() == '```mermaid':
            in_mermaid = True
        elif in_mermaid and line.strip() == '```':
            in_mermaid = False
            nxt = lines[i + 1] if i + 1 < len(lines) else ''
            if not nxt.startswith(CAPTION):
                errors.append(f'{md}:{i + 2}: под схемой нет подписи (*Схема: … / *График: …)')

for name in sorted(os.listdir(os.path.join(ROOT, 'tools-local'))):
    if name.endswith('.py'):
        for i, line in enumerate(read(f'tools-local/{name}').splitlines(), 1):
            if EMOJI.search(line):
                errors.append(f'tools-local/{name}:{i}: эмодзи')


for number in ('117', '134', '135', '151'):
    for path in ('README.md', 'README.en.md', 'VERIFY.md'):
        if number not in read(path):
            errors.append(f'{path}: нет ответа {number} из таблицы ответов')

chart = re.findall(r'bar \[([^\]]*)\]', read('VERIFY.md'))
known = re.search(r'KNOWN = \{([^}]*)\}', read('tools-local/diameter_bfs.py')).group(1)
known_values = ', '.join(v.split(':')[1].strip() for v in known.split(','))
if chart != [known_values]:
    errors.append(f'VERIFY.md: график {chart} расходится с таблицей diameter_bfs.py [{known_values}]')

for args, expect in RUNS:
    run = subprocess.run([sys.executable, '-I'] + [os.path.join(ROOT, args[0])] + args[1:],
                         capture_output=True, text=True, timeout=300)
    if run.returncode != 0 or expect not in run.stdout:
        errors.append(f'{" ".join(args)}: код {run.returncode}, ожидалось «{expect}»; вывод: {run.stdout.strip()[-200:]}')

for e in errors:
    print('ОШИБКА', e)
print('аудит: ошибок нет' if not errors else f'аудит: ошибок {len(errors)}')
sys.exit(1 if errors else 0)
