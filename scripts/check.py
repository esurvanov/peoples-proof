#!/usr/bin/env python3
"""Repo self-check: required files exist, every relative link and #anchor resolves.

Run: python3 scripts/check.py  (exit 1 on any problem)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ["README.md", "README.ru.md", "JOIN.md", "IDEAS.md", "ROADMAP.md"]
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def slug(heading: str) -> str:
    """GitHub-style anchor: lowercase, drop punctuation and emoji, spaces to dashes."""
    s = heading.strip().lower()
    s = "".join(ch for ch in s if ch.isalnum() or ch in " -_")
    return s.replace(" ", "-")


def anchors(path: Path) -> set:
    return {slug(m.group(1)) for m in re.finditer(r"^#+\s+(.*)$", path.read_text(), re.M)}


problems = []
for name in REQUIRED:
    if not (ROOT / name).is_file():
        problems.append(f"missing file: {name}")

for md in sorted(ROOT.glob("*.md")):
    for target in LINK.findall(md.read_text()):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        file_part, _, anchor = target.partition("#")
        dest = (md.parent / file_part) if file_part else md
        if not dest.is_file():
            problems.append(f"{md.name}: broken link -> {target}")
        elif anchor and anchor not in anchors(dest):
            problems.append(f"{md.name}: missing anchor -> {target}")

for p in problems:
    print("✗", p)
print("ok" if not problems else f"{len(problems)} problem(s)")
sys.exit(1 if problems else 0)
