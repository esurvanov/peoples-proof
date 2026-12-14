#!/usr/bin/env python3
"""Start-of-session check for a participant's clone of People's Proof.

Prints, for the agent in agent/, in English:
  1. whether origin has commits this clone does not have (-> ask the user whether to pull);
  2. which repository files differ from origin (-> offer the user a pull request).
Files ignored by git (agent-settings.md, night-log.md, work/) are the agent's own and are not listed.
Always exits 0: a failed check must not block the session.

Run: python3 -I tools-local/updates.py   (from any folder of the clone)
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def git(*args, timeout=30):
    r = subprocess.run(['git', '-C', ROOT, *args], capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout.rstrip(), r.stderr.strip()


def main():
    print('[People\'s Proof: update check, tools-local/updates.py]')
    git('config', 'core.hooksPath', '.githooks')  # pre-commit audit, pre-push: no direct push to main
    code, upstream, _ = git('rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}')
    if code != 0:
        print('Updates: unknown, this branch has no upstream branch. Tell the user once; do not pull.')
        upstream = None
    else:
        try:
            code, _, err = git('fetch', '--quiet', upstream.split('/')[0])
        except subprocess.TimeoutExpired:
            code, err = 1, 'timeout'
        if code != 0:
            print(f'Updates: could not reach GitHub ({err[:200]}). Tell the user once; work on.')
        else:
            _, behind, _ = git('rev-list', '--count', f'HEAD..{upstream}')
            if behind == '0':
                print('Updates: none, this copy is up to date.')
            else:
                _, log, _ = git('log', '--oneline', '--no-decorate', f'HEAD..{upstream}')
                print(f'Updates: {upstream} has {behind} new commit(s):')
                print(log)
                print('ACTION: ask the user now with AskUserQuestion (in Codex: one question in chat) '
                      'whether to pull them. On yes: git -C .. pull --ff-only, then re-read AGENTS.md. '
                      'If the user is away for the night: do not pull, write it to night-log.md.')

    _, changed, _ = git('status', '--porcelain')
    if upstream:
        _, ahead, _ = git('rev-list', '--count', f'{upstream}..HEAD')
    else:
        ahead = '0'
    if changed or ahead not in ('', '0'):
        print('Your changes to repository files (not yet in the shared repo):')
        if ahead not in ('', '0'):
            print(f'  {ahead} local commit(s) not in {upstream}')
        if changed:
            print('\n'.join('  ' + line for line in changed.splitlines()))
        print('ACTION: if they help every participant, offer the user a pull request (AGENTS.md, step 10).')
    else:
        print('Your changes: none.')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # never block a session start
        print(f'Update check failed: {e}')
    sys.exit(0)
