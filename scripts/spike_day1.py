"""Vector9 Day-1 Technical Spike.

Usage:
    python scripts/spike_day1.py --limit-series 5
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import urllib.request
from collections import Counter
from pathlib import Path

try:
    from compression import zstd  # Python 3.14+ built-in

    def open_zst(path: Path):
        return zstd.open(path, "rt", encoding="utf-8")
except ImportError:
    import zstandard  # Python 3.11-3.13 fallback

    def open_zst(path: Path):
        return zstandard.open(path, "rt", encoding="utf-8")


def fetch_val_maps() -> dict[str, dict]:
    req = urllib.request.Request(
        "https://valorant-api.com/v1/maps",
        headers={"User-Agent": "Vector9-Hackathon-Spike/1.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))["data"]
    out: dict[str, dict] = {}
    for m in data:
        name = (m.get("displayName") or "").lower()
        if name and m.get("xMultiplier") is not None and m.get("displayIcon"):
            out[name] = m
    return out


def nearest_callout(x: float, y: float, callouts: list[dict]) -> str:
    best_name, best_d = "Unknown", float("inf")
    for c in callouts or []:
        loc = c.get("location") or {}
        if "x" in loc and "y" in loc:
            d = math.hypot(x - loc["x"], y - loc["y"])
            if d < best_d:
                best_d = d
                best_name = f"{c.get('superRegionName', '')} {c.get('regionName', '')}".strip()
    return best_name


def project_xy(x: float, y: float, m: dict) -> tuple[float, float]:
    u = y * m["xMultiplier"] + m["xScalarToAdd"]
    v = x * m["yMultiplier"] + m["yScalarToAdd"]
    return u, v


def main() -> None:
    parser = argparse.ArgumentParser(description="Vector9 Day-1 GRID Data Spike")
    parser.add_argument("--data-dir", default=os.environ.get("STL_DATA_DIR", "../stl-hackathon-2026-grid-starter"))
    parser.add_argument("--limit-series", type=int, default=5)
    args = parser.parse_args()

    data_dir = Path(args.data_dir).resolve()
    meta_dir = data_dir / "meta"
    val_dir = data_dir / "val"
    sup_dir = data_dir / "val-ability-supplements"

    if not meta_dir.exists():
        raise SystemExit(f"ERROR: meta/ not found at {meta_dir}")

    # 1. Inspect meta/games.csv and meta/teams.csv
    with open(meta_dir / "games.csv", encoding="utf-8") as f:
        val_games = [r for r in csv.DictReader(f) if r.get("title") == "val"]
    valid_games = [g for g in val_games if str(g.get("session_valid", "")).lower() == "true"]
    valid_series_ids = {g["series_id"] for g in valid_games}
    all_series_ids = {g["series_id"] for g in val_games}
    maps_in_data = Counter(g["map"].lower() for g in valid_games if g.get("map"))

    c9_games = [
        g for g in valid_games
        if "cloud9" in (g.get("team1_name", "") + " " + g.get("team2_name", "")).lower()
    ]
    c9_series_ids = list(dict.fromkeys(g["series_id"] for g in c9_games))

    # Pick up to limit-series preferring Cloud9 / Cloud9 GC series with supplements
    selected: list[str] = []
    for sid in c9_series_ids + list(valid_series_ids):
        if sid in selected:
            continue
        if (val_dir / f"events_{sid}_grid.jsonl.zst").exists() and (sup_dir / f"{sid}.jsonl.zst").exists():
            selected.append(sid)
        if len(selected) >= args.limit_series:
            break

    print("=== VECTOR9 DAY-1 SPIKE REPORT ===")
    print(f"Data dir: {data_dir}")
    print(f"meta/games.csv VAL rows: {len(val_games)} total | {len(valid_games)} valid-session games")
    print(f"Unique VAL series in games.csv: {len(all_series_ids)} total | {len(valid_series_ids)} valid")
    print(f"Cloud9 / Cloud9 GC valid games: {len(c9_games)} across {len(c9_series_ids)} series")
    print(f"Maps in valid data ({len(maps_in_data)}): {dict(maps_in_data.most_common())}")
    print(f"Inspecting {len(selected)} series: {selected}\n")

    # 2. Stream selected series & ability supplements
    event_counts: Counter[str] = Counter()
    sup_quality: Counter[str] = Counter()
    sup_in_grid: Counter[bool] = Counter()
    sup_dt_buckets: Counter[str] = Counter()
    sample_freeze_player_keys: set[str] = set()
    sample_kill_weapon_keys: set[str] = set()
    plant_has_actor_pos = 0
    plant_missing_actor_pos = 0
    op_freeze_holds = 0
    op_eligible_rounds = 0
    joined_casts = 0
    total_grid_ability_events = 0

    # Collect casts for visual minimap projection on the first map we see
    preview_map_name: str | None = None
    preview_points: list[dict] = []

    for sid in selected:
        # Index supplement by grid_event_id
        sup_by_id: dict[str, dict] = {}
        with open_zst(sup_dir / f"{sid}.jsonl.zst") as sf:
            for line in sf:
                row = json.loads(line)
                sup_quality[str(row.get("quality"))] += 1
                sup_in_grid[bool(row.get("in_grid"))] += 1
                fb, fa = row.get("frame_before"), row.get("frame_after")
                if fb and fa and fb.get("offset_ms") is not None and fa.get("offset_ms") is not None:
                    dt = fa["offset_ms"] - fb["offset_ms"]
                    sup_dt_buckets["~1Hz (>=700ms)" if dt >= 700 else "~5Hz (<700ms)"] += 1
                gid = row.get("grid_event_id")
                if gid:
                    sup_by_id[gid] = row

        current_map: str | None = None
        with open_zst(val_dir / f"events_{sid}_grid.jsonl.zst") as gf:
            for line in gf:
                env = json.loads(line)
                for ev in env.get("events", []):
                    etype = ev.get("type", "")
                    event_counts[etype] += 1

                    # Track map name from full states
                    ss = ev.get("seriesState") or {}
                    games = ss.get("games") or []
                    if games:
                        mname = ((games[-1].get("map") or {}).get("name") or "").lower()
                        if mname:
                            current_map = mname

                    if etype == "round-ended-freezetime" and games:
                        for team in games[-1].get("teams") or []:
                            for pl in team.get("players") or []:
                                if not sample_freeze_player_keys:
                                    sample_freeze_player_keys.update(pl.keys())
                                inv = pl.get("inventory") or {}
                                items = inv.get("items") if isinstance(inv, dict) else inv
                                item_names = {
                                    (it.get("id") or it.get("name") or "").lower()
                                    for it in (items or [])
                                    if isinstance(it, dict)
                                }
                                money = pl.get("money") or 0
                                loadout = pl.get("loadoutValue") or 0
                                if "operator" in item_names:
                                    op_freeze_holds += 1
                                    op_eligible_rounds += 1
                                elif (money + loadout) >= 4700:
                                    op_eligible_rounds += 1

                    elif etype == "player-completed-plantBomb":
                        pos = ((ev.get("actor") or {}).get("state") or {}).get("game", {}).get("position")
                        if not pos:
                            pos = ((ev.get("actor") or {}).get("state") or {}).get("position")
                        if pos:
                            plant_has_actor_pos += 1
                        else:
                            plant_missing_actor_pos += 1

                    elif etype == "player-killed-player":
                        sd = ((ev.get("actor") or {}).get("stateDelta") or {}).get("round") or {}
                        wk = sd.get("weaponKills") or {}
                        if isinstance(wk, dict):
                            sample_kill_weapon_keys.update(wk.keys())

                    elif etype == "player-used-ability":
                        total_grid_ability_events += 1
                        sup = sup_by_id.get(ev.get("id", ""))
                        if sup:
                            joined_casts += 1
                            pos = None
                            q = sup.get("quality")
                            if q in ("ok", "missing_after") and sup.get("interpolated"):
                                pos = sup["interpolated"].get("position")
                            elif q == "gap_exceeded":
                                cands = [f for f in (sup.get("frame_before"), sup.get("frame_after")) if f and f.get("position")]
                                if cands:
                                    best = min(cands, key=lambda f: abs(f.get("offset_ms", 999999)))
                                    pos = best["position"]
                            if pos and current_map:
                                if preview_map_name is None:
                                    preview_map_name = current_map
                                if current_map == preview_map_name and len(preview_points) < 30:
                                    preview_points.append({
                                        "ability": sup.get("ability") or "unknown",
                                        "x": pos["x"],
                                        "y": pos["y"],
                                        "z": pos.get("z", 0),
                                        "quality": q,
                                    })

    print("Top 15 GRID event types:")
    for k, v in event_counts.most_common(15):
        print(f"  {k}: {v}")

    print(f"\nFreeze-end player keys: {sorted(sample_freeze_player_keys)}")
    print(f"Sample kill weaponKills keys: {sorted(sample_kill_weapon_keys)[:15]}")
    print(f"Operator freeze holds: {op_freeze_holds} | Op-eligible player-rounds (money+loadout>=4700): {op_eligible_rounds}")
    print(f"plantBomb actor.position present: {plant_has_actor_pos} | missing (needs seriesState fallback): {plant_missing_actor_pos}")
    print(f"Ability supplement quality: {dict(sup_quality)}")
    print(f"Ability supplement in_grid: {dict(sup_in_grid)}")
    print(f"Ability sample rate buckets: {dict(sup_dt_buckets)}")
    join_pct = (100.0 * joined_casts / total_grid_ability_events) if total_grid_ability_events else 0.0
    print(f"Ability join rate: {joined_casts}/{total_grid_ability_events} ({join_pct:.1f}%)")

    # 3. Project 30 real casts onto official valorant-api.com minimap & save HTML preview
    val_maps = fetch_val_maps()
    print(f"\nvalorant-api.com maps matched: {sorted(set(maps_in_data) & set(val_maps))}")
    missing_maps = sorted(set(maps_in_data) - set(val_maps))
    if missing_maps:
        print(f"WARNING — maps in GRID not matched in valorant-api.com: {missing_maps}")

    if preview_map_name and preview_map_name in val_maps and preview_points:
        m = val_maps[preview_map_name]
        in_bounds = 0
        dots_html = []
        for i, p in enumerate(preview_points, 1):
            u, v = project_xy(p["x"], p["y"], m)
            ok = 0.0 <= u <= 1.0 and 0.0 <= v <= 1.0
            if ok:
                in_bounds += 1
            callout = nearest_callout(p["x"], p["y"], m.get("callouts") or [])
            px, py = u * 1024, v * 1024
            dots_html.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="#00e5ff" stroke="#0b1220" stroke-width="2">'
                f'<title>#{i} {p["ability"]} | {callout} | z={p["z"]:.0f} ({p["quality"]})</title></circle>'
            )
            if i <= 5:
                print(f"  Cast #{i}: {p['ability']} -> u={u:.3f}, v={v:.3f} (in_bounds={ok}) | nearest={callout} | z={p['z']:.0f}")

        print(f"\nProjection in-bounds on {preview_map_name.title()}: {in_bounds}/{len(preview_points)} ({100*in_bounds/len(preview_points):.1f}%)")

        out_dir = Path("tmp_spike")
        out_dir.mkdir(exist_ok=True)
        html_path = out_dir / "spike_preview.html"
        html = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Vector9 Day-1 Spike — {preview_map_name.title()}</title>
<style>body{{background:#0b1220;color:#e5eefc;font-family:system-ui;text-align:center;margin:20px}}
svg{{width:min(90vw,720px);height:auto;border:1px solid #2b3b55;border-radius:12px;background:#070c16}}</style></head>
<body><h2>Vector9 Day-1 Projection Proof — {preview_map_name.title()} ({in_bounds}/{len(preview_points)} in bounds)</h2>
<p>Hover any cyan dot to see ability name, nearest callout, and 3D Z height.</p>
<svg viewBox="0 0 1024 1024">
  <image href="{m['displayIcon']}" x="0" y="0" width="1024" height="1024" />
  {''.join(dots_html)}
</svg></body></html>"""
        html_path.write_text(html, encoding="utf-8")
        print(f"Preview written: {html_path}")


if __name__ == "__main__":
    main()