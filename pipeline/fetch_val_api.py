"""Fetch and cache official VALORANT map transforms, callouts, minimaps, and agents.

Saves:
    config/val_api_snapshot.json
    web/public/maps/<map_slug>.png

Usage:
    python pipeline/fetch_val_api.py
"""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "Vector9-Asset-Snapshot/1.0"
MAPS_URL = "https://valorant-api.com/v1/maps"
AGENTS_URL = "https://valorant-api.com/v1/agents?isPlayableCharacter=true"


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download_file(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        dest.write_bytes(resp.read())


def main() -> None:
    config_dir = Path("config")
    maps_dir = Path("web/public/maps")
    config_dir.mkdir(parents=True, exist_ok=True)
    maps_dir.mkdir(parents=True, exist_ok=True)

    raw_maps = fetch_json(MAPS_URL)["data"]
    maps_out: dict[str, dict] = {}

    for m in raw_maps:
        name = (m.get("displayName") or "").strip()
        slug = name.lower()
        icon_url = m.get("displayIcon")
        if not slug or not icon_url or m.get("xMultiplier") is None:
            continue
        # Skip TDM/Range maps without standard callouts
        callouts = m.get("callouts") or []
        if not callouts:
            continue

        png_path = maps_dir / f"{slug}.png"
        if not png_path.exists():
            download_file(icon_url, png_path)

        maps_out[slug] = {
            "displayName": name,
            "mapUrl": m.get("mapUrl"),
            "xMultiplier": m["xMultiplier"],
            "yMultiplier": m["yMultiplier"],
            "xScalarToAdd": m["xScalarToAdd"],
            "yScalarToAdd": m["yScalarToAdd"],
            "minimapPath": f"/maps/{slug}.png",
            "callouts": [
                {
                    "regionName": c.get("regionName"),
                    "superRegionName": c.get("superRegionName"),
                    "location": c.get("location"),
                }
                for c in callouts
                if c.get("location")
            ],
        }

    raw_agents = fetch_json(AGENTS_URL)["data"]
    agents_out: dict[str, dict] = {}
    for a in raw_agents:
        name = (a.get("displayName") or "").strip()
        slug = name.lower()
        if not slug:
            continue
        agents_out[slug] = {
            "displayName": name,
            "role": (a.get("role") or {}).get("displayName", "Unknown"),
            "abilities": [
                {
                    "slot": ab.get("slot"),
                    "displayName": ab.get("displayName"),
                }
                for ab in (a.get("abilities") or [])
                if ab.get("displayName")
            ],
        }

    snapshot = {
        "fetchedAtUtc": datetime.now(timezone.utc).isoformat(),
        "source": "https://valorant-api.com/v1/",
        "maps": dict(sorted(maps_out.items())),
        "agents": dict(sorted(agents_out.items())),
    }

    out_path = config_dir / "val_api_snapshot.json"
    out_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")

    sentinels = [k for k, v in agents_out.items() if v["role"] == "Sentinel"]
    print(f"Saved {len(maps_out)} maps + PNGs -> {maps_dir}")
    print(f"Maps: {sorted(maps_out.keys())}")
    print(f"Saved {len(agents_out)} agents ({len(sentinels)} Sentinels: {sorted(sentinels)}) -> {out_path}")


if __name__ == "__main__":
    main()