"""Validate compact ETL outputs without reading raw event data."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

if __package__:
    from pipeline.build_mvp_data import project_xy
else:
    from build_mvp_data import project_xy


RATE_FIELDS = {
    "rate",
    "winRate",
    "wilsonLow",
    "wilsonHigh",
    "presenceRate",
    "repeatAfterLossRate",
    "postEcoOpRate",
    "nonEcoOpRate",
    "baselineRate",
    "baselineWinRate",
}
HONEST_EVIDENCE = {
    "Placement Proxy (Deploy Pos)",
    "Cast Origin (Map Smoke)",
    "Cast Origin",
    "Buy-End Anchor",
}


def _read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def _walk(value: Any):
    if isinstance(value, dict):
        for key, child in value.items():
            yield key, child
            yield from _walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk(child)


def gate1_maps_match_snapshot(data_root: Path, snapshot_path: Path) -> tuple[bool, str]:
    index_path = data_root / "index.json"
    if not index_path.is_file() or not snapshot_path.is_file():
        return False, "index.json or API snapshot is missing"
    index = _read_json(index_path)
    snapshot = _read_json(snapshot_path)
    known_maps = set((snapshot.get("maps") or {}).keys())
    referenced = {
        entry.get("map")
        for team in index.get("teams") or []
        for entry in team.get("maps") or []
        if isinstance(entry, dict)
    }
    missing = sorted((str(m) for m in referenced if not isinstance(m, str) or not m or m not in known_maps))
    return not missing, f"unknown maps: {', '.join(missing)}" if missing else f"{len(referenced)} map references checked"


def gate2_finite_rates(data_root: Path) -> tuple[bool, str]:
    paths = [data_root / "index.json", data_root / "league_baselines.json"]
    paths.extend(sorted((data_root / "teams").glob("*.json")))
    failures: list[str] = []
    for path in paths:
        if not path.is_file():
            continue
        for key, value in _walk(_read_json(path)):
            if isinstance(value, float) and not math.isfinite(value):
                failures.append(f"{path.name}: non-finite {key}")
            if key in RATE_FIELDS and value is not None:
                if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
                    failures.append(f"{path.name}: {key} outside [0, 1]")
    return not failures, "; ".join(failures) if failures else "finite values and rate bounds checked"


def gate3_evidence_and_samples(data_root: Path) -> tuple[bool, str]:
    failures: list[str] = []
    for path in sorted((data_root / "teams").glob("*.json")):
        payload = _read_json(path)
        for map_data in (payload.get("maps") or {}).values():
            for side_name, side in (map_data.get("sides") or {}).items():
                for card in side.get("tellCards") or []:
                    sample_rounds = card.get("totalRounds") if card.get("tag") == "TELL-" else card.get("rounds")
                    if not sample_rounds or not card.get("matches"):
                        failures.append(f"{path.name}/{side_name}: Tell Card has an empty sample")
                    if card.get("evidence") not in HONEST_EVIDENCE:
                        failures.append(f"{path.name}/{side_name}: Tell Card has an unknown evidence label")
                for anchor in (side.get("operator") or {}).get("anchors") or []:
                    if not anchor.get("rounds") or not anchor.get("matches"):
                        failures.append(f"{path.name}/{side_name}: Op Anchor has an empty sample")
                    if anchor.get("evidence") != "Buy-End Anchor":
                        failures.append(f"{path.name}/{side_name}: Op Anchor evidence is not Buy-End Anchor")
    return not failures, "; ".join(failures) if failures else "Tell Cards and Op Anchors have samples and honest evidence"


def gate4_payload_sizes(data_root: Path) -> tuple[bool, str]:
    limits = {
        data_root / "index.json": 50 * 1024,
        data_root / "league_baselines.json": 150 * 1024,
    }
    limits.update({path: 350 * 1024 for path in (data_root / "teams").glob("*.json")})
    failures: list[str] = []
    for path, limit in limits.items():
        if not path.is_file():
            failures.append(f"{path.name}: missing")
        elif path.stat().st_size >= limit:
            failures.append(f"{path.name}: {path.stat().st_size} bytes is not below {limit}")
    return not failures, "; ".join(failures) if failures else f"{len(limits)} payload sizes are within limits"


def gate5_swapped_axis_projection() -> tuple[bool, str]:
    transform = {
        "xMultiplier": 1.2,
        "xScalarToAdd": 0.05,
        "yMultiplier": 0.8,
        "yScalarToAdd": 0.1,
    }
    x, y = 0.25, 0.75
    u, v = project_xy(x, y, transform)
    direct_u = round(x * transform["xMultiplier"] + transform["xScalarToAdd"], 4)
    direct_v = round(y * transform["yMultiplier"] + transform["yScalarToAdd"], 4)
    valid = 0 <= u <= 1 and 0 <= v <= 1 and (u, v) != (direct_u, direct_v)
    return valid, f"swapped projection produced ({u}, {v})"


def validate_outputs(data_root: Path, snapshot_path: Path) -> list[tuple[str, bool, str]]:
    gates = [
        ("Gate 1", gate1_maps_match_snapshot(data_root, snapshot_path)),
        ("Gate 2", gate2_finite_rates(data_root)),
        ("Gate 3", gate3_evidence_and_samples(data_root)),
        ("Gate 4", gate4_payload_sizes(data_root)),
        ("Gate 5", gate5_swapped_axis_projection()),
    ]
    return [(name, passed, detail) for name, (passed, detail) in gates]


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Vector9 ETL outputs")
    parser.add_argument("--data-root", type=Path, default=Path("web/public/data"))
    parser.add_argument("--snapshot", type=Path, default=Path("config/val_api_snapshot.json"))
    parser.add_argument("--grid-data-dir", type=Path, default=None)
    parser.add_argument("--limit-series", type=int, default=0, help="Run ETL first with this series limit")
    args = parser.parse_args()

    if args.limit_series < 0:
        parser.error("--limit-series must be non-negative")
    if args.limit_series:
        command = [sys.executable, "pipeline/build_mvp_data.py", "--limit-series", str(args.limit_series)]
        if args.grid_data_dir is not None:
            command.extend(("--data-dir", str(args.grid_data_dir)))
        completed = subprocess.run(command, check=False)
        if completed.returncode:
            print(f"ETL failed with exit code {completed.returncode}")
            return completed.returncode

    failed = False
    for name, passed, detail in validate_outputs(args.data_root, args.snapshot):
        print(f"{name}: {'PASS' if passed else 'FAIL'} — {detail}")
        failed |= not passed
    print("ETL VALIDATION FAILED" if failed else "ETL VALIDATION PASSED")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())