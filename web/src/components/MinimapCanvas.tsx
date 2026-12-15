"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import type { OpAnchor, Sightline, UtilitySetup } from "@/domain/types";
import { filterByFloor, type FloorFilter } from "@/domain/floorFilter";
import type { CollisionItem } from "@/domain/collision";
import { DEFAULT_SMOKE_RADIUS_UV } from "@/domain/counterSim";

interface Props {
  minimapPath: string;
  mapName: string;
  utilitySetups: UtilitySetup[];
  opAnchors: OpAnchor[];
  sightlines: Sightline[];
  showSentinelsOnly: boolean;
  showSightlines: boolean;
  smokePin: { u: number; v: number } | null;
  floorFilter: FloorFilter;
  onFloorFilterChange: (filter: FloorFilter) => void;
  floorRefZ?: number;
  collisionItems?: CollisionItem[];
  onMapClick: (u: number, v: number) => void;
}

export default function MinimapCanvas({
  minimapPath,
  mapName,
  utilitySetups,
  opAnchors,
  sightlines,
  showSentinelsOnly,
  showSightlines,
  smokePin,
  floorFilter,
  onFloorFilterChange,
  floorRefZ,
  collisionItems = [],
  onMapClick,
}: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);
  const [imageRevision, setImageRevision] = useState(0);

  useEffect(() => {
    let active = true;
    const img = new Image();
    img.src = minimapPath;
    img.onload = () => {
      if (!active) return;
      imgRef.current = img;
      setImageRevision((revision) => revision + 1);
    };
    return () => {
      active = false;
      img.onload = null;
    };
  }, [minimapPath]);

  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const size = Math.min(canvas.clientWidth || 640, 720);
    canvas.width = size * dpr;
    canvas.height = size * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    ctx.fillStyle = "#070b14";
    ctx.fillRect(0, 0, size, size);

    if (imgRef.current) {
      ctx.globalAlpha = 0.92;
      ctx.drawImage(imgRef.current, 0, 0, size, size);
      ctx.globalAlpha = 1;
    }

    // 1. Operator kill sightlines (killer -> victim)
    if (showSightlines) {
      for (const s of sightlines) {
        if (s.weapon !== "operator") continue;
        ctx.beginPath();
        ctx.moveTo(s.ku * size, s.kv * size);
        ctx.lineTo(s.vu * size, s.vv * size);
        ctx.strokeStyle = "rgba(244, 63, 94, 0.45)";
        ctx.lineWidth = 1.6;
        ctx.stroke();
      }
    }

    // 2. Utility & Sentinel markers
    const floorUtility = filterByFloor(utilitySetups, floorFilter);
    const visibleUtility = showSentinelsOnly
      ? floorUtility.filter((u) => u.isSentinel)
      : floorUtility.slice(0, 18);

    for (const u of visibleUtility) {
      const x = u.u * size;
      const y = u.v * size;
      const r = Math.max(5, Math.min(13, 4 + u.rate * 14));
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fillStyle = u.isSentinel ? "rgba(0, 229, 255, 0.85)" : "rgba(148, 163, 184, 0.65)";
      ctx.fill();
      ctx.strokeStyle = "#070b14";
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    // 3. Operator buy-end anchors (amber diamonds)
    for (const a of opAnchors.slice(0, 6)) {
      const x = a.u * size;
      const y = a.v * size;
      const r = 8;
      ctx.beginPath();
      ctx.moveTo(x, y - r);
      ctx.lineTo(x + r, y);
      ctx.lineTo(x, y + r);
      ctx.lineTo(x - r, y);
      ctx.closePath();
      ctx.fillStyle = "rgba(245, 158, 11, 0.92)";
      ctx.fill();
      ctx.strokeStyle = "#070b14";
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    // 4. Attacking-team collision markers
    for (const item of collisionItems) {
      if (floorFilter !== "All" && item.setup.floorLayer !== floorFilter) continue;
      const x = item.setup.u * size;
      const y = item.setup.v * size;
      const color = item.status === "red" ? "#fb7185" : item.status === "green" ? "#34d399" : "#cbd5e1";
      ctx.beginPath();
      ctx.arc(x, y, 12, 0, Math.PI * 2);
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(x, y - 8);
      ctx.lineTo(x + 7, y + 6);
      ctx.lineTo(x - 7, y + 6);
      ctx.closePath();
      ctx.fillStyle = color;
      ctx.fill();
      ctx.strokeStyle = "#070b14";
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    // 5. Interactive Counter-Smoke pin
    if (smokePin) {
      const sx = smokePin.u * size;
      const sy = smokePin.v * size;
      const sr = DEFAULT_SMOKE_RADIUS_UV * size;
      ctx.beginPath();
      ctx.arc(sx, sy, sr, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(16, 185, 129, 0.25)";
      ctx.fill();
      ctx.setLineDash([4, 3]);
      ctx.strokeStyle = "#10b981";
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.setLineDash([]);
    }
  }, [collisionItems, floorFilter, opAnchors, showSentinelsOnly, showSightlines, sightlines, smokePin, utilitySetups]);

  useEffect(() => {
    draw();
  }, [draw, imageRevision]);

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const u = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const v = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    onMapClick(u, v);
  };

  return (
    <div className="relative flex flex-col items-center rounded-xl border border-v9-border bg-v9-panel p-3">
      <div className="mb-2 flex w-full flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
        <span className="font-semibold text-slate-200">{mapName} — Click map to drop a Counter-Smoke pin</span>
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1"><span className="inline-block h-2.5 w-2.5 rounded-full bg-v9-cyan" />Sentinel</span>
          <span className="flex items-center gap-1"><span className="inline-block h-2.5 w-2.5 rotate-45 bg-v9-amber" />Op Anchor</span>
          <span className="flex items-center gap-1"><span className="inline-block h-0.5 w-3 bg-v9-rose" />Op Sightline</span>
        </div>
      </div>
      <div className="mb-2 flex w-full flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
          <span>Floor · relative to map p10 cast height</span>
          <span className="text-slate-500">{floorRefZ === undefined ? "" : `(z ${floorRefZ})`}</span>
        </div>
        <div className="inline-flex rounded-lg border border-slate-700 bg-slate-900 p-0.5" role="group" aria-label="Minimap floor filter">
          {(["All", "Ground", "Mid", "High"] as const).map((filter) => (
            <button
              key={filter}
              type="button"
              aria-pressed={floorFilter === filter}
              onClick={() => onFloorFilterChange(filter)}
              className={`rounded-md px-2 py-1 text-[11px] font-medium transition-colors ${
                floorFilter === filter ? "bg-cyan-900/80 text-v9-cyan" : "text-slate-400 hover:text-white"
              }`}
            >
              {filter}
            </button>
          ))}
        </div>
      </div>
      <canvas
        ref={canvasRef}
        onClick={handleClick}
        className="aspect-square w-full max-w-[660px] cursor-crosshair rounded-lg border border-slate-800"
      />
    </div>
  );
}
