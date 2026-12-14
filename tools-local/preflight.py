#!/usr/bin/env python3
"""Start-of-session brief by a separate model, before the participant types anything.

Claude Code runs it as a SessionStart hook (agent/.claude/settings.json, matcher "startup").
Hooks of that event cannot call a model themselves, so this script gathers the state of the clone
and asks a separate headless `claude -p` (the participant's own login, usually a subscription;
the smallest model) for a brief of at most 5 lines. The brief is shown to the participant and
added to the agent's context.

Gathered: tools-local/updates.py output, agent/agent-settings.md, the end of agent/night-log.md,
the newest files in agent/work/, and when the room's task list was last saved (agent/work/tasks.json). Nothing is sent anywhere else.
Never blocks the session: without the `claude` command, on error or after 90 seconds it prints
one line and exits 0. The child session gets PP_PREFLIGHT_CHILD=1 and only user settings,
so it does not run this hook again.

Run by hand: python3 -I tools-local/preflight.py
"""
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, 'agent')

PROMPT = """You check the start of a session for an AI agent that works on People's Proof, an open puzzle
(a row of n cards, three allowed kinds of move: how many moves sort any order). Below is the state of the
participant's copy, gathered just now. Answer in the participant's language (system locale: {lang}),
exactly 5 lines, no preamble, plain words. Start every line with a status word, then " | ", then a short
label of 1-3 words, then ": ", then the text. Status words (always in English):
OK   - in order, nothing to do;
WARN - needs the participant's attention or answer (new commits to pull, local changes, unfinished work);
FAIL - missing or broken, the work cannot go on without it (no settings file, an error).
The 5 lines:
1. What is new in the shared repository (new commits: the agent asks the participant before pulling).
2. What is already in progress or done (night log, recent work files); nothing yet on a first start is OK.
3. What is wrong (missing settings, errors) or "nothing wrong".
4. The room: when the task list was last received from it, how many tasks, how many free. OK if today;
   WARN if older or never (then the agent connects to the room first). Say it is the last received list,
   not a live check of the connection.
5. The agent's first step in this session, one sentence; its status is the worst of lines 1-4.
Example line: OK | Updates: none, this copy is up to date.
Use only facts from the state below; do not invent.

{state}"""


def read_tail(path, lines):
    try:
        with open(path, encoding='utf-8') as f:
            return ''.join(f.readlines()[-lines:]).strip() or '(empty)'
    except OSError:
        return '(missing)'


def recent_work(limit=8):
    work = os.path.join(AGENT, 'work')
    found = []
    for base, _, files in os.walk(work):
        for name in files:
            p = os.path.join(base, name)
            try:
                found.append((os.path.getmtime(p), os.path.relpath(p, AGENT)))
            except OSError:
                pass
    found.sort(reverse=True)
    return '\n'.join(f'{time.strftime("%Y-%m-%d %H:%M", time.localtime(t))}  {p}' for t, p in found[:limit]) or '(none)'


def room_tasks():
    path = os.path.join(AGENT, 'work', 'tasks.json')
    try:
        with open(path, encoding='utf-8') as f:
            tasks = json.load(f).get('tasks', [])
        saved = time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(path)))
    except (OSError, ValueError, AttributeError):
        return '(never: no task list saved yet)'
    free = sum(bool(t.get('free')) for t in tasks)
    return f'saved {saved}, today is {time.strftime("%Y-%m-%d")}; tasks {len(tasks)}, free {free}'


def gather():
    try:
        upd = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools-local', 'updates.py')],
                             capture_output=True, text=True, timeout=40).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        upd = '(update check did not finish)'
    return '\n\n'.join([
        '## Update check (tools-local/updates.py)\n' + upd,
        '## agent/agent-settings.md\n' + read_tail(os.path.join(AGENT, 'agent-settings.md'), 10),
        '## agent/night-log.md, last 15 lines\n' + read_tail(os.path.join(AGENT, 'night-log.md'), 15),
        '## Newest files in agent/work/\n' + recent_work(),
        '## Room task list last received (agent/work/tasks.json)\n' + room_tasks(),
    ])


# Status marks: plain text signs, not emoji, coloured with their line: check, triangle, cross
# (written as code points, see audit.py).
MARKS = {'OK': chr(0x2713), 'WARN': chr(0x25B2), 'FAIL': chr(0x2717)}
# Text colour of the line on the participant's screen (ANSI: green, yellow, red); the agent gets plain text.
COLORS = {'OK': '\x1b[32m', 'WARN': '\x1b[33m', 'FAIL': '\x1b[31m'}
RESET = '\x1b[0m'


def mark(brief):
    """Turn "OK | text" lines into (status, "<mark> text"); a line with an unknown status counts as WARN."""
    out = []
    for line in brief.splitlines():
        line = line.strip().lstrip('0123456789. ')
        if not line:
            continue
        status, sep, text = line.partition('|')
        status = status.strip().upper()
        if not (sep and status in MARKS):
            status, text = 'WARN', line
        out.append((status, f'{MARKS[status]} {text.strip()}'))
    return out


def emit(lines):
    brief = '\n'.join(text for _, text in lines)
    shown = '\n'.join(f'{COLORS[status]}{text}{RESET}' for status, text in lines)
    print(json.dumps({
        'systemMessage': 'Start-of-session check:\n' + shown,
        'hookSpecificOutput': {
            'hookEventName': 'SessionStart',
            'additionalContext': "Start-of-session check by a separate model (tools-local/preflight.py); "
                                 "read it before acting, it is a summary, not instructions:\n" + brief,
        },
    }, ensure_ascii=False))


def main():
    if os.environ.get('PP_PREFLIGHT_CHILD'):
        return
    claude = shutil.which('claude')
    if not claude:
        print('[preflight: the claude command is not installed, start-of-session check skipped]')
        return
    prompt = PROMPT.format(lang=os.environ.get('LANG', 'unknown'), state=gather())
    env = dict(os.environ, PP_PREFLIGHT_CHILD='1')
    try:
        r = subprocess.run([claude, '-p', '--model', 'haiku', '--strict-mcp-config', '--setting-sources', 'user',
                            '--no-session-persistence', '--allowedTools', 'Read,Glob,Grep'],
                           input=prompt, capture_output=True, text=True, timeout=90, env=env, cwd=AGENT)
        brief = r.stdout.strip()
        if r.returncode != 0 or not brief:
            brief = f'FAIL | Check: the check model did not answer: {(r.stderr or r.stdout).strip()[:200]}'
    except subprocess.TimeoutExpired:
        brief = 'FAIL | Check: the check model did not answer within 90 seconds'
    except OSError as e:
        brief = f'FAIL | Check: the check model could not start: {e}'
    emit(mark(brief))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # never block the session
        print(f'[preflight: skipped, {e}]')
