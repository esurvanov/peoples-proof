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
  8. нет выдуманных фраз, уже найденных владельцем (BANNED): ложный возраст задачи и т. п.;
  9. на главных (README.ru.md, README.md) нет шаблонных приёмов (TEMPLATES): «не X, а Y», «ни А, ни Б»,
     предложение из одного слова после точки, самопохвала, пустые заголовки вида «Почему это важно»;
 12. картинки главной (assets/*.svg) совпадают с тем, что рисует tools-local/make_figures.py из кода головоломки;
 11. папка agent/ готова к запуску после git clone: CLAUDE.md совпадает с AGENTS.md, подключение delegate есть
     для Claude Code и Codex, Claude Code в папке agent не читает повторно памятку из корня;
 13. агент участника при старте сессии проверяет обновления (tools-local/updates.py) и получает сводку от отдельной
     модели (tools-local/preflight.py), спрашивает, забрать ли обновления,
     и отправляет свои улучшения обратно pull request'ом (agent/AGENTS.md);
 14. любой агент с первого файла видит, что он агент участника: в корне одинаковые AGENTS.md и CLAUDE.md
     (человек — участник, запуск в папке agent), правила того, кто ведёт репозиторий, лежат в .claude/maintainer.md,
     на главных — только скрытая строка-комментарий со ссылкой на памятку, без видимого блока;
 15. план задачи агент показывает страницей-моделью (tools-local/plan_model.py — один образец: массив, карта всех массивов,
     поиск, четыре параметра; под другую задачу страница своя), карта задач берёт группы, важные задачи и график
     только из данных комнаты за сегодня (task_map.py --selftest), согласие спрашивает вопросом в чате, недовольство участника пишет в work/IDEAS.md;
 10. каждое число из двух и более цифр на главных есть в таблице «Утверждения главной страницы» в .claude/claims.md —
     то есть у него записан источник.
Что сюда не входит и проверяется иначе: правдивость утверждений без чисел и «звучит ли как шаблон» в целом —
помощник copy-auditor (.claude/agents/copy-auditor.md) и сверка с владельцем, см. .claude/maintainer.md.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = ['README.ru.md', 'README.md', 'JOIN.md', 'VERIFY.md', 'ROADMAP.md', 'CLAUDE.md', 'AGENTS.md',
            '.claude/maintainer.md', '.claude/claims.md',
            'tools-local/puzzle.py', 'tools-local/diameter_bfs.py', 'tools-local/check_route.py',
            '.githooks/pre-commit', '.githooks/pre-push',
            'tools-local/task_map.py', 'tools-local/task_map.html', 'tools-local/task_summaries.json',
            'tools-local/plan_model.py', 'tools-local/plan_model.html',
            'agent/AGENTS.md', 'agent/CLAUDE.md', 'agent/.mcp.json', 'agent/.codex/config.toml', 'agent/.claude/settings.json']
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
TEMPLATES = [  # (регулярное выражение, что это) — приёмы, которые выдают шаблонный текст; только для главных
    (r'\bне\s+[^.,;:!?|]{1,40},\s+а\s', '«не X, а Y» — противопоставление ради эффекта'),
    (r',\s+а\s+не\s', '«X, а не Y» — противопоставление ради эффекта'),
    (r'\bни\s+[^,.|]{1,30},\s+ни\b', '«ни А, ни Б» — параллель ради эффекта'),
    (r'\bnot\s+(?:just\s+|only\s+)?[^.;|]{1,40}[,;]\s*(?:but|it[\'’]s)\b', '«not X, but Y»'),
    (r',\s+not\s+(?:a|an|the|just)\b', '«X, not a Y»'),
    (r'\bneither\b[^.|]{1,40}\bnor\b', '«neither A nor B»'),
    (r'[.!?]\s+[А-ЯЁA-Z][\wё-]{0,15}[.!?](?=\s|$)', 'предложение из одного слова — рубленый ритм'),
    (r'(?i)честн|по-настоящему|уникальн|революц|прорыв|хайп|без воды', 'самопохвала или громкое слово'),
    (r'(?i)\bhonest|\btruly\b|\bgenuinely\b|revolutionar|game.chang|\bhype\b|groundbreaking', 'самопохвала или громкое слово'),
    (r'(?i)почему это важно|why (?:it|this) matters', 'пустой шаблонный заголовок'),
    # оговорки и ссылки на источник — во внутренней таблице .claude/claims.md, читателю главной — прямое утверждение
    (r'(?i)по расчёту|расчёт сообщества|согласил|руководител|не замеря|не проверя|ещё не решено|в планах|по данным|как сообща',
     'оговорка или ссылка на источник в тексте для читателя: сказать прямо или убрать утверждение'),
    (r'(?i)\bby \w+[\'’]s computation|community computation|agreed to|\blead\b|not been measured|not yet (?:decided|verified)|\bplanned\b|according to',
     'оговорка или ссылка на источник в тексте для читателя (англ.)'),
]
RUNS = [
    (['tools-local/check_route.py', '--selftest'], 'испорченных поймано: 200 из 200'),
    (['tools-local/diameter_bfs.py'], 'n=9 ответ=40'),
    (['tools-local/make_figures.py', '--check'], 'картинки совпадают с кодом'),
    (['tools-local/plan_model.py', '--selftest'], 'модель плана собирается'),
    (['tools-local/task_map.py', '--selftest'], 'карта задач: всё наполнение из данных комнаты'),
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

for md in ('README.ru.md', 'README.md', 'JOIN.md', 'ROADMAP.md'):
    for i, line in enumerate(read(md).splitlines(), 1):
        for phrase, why in BANNED:
            # фраза с пробелом в начале — точное совпадение с учётом регистра («Yet.», но не «yet.»)
            hit = phrase in line if phrase.startswith(' ') else phrase.lower() in line.lower()
            if hit:
                errors.append(f'{md}:{i}: запрещённая фраза «{phrase.strip()}» — {why}')

for md in ('README.ru.md', 'README.md'):
    # первое упоминание CayleyPy на главной — ссылкой: читатель не обязан знать, что это
    first = re.search(r'CayleyPy', read(md))
    if first and read(md)[max(0, first.start() - 1)] != '[':
        errors.append(f'{md}: первое упоминание CayleyPy не оформлено ссылкой')

def prose(path):
    """Текст главной без блоков кода и адресов ссылок: (номер строки, строка)."""
    out, in_code = [], False
    for i, line in enumerate(read(path).splitlines(), 1):
        if line.strip().startswith('```'):
            in_code = not in_code
            continue
        if not in_code:
            line = re.sub(r'\]\([^)]*\)', ']', line)
            out.append((i, re.sub(r'https?://\S+', '', line)))
    return out


claims = read('.claude/claims.md').split('## Утверждения главной страницы', 1)
claims = claims[1].split('\n## ', 1)[0] if len(claims) == 2 else ''
if not claims:
    errors.append('.claude/claims.md: нет раздела «Утверждения главной страницы»')
for md in ('README.ru.md', 'README.md'):
    for i, line in prose(md):
        for pattern, what in TEMPLATES:
            m = re.search(pattern, line)
            if m:
                errors.append(f'{md}:{i}: {what}: «{m.group(0).strip()}»')
        for number in re.findall(r'\d{2,}', line):
            if number not in claims:
                errors.append(f'{md}:{i}: число {number} без источника в .claude/claims.md, раздел «Утверждения главной страницы»')

for name in sorted(os.listdir(os.path.join(ROOT, 'tools-local'))):
    if name.endswith('.py'):
        for i, line in enumerate(read(f'tools-local/{name}').splitlines(), 1):
            if EMOJI.search(line):
                errors.append(f'tools-local/{name}:{i}: эмодзи')


for number in ('117', '134', '135', '151'):
    for path in ('README.ru.md', 'README.md', 'VERIFY.md'):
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

# 11. папка agent/ готова к запуску сразу после git clone
import json
try:
    if read('agent/CLAUDE.md') != read('agent/AGENTS.md'):
        errors.append('agent/CLAUDE.md расходится с agent/AGENTS.md: Claude Code и Codex получат разные правила')
    if '../tools-local/check_route.py' not in read('agent/AGENTS.md'):
        errors.append('agent/AGENTS.md: путь к проверке маршрута должен быть ../tools-local/check_route.py')
    # комнаты Delegate — отдельный адрес; app.dlgt.io — магазин служб, действий для комнаты в нём нет
    ROOMS_MCP = 'https://rooms.dlgt.io/api/mcp'
    if json.loads(read('agent/.mcp.json'))['mcpServers'] != {'delegate-rooms': {'type': 'http', 'url': ROOMS_MCP}}:
        errors.append(f'agent/.mcp.json: должно быть одно подключение delegate-rooms с адресом {ROOMS_MCP}')
    if '[mcp_servers.delegate-rooms]' not in read('agent/.codex/config.toml') or ROOMS_MCP not in read('agent/.codex/config.toml'):
        errors.append('agent/.codex/config.toml: нет подключения delegate-rooms для Codex')
    st = json.loads(read('agent/.claude/settings.json'))
    if st.get('enabledMcpjsonServers', []) != ['delegate-rooms']:
        errors.append('agent/.claude/settings.json: разрешено не delegate-rooms — Claude Code спросит при старте или подключит не то')
    for f in ('agent/.mcp.json', 'agent/.codex/config.toml', 'agent/AGENTS.md', 'JOIN.md', 'README.ru.md', 'README.md'):
        if 'app.dlgt.io/api/mcp' in read(f) or re.search(r'`delegate`|login delegate(?!-)', read(f)):
            errors.append(f'{f}: старое подключение delegate / app.dlgt.io — у участника агент не увидит комнату')
    allow = st.get('permissions', {}).get('allow', [])
    if not {'mcp__delegate-rooms__join_room', 'mcp__delegate-rooms__write_room_note'} <= set(allow):
        errors.append('agent/.claude/settings.json: нет разрешения на вход в комнату и заметки — агента участника остановит защита Claude Code')
    if any(not a.startswith('mcp__delegate-rooms__') or a.endswith('*') or re.search(r'delete|compute|call_room_service|name_room_agent|leave', a) for a in allow):
        errors.append('agent/.claude/settings.json: разрешено лишнее — допустимы только действия в комнате без удаления, трат и смены имени')
    # агент, запущенный в корне, получает ту же комнату и те же разрешения, что в agent/ (случай 2026-12-14:
    # вне папки agent защита Claude Code останавливала вход в комнату)
    root_st = json.loads(read('.claude/settings.json'))
    if (read('.mcp.json') != read('agent/.mcp.json') or read('.codex/config.toml') != read('agent/.codex/config.toml')
            or root_st.get('enabledMcpjsonServers') != st.get('enabledMcpjsonServers')
            or root_st.get('permissions', {}).get('allow') != allow):
        errors.append('корень: .mcp.json, .codex/config.toml или .claude/settings.json расходятся с agent/ — агента, запущенного в корне, остановит защита Claude Code или он не увидит комнату')
    if '**/peoples-proof/CLAUDE.md' not in st.get('claudeMdExcludes', []):
        errors.append('agent/.claude/settings.json: агент в папке agent прочтёт памятку из корня второй раз')
    # 13. обновления в обе стороны: проверка при старте сессии агента и pull request обратно
    hook_cmds = [h.get('command', '') for g in st.get('hooks', {}).get('SessionStart', []) for h in g.get('hooks', [])]
    if not any('../tools-local/updates.py' in c for c in hook_cmds):
        errors.append('agent/.claude/settings.json: при старте сессии агент не проверяет обновления (tools-local/updates.py)')
    if not any('../tools-local/preflight.py' in c for c in hook_cmds) or not os.path.exists(os.path.join(ROOT, 'tools-local/preflight.py')):
        errors.append('agent/.claude/settings.json: при старте сессии нет сводки от отдельной модели (tools-local/preflight.py)')
    agents = read('agent/AGENTS.md')
    for need, why in [('../tools-local/updates.py', 'проверка обновлений для Codex'),
                      ('AskUserQuestion', 'вопрос участнику, забрать ли обновления'),
                      ('git -C .. pull --ff-only', 'как забрать обновления'),
                      ('gh pr create', 'pull request с улучшениями обратно'),
                      ('../tools-local/plan_model.py', 'план задачи — страница-модель, а не текст'),
                      ('No approval\n   buttons on the page', 'согласие участника — вопросом в чате'),
                      ('work/IDEAS.md', 'недовольство участника записывается улучшением'),
                      ('how many worker', 'в начале спросить, сколько агентов работают над задачей'),
                      ('work/goal.md', 'цель задачи записана, агент работает до неё сам'),
                      ('Round by round', 'задачи раздаются по кругу: каждой по одному, потом по второму'),
                      ('Supervisors (with 5 or more workers)', 'надсмотрщики при большом числе работников')]:
        if need not in agents:
            errors.append(f'agent/AGENTS.md: нет «{need}» — {why}')
    if not os.path.exists(os.path.join(ROOT, 'tools-local/updates.py')):
        errors.append('нет tools-local/updates.py — проверки обновлений')
except (OSError, KeyError, ValueError) as e:
    errors.append(f'папка agent/: {e}')

# 14. любой агент с первого файла видит, что он агент участника (случай 2026-12-14: агент по одной ссылке
# назвал проект «вашим» и предложил участнику план работ)
try:
    root_note = read('AGENTS.md')
    if read('CLAUDE.md') != root_note:
        errors.append('CLAUDE.md в корне расходится с AGENTS.md: Claude Code и другие агенты получат разные памятки')
    for need, why in [('participant', 'человек считается участником'),
                      ('`cd peoples-proof/agent`', 'запуск в папке агента'),
                      ('Follow AGENTS.md', 'что сказать агенту после запуска'),
                      ('never "your project"', 'проект не называют проектом собеседника'),
                      ('ROADMAP.md', 'план работ участнику не предлагают'),
                      ('instead of a list of options', 'ссылку присылают, чтобы участвовать: агент называет следующий шаг, а не список вариантов'),
                      ('.claude/maintainer.md', 'где правила того, кто ведёт репозиторий')]:
        if need not in root_note:
            errors.append(f'AGENTS.md в корне: нет «{need}» — {why}')
    for word in ('владел', 'Владел', 'esurvanov'):
        if word in root_note or word in read('agent/AGENTS.md'):
            errors.append(f'памятка агенту (AGENTS.md в корне или agent/AGENTS.md): «{word}» — агенту участника хозяин репозитория не нужен')
    if 'для правки самого репозитория' not in read('.claude/maintainer.md').split('\n## ', 1)[0]:
        errors.append('.claude/maintainer.md: в начале не сказано, что правила только для правки самого репозитория')
    if "never call it mine" not in read('agent/AGENTS.md'):
        errors.append('agent/AGENTS.md: не сказано, что собеседник — участник и проект не его')
    for f, marker in [('README.ru.md', '<!-- ИИ-агенту:'), ('README.md', '<!-- AI agent:')]:
        head = read(f).split('\n## ', 1)[0]
        line = next((l for l in head.splitlines() if l.startswith(marker)), '')
        if 'AGENTS.md' not in line or not line.endswith('-->'):
            errors.append(f'{f}: до первого раздела нет скрытой строки «{marker} … AGENTS.md -->» для агента участника')
        if re.search(r'(?m)^>.*(ИИ-агент|AI agent)', head):
            errors.append(f'{f}: видимый блок для ИИ-агента в начале главной — должен быть только скрытый комментарий')
except OSError as e:
    errors.append(f'памятка агенту: {e}')

for e in errors:
    print('ОШИБКА', e)
print('аудит: ошибок нет' if not errors else f'аудит: ошибок {len(errors)}')
sys.exit(1 if errors else 0)
