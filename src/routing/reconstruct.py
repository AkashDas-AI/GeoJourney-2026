"""Route reconstruction, outlier filtering, and validation.

Combines semantic activity segments with timelinePath points and filtered
raw GPS/Wi-Fi positions to build smooth, chronologically ordered travel
routes saved to data/intermediate/routes.json.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
INTERMEDIATE_DIR = ROOT_DIR / "data" / "intermediate"

# Visual palette per travel mode (RGB hex) — glowing neon accents over dark satellite
MODE_COLORS: dict[str, str] = {
    "IN_TRAIN": "#00E5FF",             # Electric cyan
    "MOTORCYCLING": "#FF6D00",         # Radiant amber-orange
    "IN_PASSENGER_VEHICLE": "#FF2E88", # Cinematic magenta-pink
    "WALKING": "#A8FF35",              # Crisp lime glow
    "CYCLING": "#FFD600",              # Solar gold
    "UNKNOWN": "#B0BEC5",              # Soft silver-blue
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def deduplicate_and_filter_spikes(
    coords: list[tuple[float, float, float]],
    min_step_m: float = 12.0,
    max_speed_kmh: float = 220.0,
) -> list[tuple[float, float, float]]:
    """Remove near-duplicate points and implausible GPS teleport spikes.

    Each item is (lat, lon, unix_ts).
    """
    if len(coords) <= 2:
        return coords

    kept = [coords[0]]
    for lat, lon, ts in coords[1:]:
        plat, plon, pts = kept[-1]
        dist_km = haversine_km(plat, plon, lat, lon)
        if dist_km * 1000.0 < min_step_m:
            continue
        dt_h = max((ts - pts) / 3600.0, 1e-4)
        speed_kmh = dist_km / dt_h
        if speed_kmh > max_speed_kmh and dist_km > 0.5:
            continue
        kept.append((lat, lon, ts))

    # Always ensure last point is retained
    if kept[-1] != coords[-1]:
        kept.append(coords[-1])
    return kept


def smooth_polyline(points: list[tuple[float, float]], window: int = 3) -> list[tuple[float, float]]:
    """Apply light moving-average smoothing while pinning endpoints."""
    n = len(points)
    if n <= 3 or window < 3:
        return points
    arr = np.array(points, dtype=np.float64)
    out = arr.copy()
    half = window // 2
    for i in range(1, n - 1):
        lo = max(0, i - half)
        hi = min(n, i + half + 1)
        out[i] = arr[lo:hi].mean(axis=0)
    return [(float(r[0]), float(r[1])) for r in out]


def build_routes() -> dict[str, Any]:
    """Reconstruct validated route polylines from cleaned intermediate CSVs."""
    df_act = pd.read_csv(INTERMEDIATE_DIR / "activities.csv")
    df_path = pd.read_csv(INTERMEDIATE_DIR / "timeline_path.csv")
    df_raw = pd.read_csv(INTERMEDIATE_DIR / "raw_positions.csv")

    # Convert timestamps to UTC epoch seconds for fast window slicing
    df_act["start_dt"] = pd.to_datetime(df_act["start_time"], utc=True)
    df_act["end_dt"] = pd.to_datetime(df_act["end_time"], utc=True)
    df_path["dt"] = pd.to_datetime(df_path["timestamp"], utc=True)
    df_raw["dt"] = pd.to_datetime(df_raw["timestamp"], utc=True)

    path_ts = df_path["dt"].astype("int64").to_numpy() / 1e9
    raw_ts = df_raw["dt"].astype("int64").to_numpy() / 1e9

    path_lats = df_path["lat"].to_numpy()
    path_lons = df_path["lon"].to_numpy()
    raw_lats = df_raw["lat"].to_numpy()
    raw_lons = df_raw["lon"].to_numpy()
    raw_src = df_raw["source"].to_numpy()
    raw_acc = df_raw["accuracy_m"].to_numpy()

    routes: list[dict[str, Any]] = []
    source_counts = {"raw_gps_enriched": 0, "timeline_path": 0, "endpoints_only": 0}
    total_reconstructed_km = 0.0
    total_points = 0
    pad = timedelta(minutes=2)

    for idx, row in df_act.iterrows():
        t0 = (row["start_dt"] - pad).timestamp()
        t1 = (row["end_dt"] + pad).timestamp()
        t_start = row["start_dt"].timestamp()
        t_end = row["end_dt"].timestamp()

        pts: list[tuple[float, float, float]] = [(row["start_lat"], row["start_lon"], t_start)]

        # Prefer high-accuracy GPS rawSignals inside the window when dense enough
        r_mask = (raw_ts >= t0) & (raw_ts <= t1) & (raw_acc <= 65.0)
        p_mask = (path_ts >= t0) & (path_ts <= t1)

        r_idx = np.where(r_mask)[0]
        p_idx = np.where(p_mask)[0]

        if len(r_idx) >= 5:
            # Combine raw GPS with timelinePath if raw covers the trip well
            source_label = "raw_gps_enriched"
            for i in r_idx:
                if raw_src[i] == "GPS" or raw_acc[i] <= 40.0:
                    pts.append((float(raw_lats[i]), float(raw_lons[i]), float(raw_ts[i])))
            for i in p_idx:
                pts.append((float(path_lats[i]), float(path_lons[i]), float(path_ts[i])))
        elif len(p_idx) >= 1:
            source_label = "timeline_path"
            for i in p_idx:
                pts.append((float(path_lats[i]), float(path_lons[i]), float(path_ts[i])))
        else:
            source_label = "endpoints_only"

        pts.append((row["end_lat"], row["end_lon"], t_end))
        pts.sort(key=lambda x: x[2])

        max_spd = 260.0 if row["mode"] == "IN_TRAIN" else 180.0
        filtered = deduplicate_and_filter_spikes(pts, min_step_m=15.0, max_speed_kmh=max_spd)
        coords_2d = smooth_polyline([(p[0], p[1]) for p in filtered], window=3)

        # Compute reconstructed path distance
        rec_km = 0.0
        for a, b in zip(coords_2d[:-1], coords_2d[1:]):
            rec_km += haversine_km(a[0], a[1], b[0], b[1])

        source_counts[source_label] += 1
        total_reconstructed_km += rec_km
        total_points += len(coords_2d)

        routes.append(
            {
                "route_id": int(idx),
                "mode": row["mode"],
                "color": MODE_COLORS.get(row["mode"], MODE_COLORS["UNKNOWN"]),
                "start_time": row["start_time"],
                "end_time": row["end_time"],
                "duration_s": round(float(row["duration_s"]), 1),
                "reported_km": round(float(row["distance_km"]), 3),
                "reconstructed_km": round(rec_km, 3),
                "point_count": len(coords_2d),
                "geometry_source": source_label,
                "coords": [[round(lat, 6), round(lon, 6)] for lat, lon in coords_2d],
            }
        )

    out_path = INTERMEDIATE_DIR / "routes.json"
    out_path.write_text(json.dumps(routes), encoding="utf-8")

    # Compute validation stats (no raw coordinates printed)
    reported_total = float(df_act["distance_km"].sum())
    by_mode_km: dict[str, float] = {}
    long_trips = []
    for r in routes:
        by_mode_km[r["mode"]] = round(by_mode_km.get(r["mode"], 0.0) + r["reconstructed_km"], 2)
        if r["reconstructed_km"] >= 20.0:
            long_trips.append(
                {
                    "route_id": r["route_id"],
                    "mode": r["mode"],
                    "date": r["start_time"][:10],
                    "km": round(r["reconstructed_km"], 1),
                    "points": r["point_count"],
                    "source": r["geometry_source"],
                }
            )
    long_trips.sort(key=lambda x: x["km"], reverse=True)

    validation = {
        "total_routes": len(routes),
        "total_points": total_points,
        "geometry_sources": source_counts,
        "reported_distance_km": round(reported_total, 2),
        "reconstructed_distance_km": round(total_reconstructed_km, 2),
        "reconstructed_by_mode_km": by_mode_km,
        "major_trips_over_20km_count": len(long_trips),
        "top_10_longest_trips": long_trips[:10],
    }
    (INTERMEDIATE_DIR / "routes_validation.json").write_text(
        json.dumps(validation, indent=2), encoding="utf-8"
    )
    return validation


if __name__ == "__main__":
    val = build_routes()
    print(json.dumps(val, indent=2))
