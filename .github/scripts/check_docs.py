#!/usr/bin/env python3
"""Docs check for BoyTwigg AI portfolio repos.

Fails if any markdown file:
  1. links to a local file or image that doesn't exist
  2. contains an em-dash

Run locally from the repo root:  python3 .github/scripts/check_docs.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SKIP_DIRS = {".git", "node_modules"}
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HTML_REF = re.compile(r"""(?:src|href)=["']([^"']+)["']""")
EXTERNAL = ("http://", "https://", "mailto:", "#", "tel:")

problems = []

for md in sorted(ROOT.rglob("*.md")):
    if any(part in SKIP_DIRS for part in md.relative_to(ROOT).parts):
        continue
    rel = md.relative_to(ROOT)
    in_fence = False
    for n, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if "—" in line:
            problems.append(f"{rel}:{n}: em-dash found")
        if in_fence:
            continue
        for target in LINK.findall(line) + HTML_REF.findall(line):
            if target.startswith(EXTERNAL):
                continue
            path = target.split("#", 1)[0]
            if not path:
                continue
            if not (md.parent / path).exists():
                problems.append(f"{rel}:{n}: broken link -> {target}")

if problems:
    print("Docs check failed:\n")
    print("\n".join(problems))
    sys.exit(1)

print("Docs check passed.")
