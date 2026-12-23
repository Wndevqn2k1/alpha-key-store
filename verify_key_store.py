#!/usr/bin/env python3
"""Validate digest-named files and expiry|uuid payloads in a static key store."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


DIGEST_FILE_RE = re.compile(r"^(?P<digest>[0-9a-f]{64})\.txt$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_file(path: Path) -> str | None:
    match = DIGEST_FILE_RE.fullmatch(path.name)
    if not match:
        return None

    raw = path.read_text(encoding="utf-8")
    payload = raw.strip()
    if "|" in payload:
        expiry, uuid = payload.split("|", 1)
    else:
        expiry, uuid = payload, ""

    if expiry != "NOEXP" and not DATE_RE.fullmatch(expiry):
        raise ValueError(f"{path.name}: expiry must be NOEXP or YYYY-MM-DD")
    if "|" in payload and (not uuid or any(ord(ch) < 0x20 for ch in uuid)):
        raise ValueError(f"{path.name}: uuid is empty or contains a control character")
    if "|" in payload and "|" in uuid:
        raise ValueError(f"{path.name}: payload has more than two fields")
    if payload.startswith("<"):
        raise ValueError(f"{path.name}: HTML/error response was stored instead of a key payload")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path("."))
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 2

    files = sorted(root.glob("*.txt"))
    checked = 0
    for path in files:
        if not DIGEST_FILE_RE.fullmatch(path.name):
            continue
        try:
            payload = validate_file(path)
        except (OSError, UnicodeError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        checked += 1
        print(f"OK {path.name} {payload}")

    if checked == 0:
        print(f"error: no digest-named .txt files found in {root}", file=sys.stderr)
        return 1
    print(f"checked={checked}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
