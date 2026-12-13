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
  8. нет выдуманных и шаблонных фраз, уже найденных владельцем (BANNED): ложный возраст задачи,
     самопохвала «честная», «ни люди, ни компьютеры», рубленое «Пока.»;
  7. check_route.py --selftest и diameter_bfs.py (n = 3…9) завершаются без ошибки.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = ['README.md', 'README.en.md', 'JOIN.md', 'VERIFY.md', 'IDEAS.md', 'ROADMAP.md', 'CLAUDE.md',
            'tools-local/puzzle.py', 'tools-local/diameter_bfs.py', 'tools-local/check_route.py']
EMOJI = re.compile('[' + chr(0x2600) + '-' + chr(0x27BF) + chr(0x1F000) + '-' + chr(0x1FAFF) + chr(0xFE0F) + ']')
LINK = re.compile(r'\[[^\]]*\]\(([^)\s]+)\)')
CAPTION = ('*Схема:', '*График:', '*Diagram:', '*Chart:')
BANNED = [  # (фраза, почему нельзя) — найдено владельцем 2026-12-13
    ('67 лет', 'задаче о числе ходов около года; в 1959 году доказали другое свойство'),
    ('67 years', 'то же на английском'),
    ('честн', 'самопохвала: честность показывают фактами, а не словом'),
    ('honest', 'то же на английском'),
    ('ни люди, ни', 'выдумано: компьютеры решили случаи до 15 карт; шаблон «ни А, ни Б — а вместе?»'),
    ('neither people nor', 'то же на английском'),
    (' Пока.', 'рубленая драматическая концовка'),
    (' Yet.', 'то же на английском'),
]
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
    return sorted(f for f in os.listdir(ROOT) if f.endswith('.md'))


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
    in_mermaid = False
    for i, line in enumerate(lines):
        if line.strip() == '```mermaid':
            in_mermaid = True
        elif in_mermaid and line.strip() == '```':
            in_mermaid = False
            nxt = lines[i + 1] if i + 1 < len(lines) else ''
            if not nxt.startswith(CAPTION):
                errors.append(f'{md}:{i + 2}: под схемой нет подписи (*Схема: … / *График: …)')

for md in ('README.md', 'README.en.md', 'JOIN.md', 'ROADMAP.md'):
    for i, line in enumerate(read(md).splitlines(), 1):
        for phrase, why in BANNED:
            # фраза с пробелом в начале — точное совпадение с учётом регистра («Yet.», но не «yet.»)
            hit = phrase in line if phrase.startswith(' ') else phrase.lower() in line.lower()
            if hit:
                errors.append(f'{md}:{i}: запрещённая фраза «{phrase.strip()}» — {why}')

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
