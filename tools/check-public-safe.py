#!/usr/bin/env python3
"""check-public-safe.py — 公開前掃一次「不該在公開 repo 裡的東西」

Why this exists (2026-08-22)
----------------------------
A commit that documented a new step in ``audit-existing-project`` shipped two lines
naming (a) a client project and (b) the maintainer's private knowledge vault — in a
**public** repo whose own ADR-003 says "never write the source repo name".

It was caught by a human who happened to think of it, seconds before ``git push``.
Nothing in this repo was checking. That is the whole reason for this file.

The slot, not the value (ADR-003)
---------------------------------
Client names cannot live in this file: **writing them into a public deny-list
publishes them.** So the personal deny-list comes from outside the repo:

    SPEC_SONAR_DENY="clientA,clientB,my-private-vault"   # env var, or
    ./.private-names                                     # one term per line, gitignored

With no personal list configured, the structural checks below still run, and the
tool says so out loud — a missing list is a **degraded** run, not a clean one.

Usage
-----
    python tools/check-public-safe.py            # scan tracked-ish text files
    python tools/check-public-safe.py --selftest # prove it goes red

Exit: 0 clean · 1 hits found · 2 usage error
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

# A checker that crashes while printing its own report is worse than no checker.
# Windows zh-TW consoles default to cp950, which has no mapping for U+2B1C (⬜) —
# the first real run of this file died on its own output. Force UTF-8, degrade gracefully.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # py3.7+
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parent.parent

# Structural patterns need no configuration — they are never legitimate in a public repo.
STRUCTURAL = [
    (re.compile(r"[A-Za-z]:\\Users\\[^\s\"'`)\]]+"), "local Windows home path"),
    (re.compile(r"/(?:home|Users)/(?!<)[A-Za-z0-9._-]+/[^\s\"'`)\]]+"), "local POSIX home path"),
    (re.compile(r"\b(?:sk|ghp|gho|github_pat|xox[baprs])[-_][A-Za-z0-9_-]{16,}"), "token-shaped string"),
]

SCAN_EXT = {".md", ".py", ".sh", ".ps1", ".json", ".yml", ".yaml", ".txt"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "dist"}

# Deliberately allowed: the maintainer's own public brand links.
ALLOW_SUBSTRINGS = ("coffeeshooters.com",)

# Per-line escape hatch. A bare marker is NOT enough — you must state why,
# so the next reader can judge it instead of trusting it. Same shape as the
# GREENLIGHT-OK convention: an honest, stated limit is the correct answer.
ALLOW_MARKER = re.compile(r"public-safe-ok:\s*\S")


def load_deny() -> tuple[list[str], str]:
    """Personal deny-list from outside the repo. Returns (terms, where-from)."""
    env = os.environ.get("SPEC_SONAR_DENY", "").strip()
    if env:
        return [t.strip() for t in env.split(",") if t.strip()], "$SPEC_SONAR_DENY"
    f = ROOT / ".private-names"
    if f.exists():
        terms = [ln.strip() for ln in f.read_text(encoding="utf-8").splitlines()
                 if ln.strip() and not ln.startswith("#")]
        return terms, str(f.name)
    return [], ""


def scan_text(text: str, deny: list[str]) -> list[tuple[int, str, str]]:
    """Return [(line_no, reason, excerpt)]. Pure — this is what --selftest exercises."""
    hits: list[tuple[int, str, str]] = []
    for i, line in enumerate(text.splitlines(), 1):
        if any(a in line for a in ALLOW_SUBSTRINGS) or ALLOW_MARKER.search(line):
            continue
        for term in deny:
            if term and term in line:
                hits.append((i, f"private name '{term}'", line.strip()[:90]))
        for rx, why in STRUCTURAL:
            m = rx.search(line)
            if m:
                hits.append((i, why, m.group(0)[:90]))
    return hits


def walk() -> tuple[list[Path], str]:
    """Files that are actually published = files git tracks.

    Scanning the whole working tree instead would flag scratch notes that were
    never going anywhere — noise that trains people to ignore the tool.
    Falls back to a filesystem walk (and says so) when git is unavailable.
    """
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                             text=True, check=True)
        files = [ROOT / line for line in out.stdout.splitlines() if line.strip()]
        files = [f for f in files if f.suffix.lower() in SCAN_EXT and f.is_file()]
        return sorted(files), "git-tracked"
    except (OSError, subprocess.CalledProcessError):
        files = [p for p in ROOT.rglob("*")
                 if p.is_file() and p.suffix.lower() in SCAN_EXT
                 and not any(part in SKIP_DIRS for part in p.parts)]
        return sorted(files), "filesystem walk (git unavailable - untracked scratch files included)"


def selftest() -> int:
    cases = [
        ("R1 start-red: a private name must be caught (this is the 2026-08-22 near-miss)",
         "see the acmevault checklist", ["acmevault"], 1),
        ("R2 start-red: a Windows home path must be caught (it hands out your directory layout)",
         r"run C:\Users\someone\Desktop\thing", [], 1),  # public-safe-ok: selftest fixture, must stay verbatim
        ("R3 start-red: same for POSIX home paths",
         "cat /home/someone/secrets/notes.md", [], 1),  # public-safe-ok: selftest fixture, must stay verbatim
        ("R4 start-red: token-shaped string",
         "export T=ghp_abcdefghijklmnopqrstuvwxyz01", [], 1),  # public-safe-ok: selftest fixture, must stay verbatim
        ("G1 no false positive on ordinary prose when no deny-list is set",
         "this is a normal sentence about audits", [], 0),
        ("G2 no false positive on the deliberately allowed brand link",
         "read more at https://coffeeshooters.com/content", [], 0),
        ("G3 no false positive on placeholder paths (docs legitimately write <you>)",
         "clone https://github.com/<you>/spec-sonar", [], 0),
        ("G4 an escape hatch WITH a stated reason is honoured",
         r"C:\Users\someone\x  # public-safe-ok: selftest fixture", [], 0),
        ("R5 start-red: a bare marker with no reason is NOT honoured",
         r"C:\Users\someone\x  # public-safe-ok:", [], 1),
    ]
    ok = bad = 0
    for name, text, deny, want in cases:
        got = len(scan_text(text, deny))
        if got == want:
            ok += 1
            print(f"  [ok] {name}")
        else:
            bad += 1
            print(f"  [FAIL] {name}\n         expected {want} hit(s), got {got}")
            if want and not got:
                print("         ^ start-red case. Not going red means this tool is a fake green light.")
    print(f"\n  {ok} passed / {bad} failed")
    if bad:
        print("  Fix it before trusting any green light from this script.")
        return 1
    print("  selftest passed (5 start-red cases)")
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        print("check-public-safe selftest\n")
        return selftest()

    deny, source = load_deny()
    files, how = walk()
    print(f"pre-publish scan - {ROOT}")
    print(f"  {len(files)} files ({how}) | {len(STRUCTURAL)} structural patterns")
    if deny:
        print(f"  personal deny-list: {len(deny)} term(s) from {source}\n")
    else:
        print("  [ ] personal deny-list: NOT CONFIGURED - structural checks only.")
        print("      That is a degraded run, not a clean one. Configure with")
        print("      SPEC_SONAR_DENY='nameA,nameB' or a .private-names file (gitignored).\n")

    total = 0
    for f in files:
        try:
            hits = scan_text(f.read_text(encoding="utf-8", errors="replace"), deny)
        except OSError:
            continue
        for line_no, why, excerpt in hits:
            total += 1
            print(f"  {f.relative_to(ROOT)}:{line_no}  {why}  {excerpt}")

    print()
    if total:
        print(f"FAIL: {total} thing(s) that should not be in a public repo. Fix before push.")
        return 1
    if not deny:
        print("Structural checks passed, but NO personal deny-list was configured")
        print("=> this is not a full green light.")
        return 0
    print("OK: clean.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
