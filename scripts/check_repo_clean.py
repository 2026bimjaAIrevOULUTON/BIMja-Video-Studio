#!/usr/bin/env python3
"""Fail if any tracked or staged file mentions a protected term.

Protected terms (client names, NDA project codes) live OUTSIDE the repository, in the
file named by BVS_DENYLIST or in ~/.bvs-denylist, one term per line. Run before every
push:  python3 scripts/check_repo_clean.py
Matches are reported by file and line only; the term itself is never printed.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def terms() -> list[str]:
    paths = [Path(os.environ["BVS_DENYLIST"])] if os.environ.get("BVS_DENYLIST") else []
    paths.append(Path.home() / ".bvs-denylist")
    out: list[str] = []
    for p in paths:
        if p.is_file():
            for line in p.read_text(encoding="utf-8").splitlines():
                line = line.split("#", 1)[0].strip()
                if line:
                    out.append(line.lower())
    return out


def files() -> list[Path]:
    listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                            capture_output=True, check=True).stdout.split(b"\0")
    return [ROOT / f.decode() for f in listed if f]


def main() -> int:
    protected = terms()
    if not protected:
        print("No deny list found (set BVS_DENYLIST or create ~/.bvs-denylist); nothing checked.")
        return 0
    hits = 0
    for f in files():
        if not f.is_file():
            continue
        name = str(f.relative_to(ROOT)).lower()
        if any(t in name for t in protected):
            print(f"{f.relative_to(ROOT)}: file name matches a protected term")
            hits += 1
        try:
            text = f.read_text(encoding="utf-8").lower()
        except (UnicodeDecodeError, OSError):
            data = f.read_bytes().lower()
            if any(t.encode() in data for t in protected):
                print(f"{f.relative_to(ROOT)}: binary content matches a protected term")
                hits += 1
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if any(t in line for t in protected):
                print(f"{f.relative_to(ROOT)}:{n}: matches a protected term")
                hits += 1
    print(f"{hits} match(es) across {len(protected)} protected term(s)." if hits else "Clean.")
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
