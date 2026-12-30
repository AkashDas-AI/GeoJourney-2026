"""Local-only parser for Google Maps Timeline.json (on-device export format).

Reads Timeline.json strictly read-only, strips sensitive Wi-Fi MAC scans,
normalizes coordinate formats, and writes clean intermediate data to
data/intermediate/.
"""

from __future__ import annotations

import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
TIMELINE_PATH = ROOT_DIR / "Timeline.json"
INTERMEDIATE_DIR = ROOT_DIR / "data" / "intermediate"

_COORD_RE = re.compile(r"(-?\d+(?:\.\d+)?)\s*°?\s*,\s*(-?\d+(?:\.\d+)?)\s*°?")


def parse_latlng(value: str | None) -> tuple[float, float] | None:
    """Parse a Google Maps degree-symbol 'lat°, lng°' string into floats."""
    if not isinstance(value, str):
        return None
    m = _COORD_RE.search(value)
    if not m:
        return None
    lat, lng = float(m.group(1)), float(m.group(2))
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
        return None
    return lat, lng


def parse_iso(value: str | None) -> datetime | None:
    """Parse ISO-8601 timestamp string."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometers between two lat/lon points."""
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def latlon_to_tile_xy(lat: float, lon: float, z: int) -> tuple[float, float]:
    """Convert WGS84 lat/lon to fractional Web Mercator XYZ tile coordinates."""
    lat_rad = math.radians(max(min(lat, 85.05112878), -85.05112878))
    n = 2.0**z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n
    return x, y


def meters_per_pixel(lat: float, z: int) -> float:
    """Approximate Web Mercator ground resolution in meters/pixel at latitude."""
    return 156543.03392 * math.cos(math.radians(lat)) / (2.0**z)


def process_timeline(timeline_path: Path = TIMELINE_PATH) -> dict[str, Any]:
    """Parse Timeline.json into cleaned DataFrames and privacy-safe summary."""
    INTERMEDIATE_DIR.mkdir(parents=True, exist_ok=True)

    with timeline_path.open("r", encoding="utf-8") as f:
        raw = json.load(f)

    # 1. Extract semanticSegments
    activities: list[dict[str, Any]] = []
    visits: list[dict[str, Any]] = []
    path_points: list[dict[str, Any]] = []

    for idx, seg in enumerate(raw.get("semanticSegments", [])):
        st_str = seg.get("startTime")
        et_str = seg.get("endTime")
        st = parse_iso(st_str)
        et = parse_iso(et_str)
        if st is None or et is None:
            continue

        if "activity" in seg:
            act = seg["activity"]
            tc = act.get("topCandidate", {})
            sc = parse_latlng(act.get("start", {}).get("latLng"))
            ec = parse_latlng(act.get("end", {}).get("latLng"))
            if sc and ec:
                dist_m = float(act.get("distanceMeters") or 0.0)
                activities.append(
                    {
                        "segment_id": idx,
                        "start_time": st.isoformat(),
                        "end_time": et.isoformat(),
                        "duration_s": max(0.0, (et - st).total_seconds()),
                        "mode": tc.get("type", "UNKNOWN"),
                        "mode_prob": float(tc.get("probability") or 0.0),
                        "activity_prob": float(act.get("probability") or 0.0),
                        "distance_km": dist_m / 1000.0,
                        "start_lat": sc[0],
                        "start_lon": sc[1],
                        "end_lat": ec[0],
                        "end_lon": ec[1],
                    }
                )

        if "visit" in seg:
            vis = seg["visit"]
            tc = vis.get("topCandidate", {})
            cc = parse_latlng(tc.get("placeLocation", {}).get("latLng"))
            if cc:
                visits.append(
                    {
                        "segment_id": idx,
                        "start_time": st.isoformat(),
                        "end_time": et.isoformat(),
                        "duration_s": max(0.0, (et - st).total_seconds()),
                        "semantic_type": tc.get("semanticType", "UNKNOWN"),
                        "probability": float(vis.get("probability") or 0.0),
                        "hierarchy_level": int(vis.get("hierarchyLevel") or 0),
                        "lat": cc[0],
                        "lon": cc[1],
                    }
                )

        if "timelinePath" in seg and isinstance(seg["timelinePath"], list):
            for p_idx, pt in enumerate(seg["timelinePath"]):
                cc = parse_latlng(pt.get("point"))
                ts = parse_iso(pt.get("time"))
                if cc and ts:
                    path_points.append(
                        {
                            "segment_id": idx,
                            "point_idx": p_idx,
                            "timestamp": ts.isoformat(),
                            "lat": cc[0],
                            "lon": cc[1],
                        }
                    )

    # 2. Extract high-quality GPS/WIFI positions from rawSignals (ignore wifiScan MACs)
    raw_positions: list[dict[str, Any]] = []
    for sig in raw.get("rawSignals", []):
        pos = sig.get("position")
        if not pos:
            continue
        source = pos.get("source", "UNKNOWN")
        acc = float(pos.get("accuracyMeters") or 9999.0)
        # Keep only reasonably accurate fixes
        if source not in {"GPS", "WIFI", "WIFI_ONLY"} or acc > 150.0:
            continue
        cc = parse_latlng(pos.get("LatLng"))
        ts = parse_iso(pos.get("timestamp"))
        if cc and ts:
            raw_positions.append(
                {
                    "timestamp": ts.isoformat(),
                    "lat": cc[0],
                    "lon": cc[1],
                    "accuracy_m": acc,
                    "altitude_m": float(pos["altitudeMeters"])
                    if pos.get("altitudeMeters") is not None
                    else np.nan,
                    "speed_mps": float(pos["speedMetersPerSecond"])
                    if pos.get("speedMetersPerSecond") is not None
                    else np.nan,
                    "source": source,
                }
            )

    df_act = pd.DataFrame(activities).sort_values("start_time").reset_index(drop=True)
    df_vis = pd.DataFrame(visits).sort_values("start_time").reset_index(drop=True)
    df_path = pd.DataFrame(path_points).sort_values("timestamp").reset_index(drop=True)
    df_raw = pd.DataFrame(raw_positions).sort_values("timestamp").reset_index(drop=True)

    # Save cleaned local intermediate datasets (git-ignored)
    df_act.to_csv(INTERMEDIATE_DIR / "activities.csv", index=False)
    df_vis.to_csv(INTERMEDIATE_DIR / "visits.csv", index=False)
    df_path.to_csv(INTERMEDIATE_DIR / "timeline_path.csv", index=False)
    df_raw.to_csv(INTERMEDIATE_DIR / "raw_positions.csv", index=False)

    # Compute privacy-safe aggregate spatial stats (no raw coordinates printed)
    all_lats = np.concatenate(
        [
            df_path["lat"].to_numpy(),
            df_vis["lat"].to_numpy(),
            df_act["start_lat"].to_numpy(),
            df_act["end_lat"].to_numpy(),
        ]
    )
    all_lons = np.concatenate(
        [
            df_path["lon"].to_numpy(),
            df_vis["lon"].to_numpy(),
            df_act["start_lon"].to_numpy(),
            df_act["end_lon"].to_numpy(),
        ]
    )

    # Use full range and 1st–99th percentile to detect outliers vs core travel region
    min_lat, max_lat = float(all_lats.min()), float(all_lats.max())
    min_lon, max_lon = float(all_lons.min()), float(all_lons.max())
    p01_lat, p99_lat = float(np.percentile(all_lats, 1)), float(np.percentile(all_lats, 99))
    p01_lon, p99_lon = float(np.percentile(all_lons, 1)), float(np.percentile(all_lons, 99))
    mid_lat = (min_lat + max_lat) / 2.0

    full_height_km = haversine_km(min_lat, min_lon, max_lat, min_lon)
    full_width_km = haversine_km(mid_lat, min_lon, mid_lat, max_lon)
    core_height_km = haversine_km(p01_lat, p01_lon, p99_lat, p01_lon)
    core_width_km = haversine_km((p01_lat + p99_lat) / 2.0, p01_lon, (p01_lat + p99_lat) / 2.0, p99_lon)

    # Distance breakdown by activity mode
    mode_summary = (
        df_act.groupby("mode")["distance_km"]
        .agg(["count", "sum", "mean", "max"])
        .sort_values("sum", ascending=False)
        .round(2)
        .to_dict(orient="index")
    )

    # Estimate zoom levels where full region fits inside ~1080x1920 vertical frame
    def fit_zoom(span_min_lat: float, span_max_lat: float, span_min_lon: float, span_max_lon: float) -> int:
        for z in range(15, 0, -1):
            x0, y0 = latlon_to_tile_xy(span_max_lat, span_min_lon, z)
            x1, y1 = latlon_to_tile_xy(span_min_lat, span_max_lon, z)
            px_w = abs(x1 - x0) * 256.0
            px_h = abs(y1 - y0) * 256.0
            if px_w <= 960 and px_h <= 1550:
                return z
        return 1

    overview_zoom = fit_zoom(min_lat, max_lat, min_lon, max_lon)
    core_zoom = fit_zoom(p01_lat, p99_lat, p01_lon, p99_lon)

    # Save exact bbox only locally for tile fetching (never printed to stdout)
    bbox_local = {
        "full": {
            "min_lat": min_lat,
            "max_lat": max_lat,
            "min_lon": min_lon,
            "max_lon": max_lon,
        },
        "core_p01_p99": {
            "min_lat": p01_lat,
            "max_lat": p99_lat,
            "min_lon": p01_lon,
            "max_lon": p99_lon,
        },
    }
    (INTERMEDIATE_DIR / "bbox_local.json").write_text(
        json.dumps(bbox_local, indent=2), encoding="utf-8"
    )

    summary = {
        "counts": {
            "activities": int(len(df_act)),
            "visits": int(len(df_vis)),
            "timeline_path_points": int(len(df_path)),
            "raw_positions_filtered": int(len(df_raw)),
        },
        "date_range": {
            "start": df_path["timestamp"].min(),
            "end": df_path["timestamp"].max(),
        },
        "total_activity_distance_km": round(float(df_act["distance_km"].sum()), 2),
        "mode_breakdown": mode_summary,
        "spatial_span_km": {
            "full_width_km": round(full_width_km, 2),
            "full_height_km": round(full_height_km, 2),
            "core_p01_p99_width_km": round(core_width_km, 2),
            "core_p01_p99_height_km": round(core_height_km, 2),
        },
        "recommended_zoom": {
            "full_overview_z": overview_zoom,
            "core_region_z": core_zoom,
            "full_overview_m_per_px": round(meters_per_pixel(mid_lat, overview_zoom), 1),
            "core_region_m_per_px": round(meters_per_pixel(mid_lat, core_zoom), 1),
        },
        "altitude_stats_m": {
            "min": round(float(df_raw["altitude_m"].min()), 1) if df_raw["altitude_m"].notna().any() else None,
            "max": round(float(df_raw["altitude_m"].max()), 1) if df_raw["altitude_m"].notna().any() else None,
            "median": round(float(df_raw["altitude_m"].median()), 1) if df_raw["altitude_m"].notna().any() else None,
        },
    }
    (INTERMEDIATE_DIR / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    result = process_timeline()
    print(json.dumps(result, indent=2))
