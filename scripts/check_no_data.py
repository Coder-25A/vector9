"""Vector9 Git Data-Compliance Guard.

Verifies that no raw GRID files, derived databases, or oversized files (>2 MB)
are staged or tracked in Git.

Usage:
    python scripts/check_no_data.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024  # 2 MB

BANNED_EXTS = {
    ".zst",
    ".jsonl",
    ".gz",
    ".parquet",
    ".sqlite",
    ".sqlite3",
    ".duckdb",
    ".wal",
    ".zip",
}

BANNED_ROOT_PREFIXES = (
    "stl-hackathon-2026-grid-starter/",
    "grid-data/",
    "raw_data/",
    "meta/",
    "val/",
    "lol/",
    "val-ability-supplements/",
    "data/",
    "tmp_spike/",
    "web/public/data/",
)

BANNED_BASENAMES = {
    "series.csv",
    "games.csv",
}


def git_paths(args: list[str]) -> list[str]:
    proc = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return []
    return [line.strip().replace("\\", "/") for line in proc.stdout.splitlines() if line.strip()]


def main() -> int:
    tracked = set(git_paths(["ls-files"]))
    staged = set(git_paths(["diff", "--cached", "--name-only"]))
    all_paths = sorted(tracked | staged)

    violations: list[str] = []
    for rel in all_paths:
        lower = rel.lower()
        p = Path(rel)

        if any(lower.startswith(pref) for pref in BANNED_ROOT_PREFIXES):
            violations.append(f"BANNED_PATH: {rel}")
            continue
        if p.name.lower() in BANNED_BASENAMES:
            violations.append(f"BANNED_FILE: {rel}")
            continue
        if p.suffix.lower() in BANNED_EXTS:
            violations.append(f"BANNED_EXT: {rel}")
            continue
        if p.exists() and p.is_file():
            size = p.stat().st_size
            if size > MAX_BYTES:
                violations.append(f"OVERSIZED ({size / (1024 * 1024):.2f} MB > 2 MB): {rel}")

    if violations:
        print("DATA COMPLIANCE CHECK FAILED:")
        for v in violations:
            print(f"  - {v}")
        return 1

    print(f"DATA COMPLIANCE CHECK PASSED ({len(all_paths)} tracked/staged files checked).")
    return 0


if __name__ == "__main__":
    sys.exit(main())