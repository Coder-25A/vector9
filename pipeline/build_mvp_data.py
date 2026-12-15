"""Vector9 Curated Streaming ETL & MVP Aggregate Exporter.

Reads official GRID data from STL_DATA_DIR (sibling repo, never committed),
streams .jsonl.zst feeds without decompressing to disk, computes callout-level
utility setups, Linked Setup Co-Occurrence (Sentinel trap <-> Operator hold),
Stubborn vs. Reactive adaptation, and Operator/Odin profiles, and writes
compact non-reconstructable aggregate JSON into web/public/data/ (git-ignored).

Usage:
    python pipeline/build_mvp_data.py --limit-series 10
    python pipeline/build_mvp_data.py --top-teams 10
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics
import time
from collections import Counter, defaultdict, deque
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from compression import zstd  # Python 3.14+

    def open_zst(path: Path):
        return zstd.open(path, "rt", encoding="utf-8")
except ImportError:
    import zstandard  # Python 3.11-3.13 fallback

    def open_zst(path: Path):
        return zstandard.open(path, "rt", encoding="utf-8")

try:
    import orjson
except ImportError:
    orjson = None


def json_loads(data: str | bytes) -> Any:
    if orjson is not None:
        return orjson.loads(data)
    return json.loads(data)


def json_dumps(data: object, *, indent: bool = False) -> bytes:
    if orjson is not None:
        options = orjson.OPT_INDENT_2 if indent else 0
        return orjson.dumps(data, option=options)
    return json.dumps(data, separators=None if indent else (",", ":"), indent=2 if indent else None).encode("utf-8")


SENTINEL_PLACEABLES = {
    "trapwire",
    "spycam",
    "turret",
    "alarmbot",
    "trademark",
    "rendezvous",
    "shear",
    "arc-rose",
    "sonic-sensor",
    "interceptor",
    "crosscut",
    "barrier-orb",
}

MAP_PLACED_SMOKES = {
    "dark-cover",
    "sky-smoke",
    "ruse",
    "nebula",
    "nebula-dissipate",
    "stars",
}

SENTINEL_AGENTS = {"chamber", "cypher", "deadlock", "killjoy", "sage", "veto", "vyse"}

# Known GRID series with merged maps (val-ability-supplements/README.md)
MERGED_MAP_SERIES = {"2890334", "2890361"}

FLOOR_REF_PERCENTILE = 0.10
FLOOR_MID_DZ = 150.0
FLOOR_HIGH_DZ = 450.0


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 0.0
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return max(0.0, round(center - margin, 4)), min(1.0, round(center + margin, 4))


def map_floor_z(zs: Any) -> float:
    values = sorted(float(z) for z in zs if math.isfinite(float(z)))
    if not values:
        return 0.0
    index = max(0, math.ceil(FLOOR_REF_PERCENTILE * len(values)) - 1)
    return round(values[index], 1)


def median_z(zs: Any) -> float:
    values = [float(z) for z in zs if math.isfinite(float(z))]
    return round(statistics.median(values), 1) if values else 0.0


def floor_layer(z: float, floor_z: float) -> str:
    height = z - floor_z
    if height < FLOOR_MID_DZ:
        return "Ground"
    if height < FLOOR_HIGH_DZ:
        return "Mid"
    return "High"


def confidence_label(n: int, matches: int) -> str:
    if n >= 15 and matches >= 3:
        return "High"
    if n >= 8 and matches >= 2:
        return "Medium"
    return "Low"


def evidence_kind(ability: str) -> str:
    ab = ability.lower()
    if ab in SENTINEL_PLACEABLES:
        return "Placement Proxy (Deploy Pos)"
    if ab in MAP_PLACED_SMOKES:
        return "Cast Origin (Map Smoke)"
    return "Cast Origin"


def circuit_for_team(events: str, team_name: str = "") -> str | None:
    text = f"{events} {team_name}".lower().replace("_", " ").replace("-", " ")
    if "game changers" in text or "gamechangers" in text or "vct gc" in text:
        return "game_changers"
    if "vct americas" in text or "americas league" in text:
        return "vct_americas"
    return None


def card_classification(
    *,
    rounds: int,
    total_rounds: int,
    matches: int,
    wilson_low: float,
    wilson_high: float,
    baseline_rate: float | None,
    baseline_rounds: int,
    agent_played: bool,
    round_matches: int | None = None,
) -> str:
    if (
        rounds >= 5 and (round_matches if round_matches is not None else matches) >= 3
        and baseline_rounds >= 20 and baseline_rate is not None and wilson_low > baseline_rate
    ):
        return "TELL+"
    if (
        total_rounds >= 5 and matches >= 3 and agent_played and baseline_rate is not None
        and baseline_rounds >= 20 and baseline_rate >= 0.20 and wilson_high < baseline_rate
    ):
        return "TELL-"
    return "Top Observed Habit"


def _load_series_supplements(task: tuple[str, str, str]) -> tuple[str, dict[str, dict] | None]:
    sid, grid_path, supplement_path = task
    if not Path(grid_path).is_file():
        return sid, None
    sup_by_id: dict[str, dict] = {}
    path = Path(supplement_path)
    if path.is_file():
        with open_zst(path) as source:
            for line in source:
                row = json_loads(line)
                event_id = row.get("grid_event_id")
                if event_id:
                    sup_by_id[event_id] = row
    return sid, sup_by_id


def iter_series_supplements(series_list: list[str], val_dir: Path, sup_dir: Path, workers: int):
    tasks = (
        (sid, str(val_dir / f"events_{sid}_grid.jsonl.zst"), str(sup_dir / f"{sid}.jsonl.zst"))
        for sid in series_list
    )
    if workers <= 1:
        for task in tasks:
            yield _load_series_supplements(task)
        return

    with ProcessPoolExecutor(max_workers=workers) as executor:
        pending = deque()
        for task in tasks:
            pending.append(executor.submit(_load_series_supplements, task))
            if len(pending) >= workers * 2:
                yield pending.popleft().result()
        while pending:
            yield pending.popleft().result()


def leave_one_out_baseline(
    baseline_records: dict[tuple[str, str, str], dict],
    circuits: dict[str, str | None],
    target_team: str,
    map_name: str,
    side: str,
) -> dict:
    circuit = circuits.get(target_team)
    if circuit is None:
        return {"rounds": 0, "matches": 0, "setups": {}}
    rounds = 0
    matches: set[str] = set()
    setups: dict[tuple[str, str, str], dict] = defaultdict(lambda: {"rounds": 0, "wins": 0})
    for (team_id, record_map, record_side), record in baseline_records.items():
        if team_id == target_team or record_map != map_name or record_side != side or circuits.get(team_id) != circuit:
            continue
        rounds += record["rounds"]
        matches.update(record["series"])
        for key, counts in record["setups"].items():
            setups[key]["rounds"] += counts["rounds"]
            setups[key]["wins"] += counts["wins"]
    return {
        "rounds": rounds,
        "matches": len(matches),
        "setups": {
            key: {
                "rate": counts["rounds"] / rounds if rounds else 0.0,
                "winRate": counts["wins"] / counts["rounds"] if counts["rounds"] else None,
                "rounds": rounds,
                "matches": len(matches),
            }
            for key, counts in setups.items()
        },
    }


def aggregate_league_baselines(
    baseline_records: dict[tuple[str, str, str], dict],
    circuits: dict[str, str | None],
) -> dict:
    result: dict[str, dict] = {"vct_americas": {}, "game_changers": {}}
    circuit_names = {"vct_americas": "VCT Americas", "game_changers": "Game Changers"}
    for circuit in result:
        buckets: dict[tuple[str, str], dict] = defaultdict(
            lambda: {"rounds": 0, "teams": set(), "matches": set(), "setups": defaultdict(lambda: {"rounds": 0, "wins": 0})}
        )
        for (team_id, map_name, side), record in baseline_records.items():
            if circuits.get(team_id) != circuit:
                continue
            bucket = buckets[(map_name, side)]
            bucket["rounds"] += record["rounds"]
            bucket["teams"].add(team_id)
            bucket["matches"].update(record["series"])
            for key, counts in record["setups"].items():
                bucket["setups"][key]["rounds"] += counts["rounds"]
                bucket["setups"][key]["wins"] += counts["wins"]
        for (map_name, side), bucket in buckets.items():
            top_setups = []
            for (agent, ability, callout), counts in sorted(
                bucket["setups"].items(), key=lambda entry: entry[1]["rounds"], reverse=True
            )[:12]:
                top_setups.append({
                    "agent": agent,
                    "ability": ability,
                    "callout": callout,
                    "rounds": counts["rounds"],
                    "rate": round(counts["rounds"] / bucket["rounds"], 4) if bucket["rounds"] else 0.0,
                    "winRate": round(counts["wins"] / counts["rounds"], 4) if counts["rounds"] else None,
                })
            result[circuit].setdefault(map_name, {})[side] = {
                "rounds": bucket["rounds"],
                "teams": len(bucket["teams"]),
                "matches": len(bucket["matches"]),
                "setups": top_setups,
            }
    return {"circuits": result, "circuitNames": circuit_names}


def parse_iso_ms(ts: str | None) -> float | None:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return dt.timestamp() * 1000.0
    except ValueError:
        return None


def project_xy(x: float, y: float, m: dict) -> tuple[float, float]:
    u = y * m["xMultiplier"] + m["xScalarToAdd"]
    v = x * m["yMultiplier"] + m["yScalarToAdd"]
    return round(u, 4), round(v, 4)


def nearest_callout(x: float, y: float, callouts: list[dict]) -> str:
    best_name, best_d = "Unknown", float("inf")
    for c in callouts:
        loc = c.get("location") or {}
        if "x" in loc and "y" in loc:
            d = math.hypot(x - loc["x"], y - loc["y"])
            if d < best_d:
                best_d = d
                sr = (c.get("superRegionName") or "").strip()
                rn = (c.get("regionName") or "").strip()
                best_name = f"{sr} {rn}".strip() if sr and sr != rn else (rn or sr or "Unknown")
    return best_name


def extract_item_names(inv: object) -> set[str]:
    if isinstance(inv, dict):
        items = inv.get("items") or []
    elif isinstance(inv, list):
        items = inv
    else:
        items = []
    out: set[str] = set()
    for it in items:
        if isinstance(it, dict):
            name = (it.get("id") or it.get("name") or "").lower()
            if name:
                out.add(name)
    return out


def select_teams(meta_dir: Path, top_n: int, all_teams: bool) -> tuple[dict[str, dict], list[dict]]:
    with open(meta_dir / "teams.csv", encoding="utf-8") as f:
        teams_meta = {r["team_id"]: r for r in csv.DictReader(f) if r.get("title") == "val"}

    with open(meta_dir / "games.csv", encoding="utf-8") as f:
        valid_games = [
            r for r in csv.DictReader(f)
            if r.get("title") == "val" and str(r.get("session_valid", "")).lower() == "true"
        ]

    game_counts: Counter[str] = Counter()
    for g in valid_games:
        for col in ("team1_id", "team2_id"):
            tid = g.get(col)
            if tid:
                game_counts[tid] += 1

    if all_teams:
        chosen_ids = set(game_counts.keys())
    else:
        chosen_ids: set[str] = set()
        # Always include Cloud9 & Cloud9 GC historical datasets
        for tid, info in teams_meta.items():
            if "cloud9" in (info.get("name") or "").lower() and game_counts[tid] > 0:
                chosen_ids.add(tid)
        for tid, _ in game_counts.most_common():
            if len(chosen_ids) >= top_n:
                break
            chosen_ids.add(tid)

    selected_teams = {
        tid: {
            "teamId": tid,
            "name": (teams_meta.get(tid) or {}).get("name", f"Team {tid}"),
            "events": (teams_meta.get(tid) or {}).get("events", ""),
            "validGames": game_counts[tid],
        }
        for tid in chosen_ids
    }
    selected_games = [
        g for g in valid_games
        if g.get("team1_id") in chosen_ids or g.get("team2_id") in chosen_ids
    ]
    return selected_teams, selected_games


def main() -> None:
    t0 = time.time()
    parser = argparse.ArgumentParser(description="Vector9 Curated Streaming ETL")
    parser.add_argument("--data-dir", default=os.environ.get("STL_DATA_DIR", "../stl-hackathon-2026-grid-starter"))
    parser.add_argument("--top-teams", type=int, default=10)
    parser.add_argument("--all-teams", action="store_true")
    parser.add_argument("--limit-series", type=int, default=0, help="0 = no limit")
    parser.add_argument("--workers", type=int, default=min(os.cpu_count() or 1, 4), help="Series supplement readers; 1 runs inline")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be at least 1")

    snapshot_path = Path("config/val_api_snapshot.json")
    if not snapshot_path.exists():
        raise SystemExit("ERROR: Run `python pipeline/fetch_val_api.py` first.")
    val_snapshot = json_loads(snapshot_path.read_bytes())
    val_maps: dict[str, dict] = val_snapshot["maps"]

    data_dir = Path(args.data_dir).resolve()
    meta_dir = data_dir / "meta"
    val_dir = data_dir / "val"
    sup_dir = data_dir / "val-ability-supplements"

    selected_teams, selected_games = select_teams(meta_dir, args.top_teams, args.all_teams)
    team_circuits: dict[str, str | None] = {}
    all_team_ids: set[str] = set()
    with open(meta_dir / "teams.csv", encoding="utf-8") as source:
        for team in csv.DictReader(source):
            if team.get("title") == "val" and team.get("team_id"):
                team_id = team["team_id"]
                all_team_ids.add(team_id)
                team_circuits[team_id] = circuit_for_team(team.get("events", ""), team.get("name", ""))

    with open(meta_dir / "games.csv", encoding="utf-8") as source:
        all_valid_games = [
            row for row in csv.DictReader(source)
            if row.get("title") == "val" and str(row.get("session_valid", "")).lower() == "true"
        ]

    # Index all valid game metadata; selected-team series are streamed first for --limit-series.
    valid_game_lookup: dict[tuple[str, int, str], dict] = {}
    selected_series: list[str] = []
    all_series: list[str] = []
    seen_series: set[str] = set()
    for g in all_valid_games:
        sid = g["series_id"]
        if sid in MERGED_MAP_SERIES:
            continue
        sess = int(g.get("session") or 1)
        valid_game_lookup[(sid, sess, g["game_id"])] = g
        if sid not in seen_series:
            seen_series.add(sid)
            all_series.append(sid)
    for game in selected_games:
        sid = game["series_id"]
        if sid in seen_series and sid not in selected_series:
            selected_series.append(sid)
    series_list = selected_series + [sid for sid in all_series if sid not in set(selected_series)]

    if args.limit_series > 0:
        series_list = series_list[: args.limit_series]

    print(f"Selected {len(selected_teams)} teams | Streaming {len(series_list)} valid series...")

    # Per-(team_id, map_name, side) aggregators
    # round_records[(team_id, map_name, side)] -> list of compact per-round summaries
    round_records: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    op_sightlines: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    hz_stats: dict[tuple[str, str], Counter] = defaultdict(Counter)
    baseline_records: dict[tuple[str, str, str], dict] = defaultdict(lambda: {
        "rounds": 0,
        "series": set(),
        "setups": defaultdict(lambda: {"rounds": 0, "wins": 0}),
        "agent_rounds": Counter(),
    })

    quality_report = Counter()
    processed_series = 0

    for sid, sup_by_id in iter_series_supplements(series_list, val_dir, sup_dir, args.workers):
        grid_path = val_dir / f"events_{sid}_grid.jsonl.zst"
        if sup_by_id is None:
            quality_report["missing_grid_file"] += 1
            continue

        # Buffer per (session, game_id) so rolled-back games are never flushed
        session_idx = 0
        current_game_id: str | None = None
        rolled_back: set[tuple[int, str]] = set()
        game_buffers: dict[tuple[int, str], dict] = {}

        with open_zst(grid_path) as gf:
            for line in gf:
                env = json_loads(line)
                ts_ms = parse_iso_ms(env.get("occurredAt"))
                for ev in env.get("events", []):
                    etype = ev.get("type", "")
                    if etype == "grid-started-feed":
                        session_idx += 1
                        current_game_id = None
                        continue

                    if etype == "series-started-game":
                        gid = str((ev.get("target") or {}).get("id") or "")
                        if gid:
                            current_game_id = gid
                            key = (session_idx, gid)
                            if key not in game_buffers:
                                game_buffers[key] = {
                                    "round_num": 0,
                                    "freeze_end_ms": None,
                                    "rounds": {},
                                    "kills": [],
                                }
                        continue

                    if etype == "series-!started-game":
                        gid = str((ev.get("target") or {}).get("id") or "")
                        if gid:
                            rolled_back.add((session_idx, gid))
                            if current_game_id == gid:
                                current_game_id = None
                        continue

                    if not current_game_id:
                        continue
                    gkey = (session_idx, current_game_id)
                    if gkey not in game_buffers:
                        continue
                    gbuf = game_buffers[gkey]

                    if etype == "game-started-round":
                        gbuf["round_num"] += 1
                        gbuf["freeze_end_ms"] = None
                        gbuf["rounds"][gbuf["round_num"]] = {
                            "winner_team_id": None,
                            "teams": {},  # team_id -> side, op_eligible, odin_eligible, op_holds, odin_holds, avg_loadout
                            "casts": [],  # list of (team_id, player_id, agent, ability, x, y, z, phase, is_5hz)
                        }
                        continue

                    rnum = gbuf["round_num"]
                    if rnum <= 0 or rnum not in gbuf["rounds"]:
                        continue
                    rbuf = gbuf["rounds"][rnum]

                    if etype == "round-ended-freezetime":
                        gbuf["freeze_end_ms"] = ts_ms
                        ss = ev.get("seriesState") or {}
                        games = ss.get("games") or []
                        game_state = next((gm for gm in games if str(gm.get("id")) == current_game_id), games[-1] if games else None)
                        if not game_state:
                            continue
                        for tm in game_state.get("teams") or []:
                            tid = str(tm.get("id") or "")
                            side = (tm.get("side") or "").lower()
                            if not tid or side not in ("attacker", "defender"):
                                continue
                            players = tm.get("players") or []
                            op_elig = False
                            odin_elig = False
                            op_holds = []
                            odin_holds = []
                            loadouts = []
                            player_map: dict[str, tuple[str, str]] = {}
                            for pl in players:
                                pid = str(pl.get("id") or "")
                                pname = pl.get("name") or pid
                                agent = ((pl.get("character") or {}).get("id") or (pl.get("character") or {}).get("name") or "").lower()
                                player_map[pid] = (pname, agent)
                                inv_items = extract_item_names(pl.get("inventory"))
                                money = pl.get("money") or 0
                                loadout = pl.get("loadoutValue") or 0
                                loadouts.append(loadout)
                                pos = pl.get("position") or {}
                                if "operator" in inv_items:
                                    op_elig = True
                                    if "x" in pos and "y" in pos:
                                        op_holds.append({"player": pname, "agent": agent, "x": pos["x"], "y": pos["y"]})
                                elif (money + loadout) >= 4700:
                                    op_elig = True
                                if "odin" in inv_items:
                                    odin_elig = True
                                    if "x" in pos and "y" in pos:
                                        odin_holds.append({"player": pname, "agent": agent, "x": pos["x"], "y": pos["y"]})
                                elif (money + loadout) >= 3200:
                                    odin_elig = True
                            rbuf["teams"][tid] = {
                                "side": side,
                                "op_eligible": op_elig,
                                "odin_eligible": odin_elig,
                                "op_holds": op_holds,
                                "odin_holds": odin_holds,
                                "avg_loadout": (sum(loadouts) / len(loadouts)) if loadouts else 0.0,
                                "players": player_map,
                            }

                    elif etype == "player-used-ability":
                        sup = sup_by_id.get(ev.get("id", ""))
                        if not sup:
                            quality_report["ability_no_supplement"] += 1
                            continue
                        pos = None
                        q = sup.get("quality")
                        fb, fa = sup.get("frame_before"), sup.get("frame_after")
                        is_5hz = True
                        if fb and fa and fb.get("offset_ms") is not None and fa.get("offset_ms") is not None:
                            is_5hz = (fa["offset_ms"] - fb["offset_ms"]) < 700
                        tol = 500 if is_5hz else 1200
                        if q in ("ok", "missing_after") and sup.get("interpolated"):
                            pos = sup["interpolated"].get("position")
                        elif q == "gap_exceeded":
                            cands = [f for f in (fb, fa) if f and f.get("position") and abs(f.get("offset_ms", 999999)) <= tol]
                            if cands:
                                pos = min(cands, key=lambda f: abs(f.get("offset_ms", 999999)))["position"]
                        if not pos:
                            quality_report["ability_missing_pos"] += 1
                            continue

                        pid = str(sup.get("player_id") or "")
                        ability = (sup.get("ability") or "").lower()
                        if not pid or not ability:
                            continue
                        if gbuf["freeze_end_ms"] is None or ts_ms is None:
                            phase = "BUY"
                        else:
                            dt_s = (ts_ms - gbuf["freeze_end_ms"]) / 1000.0
                            if dt_s < 0:
                                phase = "BUY"
                            elif dt_s <= 20:
                                phase = "0-20s"
                            elif dt_s <= 40:
                                phase = "20-40s"
                            else:
                                phase = "40s+"

                        rbuf["casts"].append({
                            "pid": pid,
                            "ability": ability,
                            "x": pos["x"],
                            "y": pos["y"],
                            "z": pos.get("z", 0.0),
                            "phase": phase,
                            "is_5hz": is_5hz,
                        })

                    elif etype == "player-!used-ability":
                        # Pop most recent matching cast in this round (e.g., recalled buy-phase trap)
                        actor_id = str((ev.get("actor") or {}).get("id") or "")
                        ab_id = str((ev.get("target") or {}).get("id") or "").lower()
                        for idx in range(len(rbuf["casts"]) - 1, -1, -1):
                            c = rbuf["casts"][idx]
                            if c["pid"] == actor_id and (not ab_id or c["ability"] == ab_id):
                                rbuf["casts"].pop(idx)
                                quality_report["ability_undone_removed"] += 1
                                break

                    elif etype == "player-killed-player":
                        actor = ev.get("actor") or {}
                        target = ev.get("target") or {}
                        wk = ((actor.get("stateDelta") or {}).get("round") or {}).get("weaponKills") or {}
                        if isinstance(wk, dict) and ("operator" in wk or "odin" in wk):
                            weapon = "operator" if "operator" in wk else "odin"
                            kpos = ((actor.get("state") or {}).get("game") or {}).get("position") or (actor.get("state") or {}).get("position")
                            vpos = ((target.get("state") or {}).get("game") or {}).get("position") or (target.get("state") or {}).get("position")
                            if kpos and vpos:
                                dt_s = ((ts_ms - gbuf["freeze_end_ms"]) / 1000.0) if (ts_ms and gbuf["freeze_end_ms"]) else None
                                gbuf["kills"].append({
                                    "round": rnum,
                                    "weapon": weapon,
                                    "killer_id": str(actor.get("id") or ""),
                                    "kx": kpos["x"], "ky": kpos["y"],
                                    "vx": vpos["x"], "vy": vpos["y"],
                                    "dt_s": dt_s,
                                })

                    elif etype == "team-won-round":
                        rbuf["winner_team_id"] = str((ev.get("actor") or {}).get("id") or "")

        # Flush only valid, non-rolled-back games
        for (sess, gid), gbuf in game_buffers.items():
            if (sess, gid) in rolled_back:
                quality_report["rolled_back_games_skipped"] += 1
                continue
            gmeta = valid_game_lookup.get((sid, sess, gid))
            if not gmeta:
                continue
            mname = (gmeta.get("map") or "").lower()
            if mname not in val_maps:
                quality_report["unknown_map_skipped"] += 1
                continue
            mdef = val_maps[mname]
            callouts = mdef["callouts"]

            # Flush rounds in order
            for rnum in sorted(gbuf["rounds"].keys()):
                rbuf = gbuf["rounds"][rnum]
                pid_to_team: dict[str, tuple[str, str, str, str]] = {}
                for tid, tinfo in rbuf["teams"].items():
                    for pid, (pname, agent) in tinfo["players"].items():
                        pid_to_team[pid] = (tid, tinfo["side"], pname, agent)

                # Group casts by team
                team_casts: dict[str, list[dict]] = defaultdict(list)
                for c in rbuf["casts"]:
                    if c["pid"] not in pid_to_team:
                        continue
                    tid, side, pname, agent = pid_to_team[c["pid"]]
                    u, v = project_xy(c["x"], c["y"], mdef)
                    if not (0.0 <= u <= 1.0 and 0.0 <= v <= 1.0):
                        quality_report["cast_out_of_bounds"] += 1
                        continue
                    co = nearest_callout(c["x"], c["y"], callouts)
                    hz_stats[(tid, mname)]["5hz" if c["is_5hz"] else "1hz"] += 1
                    team_casts[tid].append({
                        "agent": agent,
                        "ability": c["ability"],
                        "callout": co,
                        "u": u,
                        "v": v,
                        "z": round(c["z"], 1),
                        "phase": c["phase"],
                        "evidence": evidence_kind(c["ability"]),
                    })

                for tid, tinfo in rbuf["teams"].items():
                    side = tinfo["side"]
                    if tid in all_team_ids and team_circuits.get(tid) is not None:
                        baseline = baseline_records[(tid, mname, side)]
                        baseline["rounds"] += 1
                        baseline["series"].add(sid)
                        team_agents = {agent for _, agent in tinfo["players"].values() if agent}
                        for agent in team_agents:
                            baseline["agent_rounds"][agent] += 1
                        seen_baseline: set[tuple[str, str, str]] = set()
                        for cast in team_casts.get(tid, []):
                            key = (cast["agent"], cast["ability"], cast["callout"])
                            if key in seen_baseline:
                                continue
                            seen_baseline.add(key)
                            baseline["setups"][key]["rounds"] += 1
                            if rbuf["winner_team_id"] == tid:
                                baseline["setups"][key]["wins"] += 1
                    if tid not in selected_teams:
                        continue
                    op_hold_callouts = []
                    op_hold_pts = []
                    for h in tinfo["op_holds"]:
                        u, v = project_xy(h["x"], h["y"], mdef)
                        if 0.0 <= u <= 1.0 and 0.0 <= v <= 1.0:
                            co = nearest_callout(h["x"], h["y"], callouts)
                            op_hold_callouts.append(co)
                            op_hold_pts.append({"player": h["player"], "agent": h["agent"], "callout": co, "u": u, "v": v})

                    odin_hold_callouts = []
                    for h in tinfo["odin_holds"]:
                        u, v = project_xy(h["x"], h["y"], mdef)
                        if 0.0 <= u <= 1.0 and 0.0 <= v <= 1.0:
                            odin_hold_callouts.append(nearest_callout(h["x"], h["y"], callouts))

                    round_records[(tid, mname, side)].append({
                        "series_id": sid,
                        "game_id": gid,
                        "round": rnum,
                        "won": rbuf["winner_team_id"] == tid,
                        "op_eligible": tinfo["op_eligible"],
                        "odin_eligible": tinfo["odin_eligible"],
                        "op_holds": op_hold_pts,
                        "op_callouts": list(dict.fromkeys(op_hold_callouts)),
                        "odin_callouts": list(dict.fromkeys(odin_hold_callouts)),
                        "avg_loadout": tinfo["avg_loadout"],
                        "casts": team_casts.get(tid, []),
                    })

                # Flush Op/Odin kill sightlines
                for k in gbuf["kills"]:
                    if k["round"] != rnum or k["killer_id"] not in pid_to_team:
                        continue
                    tid, side, pname, agent = pid_to_team[k["killer_id"]]
                    if tid not in selected_teams:
                        continue
                    ku, kv = project_xy(k["kx"], k["ky"], mdef)
                    vu, vv = project_xy(k["vx"], k["vy"], mdef)
                    if 0 <= ku <= 1 and 0 <= kv <= 1 and 0 <= vu <= 1 and 0 <= vv <= 1:
                        bucket = "0-20s" if (k["dt_s"] is not None and k["dt_s"] <= 20) else ("20-40s" if (k["dt_s"] is not None and k["dt_s"] <= 40) else "40s+")
                        op_sightlines[(tid, mname, side)].append({
                            "weapon": k["weapon"],
                            "player": pname,
                            "agent": agent,
                            "ku": ku, "kv": kv,
                            "vu": vu, "vv": vv,
                            "window": bucket,
                        })

        processed_series += 1

    # Build compact per-team aggregate JSON + print coverage table
    out_root = Path("web/public/data")
    teams_out_dir = out_root / "teams"
    teams_out_dir.mkdir(parents=True, exist_ok=True)

    index_teams = []
    map_cast_zs: dict[str, list[float]] = defaultdict(list)
    for (_, map_name, _), records in round_records.items():
        for record in records:
            map_cast_zs[map_name].extend(cast["z"] for cast in record["casts"])
    map_floor_refs = {map_name: map_floor_z(zs) for map_name, zs in map_cast_zs.items()}

    print("\n=== VECTOR9 MVP COVERAGE TABLE ===")
    print(f"{'Team':<24} {'Maps':>4} {'Rounds':>6} {'Cards(>=5,3m)':>14} {'LinkedSetups':>13} {'OpHolds':>8} {'JSON KB':>8}")
    print("-" * 82)

    for tid, tmeta in sorted(selected_teams.items(), key=lambda kv: -kv[1]["validGames"]):
        team_maps: dict[str, dict] = {}
        total_rounds_team = 0
        strong_cards_team = 0
        linked_setups_team = 0
        op_holds_team = 0

        maps_played = sorted({m for (t, m, _) in round_records.keys() if t == tid})
        for mname in maps_played:
            sides_payload: dict[str, dict] = {}
            map_series_ids: set[str] = set()
            for side in ("defender", "attacker"):
                rlist = round_records.get((tid, mname, side), [])
                if not rlist:
                    continue
                n_rounds = len(rlist)
                total_rounds_team += n_rounds
                series_ids = {r["series_id"] for r in rlist}
                map_series_ids.update(series_ids)
                n_matches = len(series_ids)

                # 1. Callout-binned utility setups (round-counted, never raw cast spam)
                setup_rounds: dict[tuple[str, str, str], dict] = defaultdict(lambda: {
                    "rounds": 0, "wins": 0, "series": set(), "us": [], "vs": [], "zs": [], "evidence": "", "phases": Counter()
                })
                # 2. Linked Setup Co-Occurrence: (agent, ability, trap_callout, op_callout)
                linked_counts: dict[tuple[str, str, str, str], dict] = defaultdict(lambda: {"k": 0, "series": set()})
                trap_with_op_denom: Counter[tuple[str, str, str]] = Counter()

                # 3. Operator / Odin aggregates + Post-Eco Op Buy + Stubborn vs. Reactive
                op_elig_n = 0
                op_held_n = 0
                odin_elig_n = 0
                odin_held_n = 0
                post_eco_elig = 0
                post_eco_op = 0
                non_eco_elig = 0
                non_eco_op = 0
                op_callout_counts: dict[str, dict] = defaultdict(lambda: {"k": 0, "wins": 0, "series": set(), "us": [], "vs": [], "players": Counter()})

                loss_followups = 0
                loss_repeats = 0

                # Sort rounds by (game_id, round) for next-round adaptation & post-eco
                rlist_sorted = sorted(rlist, key=lambda r: (r["game_id"], r["round"]))
                prev_by_game: dict[str, dict] = {}

                for r in rlist_sorted:
                    prev = prev_by_game.get(r["game_id"])
                    if r["op_eligible"]:
                        op_elig_n += 1
                        has_op = len(r["op_callouts"]) > 0
                        if has_op:
                            op_held_n += 1
                            op_holds_team += 1
                        if prev is not None:
                            if prev["avg_loadout"] < 1500:
                                post_eco_elig += 1
                                if has_op:
                                    post_eco_op += 1
                            else:
                                non_eco_elig += 1
                                if has_op:
                                    non_eco_op += 1

                    if r["odin_eligible"]:
                        odin_elig_n += 1
                        if r["odin_callouts"]:
                            odin_held_n += 1

                    for h in r["op_holds"]:
                        oc = op_callout_counts[h["callout"]]
                        oc["k"] += 1
                        if r["won"]:
                            oc["wins"] += 1
                        oc["series"].add(r["series_id"])
                        oc["us"].append(h["u"])
                        oc["vs"].append(h["v"])
                        oc["players"][h["player"]] += 1

                    # Deduplicate (agent, ability, callout) per round so frequency is round-counted
                    seen_in_round: set[tuple[str, str, str]] = set()
                    round_setup_zs: dict[tuple[str, str, str], list[float]] = defaultdict(list)
                    for c in r["casts"]:
                        key = (c["agent"], c["ability"], c["callout"])
                        round_setup_zs[key].append(c["z"])
                        if key in seen_in_round:
                            continue
                        seen_in_round.add(key)
                        st = setup_rounds[key]
                        st["rounds"] += 1
                        if r["won"]:
                            st["wins"] += 1
                        st["series"].add(r["series_id"])
                        st["us"].append(c["u"])
                        st["vs"].append(c["v"])
                        st["evidence"] = c["evidence"]
                        st["phases"][c["phase"]] += 1

                    for key, zs in round_setup_zs.items():
                        setup_rounds[key]["zs"].append(median_z(zs))

                    # Linked Setup Co-Occurrence (Sentinel placeable <-> Op hold in same round)
                    if r["op_callouts"]:
                        for (ag, ab, co) in seen_in_round:
                            if ag in SENTINEL_AGENTS or ab in SENTINEL_PLACEABLES:
                                trap_with_op_denom[(ag, ab, co)] += 1
                                for op_co in r["op_callouts"]:
                                    lc = linked_counts[(ag, ab, co, op_co)]
                                    lc["k"] += 1
                                    lc["series"].add(r["series_id"])

                    # Stubborn vs. Reactive after a lost round
                    if prev is not None and not prev["won"]:
                        prev_setups = {(c["agent"], c["ability"], c["callout"]) for c in prev["casts"] if c["agent"] in SENTINEL_AGENTS}
                        curr_setups = {(ag, ab, co) for (ag, ab, co) in seen_in_round if ag in SENTINEL_AGENTS}
                        if prev_setups and curr_setups:
                            loss_followups += 1
                            if prev_setups & curr_setups:
                                loss_repeats += 1

                    prev_by_game[r["game_id"]] = r

                # Build top utility setups (prioritize Sentinels + high frequency)
                utility_items = []
                for (ag, ab, co), st in setup_rounds.items():
                    k = st["rounds"]
                    m_cnt = len(st["series"])
                    rate = round(k / n_rounds, 4)
                    w_lo, w_hi = wilson_ci(k, n_rounds)
                    win_rate = round(st["wins"] / k, 4) if k else 0.0
                    z = median_z(st["zs"])
                    utility_items.append({
                        "agent": ag,
                        "ability": ab,
                        "callout": co,
                        "isSentinel": ag in SENTINEL_AGENTS,
                        "evidence": st["evidence"],
                        "rounds": k,
                        "totalRounds": n_rounds,
                        "matches": m_cnt,
                        "rate": rate,
                        "wilsonLow": w_lo,
                        "wilsonHigh": w_hi,
                        "winRate": win_rate,
                        "confidence": confidence_label(k, m_cnt),
                        "u": round(sum(st["us"]) / len(st["us"]), 4),
                        "v": round(sum(st["vs"]) / len(st["vs"]), 4),
                        "z": z,
                        "floorLayer": floor_layer(z, map_floor_refs.get(mname, 0.0)),
                        "topPhase": st["phases"].most_common(1)[0][0] if st["phases"] else "BUY",
                    })
                utility_items.sort(key=lambda x: (x["isSentinel"], x["rounds"]), reverse=True)

                # Build Linked Setups
                linked_items = []
                for (ag, ab, tco, opco), lc in linked_counts.items():
                    denom = trap_with_op_denom[(ag, ab, tco)]
                    if denom >= 2 and lc["k"] >= 2:
                        rate = round(lc["k"] / denom, 4)
                        linked_items.append({
                            "agent": ag,
                            "ability": ab,
                            "trapCallout": tco,
                            "opCallout": opco,
                            "k": lc["k"],
                            "n": denom,
                            "matches": len(lc["series"]),
                            "rate": rate,
                            "confidence": confidence_label(denom, len(lc["series"])),
                        })
                linked_items.sort(key=lambda x: (x["k"], x["rate"]), reverse=True)
                linked_setups_team += len(linked_items)

                # Classify against same-circuit, same-map, same-side peers with the target excluded.
                loo = leave_one_out_baseline(baseline_records, team_circuits, tid, mname, side)
                baseline_setups = loo["setups"]
                own_baseline = baseline_records.get((tid, mname, side), {})
                own_agents = own_baseline.get("agent_rounds", Counter())
                circuit_name = {"vct_americas": "VCT Americas", "game_changers": "Game Changers"}.get(team_circuits.get(tid))
                card_candidates: dict[tuple[str, str, str], tuple[dict, str, dict | None]] = {}
                for item in utility_items:
                    key = (item["agent"], item["ability"], item["callout"])
                    baseline = baseline_setups.get(key)
                    baseline_rate = baseline["rate"] if baseline else (0.0 if loo["rounds"] else None)
                    baseline_details = baseline or (
                        {"rate": 0.0, "winRate": None, "rounds": loo["rounds"]} if loo["rounds"] else None
                    )
                    tag = card_classification(
                        rounds=item["rounds"],
                        total_rounds=n_rounds,
                        matches=n_matches,
                        round_matches=item["matches"],
                        wilson_low=item["wilsonLow"],
                        wilson_high=item["wilsonHigh"],
                        baseline_rate=baseline_rate,
                        baseline_rounds=loo["rounds"],
                        agent_played=own_agents.get(item["agent"], 0) > 0,
                    )
                    card_candidates[key] = (item, tag, baseline_details)

                # Add under-used peer defaults, including setups with zero target-team deployments.
                for key, baseline in baseline_setups.items():
                    agent, ability, callout = key
                    if baseline["rate"] < 0.20 or own_agents.get(agent, 0) <= 0:
                        continue
                    current = setup_rounds.get(key)
                    rounds_used = current["rounds"] if current else 0
                    setup_matches = len(current["series"]) if current else 0
                    wilson_low, wilson_high = wilson_ci(rounds_used, n_rounds)
                    tag = card_classification(
                        rounds=rounds_used,
                        total_rounds=n_rounds,
                        matches=n_matches,
                        round_matches=setup_matches,
                        wilson_low=wilson_low,
                        wilson_high=wilson_high,
                        baseline_rate=baseline["rate"],
                        baseline_rounds=baseline["rounds"],
                        agent_played=True,
                    )
                    if tag == "TELL-":
                        item = {
                            "agent": agent,
                            "ability": ability,
                            "callout": callout,
                            "rounds": rounds_used,
                            "totalRounds": n_rounds,
                            "matches": n_matches,
                            "rate": round(rounds_used / n_rounds, 4) if n_rounds else 0.0,
                            "wilsonLow": wilson_low,
                            "wilsonHigh": wilson_high,
                            "winRate": round(current["wins"] / rounds_used, 4) if rounds_used else None,
                            "confidence": confidence_label(rounds_used, n_matches),
                            "evidence": current["evidence"] if current else evidence_kind(ability),
                        }
                        card_candidates[key] = (item, tag, baseline)

                positives = [entry for entry in card_candidates.values() if entry[1] == "TELL+"]
                negatives = [entry for entry in card_candidates.values() if entry[1] == "TELL-"]
                positives.sort(key=lambda entry: (entry[0]["rounds"], entry[0]["rate"]), reverse=True)
                negatives.sort(
                    key=lambda entry: (
                        entry[2]["rate"] - entry[0]["rate"] if entry[2] else 0,
                        entry[0]["agent"],
                        entry[0]["ability"],
                    ),
                    reverse=True,
                )
                card_pool = positives[:2] + negatives[:1]
                chosen_keys = {
                    (item["agent"], item["ability"], item["callout"])
                    for item, _, _ in card_pool
                }
                for item in utility_items:
                    key = (item["agent"], item["ability"], item["callout"])
                    candidate = card_candidates.get(key, (item, "Top Observed Habit", None))
                    if key not in chosen_keys and candidate[1] == "Top Observed Habit" and len(card_pool) < 3:
                        card_pool.append(candidate)
                        chosen_keys.add(key)
                if len(card_pool) < 3:
                    for item in utility_items:
                        key = (item["agent"], item["ability"], item["callout"])
                        if key not in chosen_keys and len(card_pool) < 3:
                            card_pool.append((item, "Top Observed Habit", None))
                            chosen_keys.add(key)
                strong_cards_team += sum(tag != "Top Observed Habit" for _, tag, _ in card_pool)

                adapt_rate = round(loss_repeats / loss_followups, 4) if loss_followups >= 3 else None
                adapt_label = (
                    "Stubborn" if (adapt_rate is not None and adapt_rate >= 0.60)
                    else ("Reactive" if (adapt_rate is not None and adapt_rate <= 0.35)
                          else ("Balanced" if adapt_rate is not None else "Low Sample"))
                )

                tell_cards = []
                for item, tag, baseline in card_pool:
                    linked_match = next(
                        (lk for lk in linked_items if lk["agent"] == item["agent"] and lk["ability"] == item["ability"] and lk["trapCallout"] == item["callout"]),
                        None,
                    )
                    tell_cards.append({
                        "title": f"{item['agent'].title()} {item['ability']} @ {item['callout']}",
                        "tag": tag,
                        "lowSampleFallback": tag == "Top Observed Habit" and (item["totalRounds"] < 5 or item["matches"] < 3),
                        "rate": item["rate"],
                        "rounds": item["rounds"],
                        "totalRounds": item["totalRounds"],
                        "matches": item["matches"],
                        "wilsonLow": item["wilsonLow"],
                        "wilsonHigh": item["wilsonHigh"],
                        "winRate": item["winRate"],
                        "baselineRate": baseline["rate"] if baseline else None,
                        "baselineWinRate": baseline["winRate"] if baseline else None,
                        "baselineRounds": baseline["rounds"] if baseline else loo["rounds"],
                        "baselineCircuit": circuit_name,
                        "confidence": item["confidence"],
                        "evidence": item["evidence"],
                        "linkedSetup": (
                            f"When deployed, Operator holds {linked_match['opCallout']} in {round(linked_match['rate']*100)}% ({linked_match['k']}/{linked_match['n']})"
                            if linked_match else None
                        ),
                        "falsifiability": f"Observed in {item['rounds']}/{item['totalRounds']} rounds ({item['matches']} matches); breaks if opponent stops running {item['agent'].title()} on {mname.title()}.",
                    })

                op_anchors = []
                for co, oc in sorted(op_callout_counts.items(), key=lambda kv: -kv[1]["k"])[:8]:
                    op_anchors.append({
                        "callout": co,
                        "rounds": oc["k"],
                        "matches": len(oc["series"]),
                        "winRate": round(oc["wins"] / oc["k"], 4) if oc["k"] else 0.0,
                        "u": round(sum(oc["us"]) / len(oc["us"]), 4),
                        "v": round(sum(oc["vs"]) / len(oc["vs"]), 4),
                        "topPlayer": oc["players"].most_common(1)[0][0] if oc["players"] else "Unknown",
                        "evidence": "Buy-End Anchor",
                    })

                sights = op_sightlines.get((tid, mname, side), [])[:40]
                window_counts = Counter(s["window"] for s in sights if s["weapon"] == "operator")

                sides_payload[side] = {
                    "rounds": n_rounds,
                    "matches": n_matches,
                    "adaptation": {
                        "label": adapt_label,
                        "repeatAfterLossRate": adapt_rate,
                        "sample": loss_followups,
                    },
                    "tellCards": tell_cards,
                    "utilitySetups": utility_items[:30],
                    "linkedSetups": linked_items[:8],
                    "operator": {
                        "eligibleRounds": op_elig_n,
                        "heldRounds": op_held_n,
                        "presenceRate": round(op_held_n / op_elig_n, 4) if op_elig_n else 0.0,
                        "postEcoOpRate": round(post_eco_op / post_eco_elig, 4) if post_eco_elig else None,
                        "postEcoSample": post_eco_elig,
                        "nonEcoOpRate": round(non_eco_op / non_eco_elig, 4) if non_eco_elig else None,
                        "odinEligibleRounds": odin_elig_n,
                        "odinHeldRounds": odin_held_n,
                        "anchors": op_anchors,
                        "killWindows": dict(window_counts),
                        "sightlines": sights,
                    },
                }

            hz = hz_stats.get((tid, mname), Counter())
            hz_total = hz["5hz"] + hz["1hz"]
            team_maps[mname] = {
                "map": mname,
                "displayName": val_maps[mname]["displayName"],
                "minimapPath": val_maps[mname]["minimapPath"],
                "matches": len(map_series_ids),
                "precision5HzPct": round(100.0 * hz["5hz"] / hz_total, 1) if hz_total else 0.0,
                "floorRefZ": map_floor_refs.get(mname, 0.0),
                "sides": sides_payload,
            }

        team_payload = {
            "teamId": tid,
            "name": tmeta["name"],
            "isHistoricalCloud9": "cloud9" in tmeta["name"].lower(),
            "maps": team_maps,
        }
        team_file = teams_out_dir / f"{tid}.json"
        raw_bytes = json_dumps(team_payload)
        team_file.write_bytes(raw_bytes)
        kb = len(raw_bytes) / 1024.0

        print(f"{tmeta['name'][:23]:<24} {len(team_maps):>4} {total_rounds_team:>6} {strong_cards_team:>14} {linked_setups_team:>13} {op_holds_team:>8} {kb:>7.1f}")

        index_teams.append({
            "teamId": tid,
            "name": tmeta["name"],
            "isHistoricalCloud9": "cloud9" in tmeta["name"].lower(),
            "maps": [
                {"map": m, "displayName": d["displayName"], "matches": d["matches"]}
                for m, d in team_maps.items()
            ],
            "totalRounds": total_rounds_team,
        })

    index_payload = {
        "generatedAtUtc": datetime.now(timezone.utc).isoformat(),
        "seriesProcessed": processed_series,
        "teamsCount": len(index_teams),
        "qualityReport": dict(quality_report),
        "teams": index_teams,
    }
    index_bytes = json_dumps(index_payload, indent=True)
    (out_root / "index.json").write_bytes(index_bytes)
    baseline_bytes = json_dumps(aggregate_league_baselines(baseline_records, team_circuits), indent=True)
    (out_root / "league_baselines.json").write_bytes(baseline_bytes)

    elapsed = time.time() - t0
    print("-" * 82)
    print(
        f"Done in {elapsed:.1f}s | index.json: {len(index_bytes)/1024:.1f} KB | "
        f"league_baselines.json: {len(baseline_bytes)/1024:.1f} KB | quality: {dict(quality_report)}"
    )


if __name__ == "__main__":
    main()