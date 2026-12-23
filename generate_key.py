#!/usr/bin/env python3
"""Generate one digest-named static key file for the current client format."""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def normalize_key(value: str) -> str:
    """Match the client path: use the part before '|', remove whitespace, uppercase."""

    key = value.split("|", 1)[0]
    key = re.sub(r"\s+", "", key)
    key = key.upper()
    if not key:
        raise ValueError("key is empty after client normalization")
    if any(ord(ch) < 0x20 for ch in key):
        raise ValueError("key contains a control character")
    return key


def normalize_uuid(value: str) -> str:
    """Match the comparison path used by the client for the UUID field."""

    uuid = re.sub(r"\s+", "", value).upper()
    if not uuid:
        raise ValueError("uuid must be non-empty; use IOS_PLAYER for an unbound entry")
    if "|" in uuid or any(ord(ch) < 0x20 for ch in uuid):
        raise ValueError("uuid must not contain '|' or control characters")
    return uuid


def validate_expiry(value: str) -> str:
    if value == "NOEXP":
        return value
    if not DATE_RE.fullmatch(value):
        raise ValueError("expiry must be NOEXP or YYYY-MM-DD")
    return value


def build_entry(key: str, expiry: str, uuid: str) -> tuple[str, str, str]:
    normalized = normalize_key(key)
    expiry = validate_expiry(expiry)
    uuid = normalize_uuid(uuid)
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    if not HEX64_RE.fullmatch(digest):  # defensive boundary check
        raise AssertionError("unexpected SHA-256 digest format")
    return normalized, digest, f"{expiry}|{uuid}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", help="key as entered by the client; an optional '|uuid' suffix is ignored")
    parser.add_argument("--expiry", default="NOEXP", help="NOEXP or YYYY-MM-DD (default: NOEXP)")
    parser.add_argument(
        "--uuid",
        default="IOS_PLAYER",
        help="UUID field; IOS_PLAYER keeps the entry unbound (default: IOS_PLAYER)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("."),
        help="directory in which to write <sha256>.txt (default: current directory)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        normalized, digest, payload = build_entry(args.key, args.expiry, args.uuid)
    except (ValueError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{digest}.txt"

    # No newline is added: the client trims surrounding whitespace, but keeping
    # the static payload exact makes curl/runtime comparisons unambiguous.
    with output_path.open("w", encoding="utf-8", newline="") as stream:
        stream.write(payload)

    print(f"normalized_key={normalized}")
    print(f"sha256={digest}")
    print(f"payload={payload}")
    print(f"path={output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
