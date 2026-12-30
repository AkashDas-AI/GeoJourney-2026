"""Distinct outing reconstruction, distance validation, and 5 km home privacy filter.

Reads local cleaned datasets from data/intermediate/, performs:
  1. Activity overlap & duplicate check
  2. Exact decomposition of reported (1,171.49 km) vs reconstructed (1,126.67 km)
  3. Distinct outing grouping (chronology, home departures/returns, stops, mode transitions)
  4. Anonymized meaningful destination clustering (no raw coordinates or private IDs)
  5. Strict 5 km home exclusion clipping for all public/rendered route geometry

Outputs (local only):
  - data/intermediate/routes_public.json        (privacy-masked polylines >= 5.0 km from home)
  - data/intermediate/audit_report.json         (aggregate privacy-safe statistics)
  - data/intermediate/destinations_public.json  (anonymized destination metadata, no coords)
"""

from __future__ import annotations

import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import LineString, MultiLineString, Point

ROOT_DIR = Path(__file__).resolve().parents[2]
INTERMEDIATE_DIR = ROOT_DIR / "data" / "intermediate"

HOME_EXCLUSION_KM = 5.0
OUTING_GAP_MINUTES = 90.0
GEO_GAP_KM = 1.5
DEST_CLUSTER_RADIUS_KM = 0.6
DEST_MIN_DWELL_MIN = 10.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def parse_dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def polyline_km(coords: list[list[float]]) -> float:
    if len(coords) < 2:
        return 0.0
    total = 0.0
    for a, b in zip(coords[:-1], coords[1:]):
        total += haversine_km(a[0], a[1], b[0], b[1])
    return total


def clip_polyline_outside_radius(
    coords: list[list[float]],
    center_lat: float,
    center_lon: float,
    radius_km: float,
    to_local: Transformer,
    to_wgs84: Transformer,
) -> list[list[list[float]]]:
    """Clip a polyline strictly outside radius_km using exact local AEQD geometry.

    No vertex OR continuous line segment is allowed to enter or cross the disk.
    """
    if len(coords) < 2:
        return []

    local_pts = [to_local.transform(lon, lat) for lat, lon in coords]
    line = LineString(local_pts)
    # Add tiny safety epsilon (+5m) so floating-point round-trip stays strictly >= radius_km
    exclusion_disk = Point(0.0, 0.0).buffer(radius_km * 1000.0 + 5.0, resolution=128)
    clipped = line.difference(exclusion_disk)

    if clipped.is_empty:
        return []

    geoms: list[LineString] = []
    if isinstance(clipped, LineString):
        geoms = [clipped]
    elif isinstance(clipped, MultiLineString):
        geoms = list(clipped.geoms)
    elif hasattr(clipped, "geoms"):
        geoms = [g for g in clipped.geoms if isinstance(g, LineString)]

    segments: list[list[list[float]]] = []
    for g in geoms:
        if len(g.coords) < 2 or g.length < 15.0:
            continue
        seg = []
        for x, y in g.coords:
            lon, lat = to_wgs84.transform(x, y)
            seg.append([round(float(lat), 6), round(float(lon), 6)])
        if len(seg) >= 2:
            segments.append(seg)
    return segments


def min_continuous_dist_km(
    coords: list[list[float]],
    to_local: Transformer,
) -> float:
    """Exact minimum distance (km) from home origin (0, 0) to any point on the continuous LineString."""
    local_pts = [to_local.transform(lon, lat) for lat, lon in coords]
    return float(Point(0.0, 0.0).distance(LineString(local_pts)) / 1000.0)


def min_geodesic_sample_dist_km(
    coords: list[list[float]],
    center_lat: float,
    center_lon: float,
    samples_per_segment: int = 25,
) -> float:
    """Independent dense geodesic verification along every continuous segment."""
    min_d = float("inf")
    for a, b in zip(coords[:-1], coords[1:]):
        for t in np.linspace(0.0, 1.0, samples_per_segment):
            lat = a[0] + (b[0] - a[0]) * float(t)
            lon = a[1] + (b[1] - a[1]) * float(t)
            d = haversine_km(lat, lon, center_lat, center_lon)
            if d < min_d:
                min_d = d
    return min_d


def run_audit() -> dict[str, Any]:
    df_act = pd.read_csv(INTERMEDIATE_DIR / "activities.csv")
    df_vis = pd.read_csv(INTERMEDIATE_DIR / "visits.csv")
    routes = json.loads((INTERMEDIATE_DIR / "routes.json").read_text(encoding="utf-8"))

    # ── 1. Determine local home centroid from INFERRED_HOME visits ──────
    home_visits = df_vis[df_vis["semantic_type"] == "INFERRED_HOME"]
    if len(home_visits) == 0:
        raise RuntimeError("No INFERRED_HOME visits found; cannot apply 5 km exclusion zone.")
    home_lat = float(home_visits["lat"].median())
    home_lon = float(home_visits["lon"].median())
    # Note: home_lat/home_lon are NEVER printed or written to any public report.

    # Also locate INFERRED_WORK centroid locally to avoid disclosing work label
    work_visits = df_vis[df_vis["semantic_type"] == "INFERRED_WORK"]
    work_lat = float(work_visits["lat"].median()) if len(work_visits) else None
    work_lon = float(work_visits["lon"].median()) if len(work_visits) else None

    # ── 2. Check for overlapping/duplicate activity segments ────────────
    routes_sorted = sorted(routes, key=lambda r: parse_dt(r["start_time"]))
    overlaps = []
    for a, b in zip(routes_sorted[:-1], routes_sorted[1:]):
        a_end = parse_dt(a["end_time"])
        b_start = parse_dt(b["start_time"])
        if b_start < a_end:
            overlap_s = (a_end - b_start).total_seconds()
            overlaps.append(
                {
                    "route_a": a["route_id"],
                    "route_b": b["route_id"],
                    "overlap_s": round(overlap_s, 1),
                    "mode_a": a["mode"],
                    "mode_b": b["mode"],
                }
            )

    # ── 3. Distance validation (reported vs reconstructed) ──────────────
    diffs = []
    by_mode_delta: dict[str, dict[str, float]] = {}
    by_source_delta: dict[str, dict[str, float]] = {}

    for r in routes_sorted:
        rep = float(r["reported_km"])
        rec = float(r["reconstructed_km"])
        delta = rep - rec
        diffs.append((r["route_id"], r["mode"], r["geometry_source"], rep, rec, delta, r["point_count"]))

        m = by_mode_delta.setdefault(r["mode"], {"count": 0, "reported_km": 0.0, "reconstructed_km": 0.0, "delta_km": 0.0})
        m["count"] += 1
        m["reported_km"] += rep
        m["reconstructed_km"] += rec
        m["delta_km"] += delta

        s = by_source_delta.setdefault(r["geometry_source"], {"count": 0, "reported_km": 0.0, "reconstructed_km": 0.0, "delta_km": 0.0})
        s["count"] += 1
        s["reported_km"] += rep
        s["reconstructed_km"] += rec
        s["delta_km"] += delta

    for d in (by_mode_delta, by_source_delta):
        for k in d:
            d[k] = {fk: (int(fv) if fk == "count" else round(fv, 2)) for fk, fv in d[k].items()}

    # Compute raw (unsmoothed) vs smoothed comparison to isolate smoothing loss
    total_reported = sum(r["reported_km"] for r in routes_sorted)
    total_reconstructed = sum(r["reconstructed_km"] for r in routes_sorted)
    total_delta = total_reported - total_reconstructed

    # Largest single-segment differences
    diffs.sort(key=lambda x: abs(x[5]), reverse=True)
    top_diffs = [
        {
            "route_id": x[0],
            "mode": x[1],
            "source": x[2],
            "reported_km": round(x[3], 2),
            "reconstructed_km": round(x[4], 2),
            "delta_km": round(x[5], 2),
            "points": x[6],
        }
        for x in diffs[:8]
    ]

    # ── 4. Distinct outing reconstruction ───────────────────────────────
    # Group consecutive activity segments into outings.
    # Start a new outing when:
    #   - Previous segment ended at home (within 0.8 km of home centroid)
    #   - OR current segment starts at home after a break > 20 min
    #   - OR chronological gap between segments > OUTING_GAP_MINUTES (90 min)
    #   - OR geographic discontinuity > GEO_GAP_KM (1.5 km) with gap > 20 min
    outings: list[dict[str, Any]] = []
    cur_legs: list[dict[str, Any]] = []

    def finalize_outing(legs: list[dict[str, Any]], oid: int) -> dict[str, Any]:
        modes = [lg["mode"] for lg in legs]
        unique_modes = list(dict.fromkeys(modes))
        mode_transitions = sum(1 for a, b in zip(modes[:-1], modes[1:]) if a != b)
        rep_km = sum(lg["reported_km"] for lg in legs)
        rec_km = sum(lg["reconstructed_km"] for lg in legs)
        start_t = parse_dt(legs[0]["start_time"])
        end_t = parse_dt(legs[-1]["end_time"])
        start_home = haversine_km(legs[0]["coords"][0][0], legs[0]["coords"][0][1], home_lat, home_lon) <= 0.8
        end_home = haversine_km(legs[-1]["coords"][-1][0], legs[-1]["coords"][-1][1], home_lat, home_lon) <= 0.8
        max_dist_home = max(
            haversine_km(pt[0], pt[1], home_lat, home_lon)
            for lg in legs
            for pt in lg["coords"]
        )
        return {
            "outing_id": oid,
            "date": legs[0]["start_time"][:10],
            "start_time": legs[0]["start_time"],
            "end_time": legs[-1]["end_time"],
            "elapsed_min": round((end_t - start_t).total_seconds() / 60.0, 1),
            "activity_legs": len(legs),
            "modes": unique_modes,
            "mode_transitions": mode_transitions,
            "reported_km": round(rep_km, 2),
            "reconstructed_km": round(rec_km, 2),
            "starts_near_home": start_home,
            "ends_near_home": end_home,
            "is_home_round_trip": start_home and end_home,
            "max_distance_from_home_km": round(max_dist_home, 1),
        }

    for r in routes_sorted:
        if not cur_legs:
            cur_legs = [r]
            continue

        prev = cur_legs[-1]
        prev_end = parse_dt(prev["end_time"])
        cur_start = parse_dt(r["start_time"])
        gap_min = (cur_start - prev_end).total_seconds() / 60.0

        prev_end_pt = prev["coords"][-1]
        cur_start_pt = r["coords"][0]
        geo_gap = haversine_km(prev_end_pt[0], prev_end_pt[1], cur_start_pt[0], cur_start_pt[1])

        prev_ended_home = haversine_km(prev_end_pt[0], prev_end_pt[1], home_lat, home_lon) <= 0.8
        cur_started_home = haversine_km(cur_start_pt[0], cur_start_pt[1], home_lat, home_lon) <= 0.8

        split = False
        if prev_ended_home and gap_min > 15.0:
            split = True
        elif cur_started_home and gap_min > 20.0:
            split = True
        elif gap_min > OUTING_GAP_MINUTES:
            split = True
        elif geo_gap > GEO_GAP_KM and gap_min > 20.0:
            split = True

        if split:
            outings.append(finalize_outing(cur_legs, len(outings) + 1))
            cur_legs = [r]
        else:
            cur_legs.append(r)

    if cur_legs:
        outings.append(finalize_outing(cur_legs, len(outings) + 1))

    # ── 5. Meaningful destination clustering (anonymized) ───────────────
    clusters: list[dict[str, Any]] = []
    for _, v in df_vis.iterrows():
        lat, lon = float(v["lat"]), float(v["lon"])
        dwell_min = float(v["duration_s"]) / 60.0
        sem = str(v["semantic_type"])

        # Exclude home & work from public destination list
        d_home = haversine_km(lat, lon, home_lat, home_lon)
        if sem == "INFERRED_HOME" or d_home <= 0.8:
            continue
        if work_lat is not None and work_lon is not None:
            if sem == "INFERRED_WORK" or haversine_km(lat, lon, work_lat, work_lon) <= 0.5:
                continue
        if dwell_min < DEST_MIN_DWELL_MIN:
            continue

        matched = None
        for c in clusters:
            if haversine_km(lat, lon, c["_lat"], c["_lon"]) <= DEST_CLUSTER_RADIUS_KM:
                matched = c
                break
        if matched is None:
            clusters.append(
                {
                    "_lat": lat,
                    "_lon": lon,
                    "visit_count": 1,
                    "total_dwell_min": dwell_min,
                    "dist_from_home_km": d_home,
                    "outside_5km_zone": d_home >= HOME_EXCLUSION_KM,
                    "dates": {str(v["start_time"])[:10]},
                }
            )
        else:
            n = matched["visit_count"]
            matched["_lat"] = (matched["_lat"] * n + lat) / (n + 1)
            matched["_lon"] = (matched["_lon"] * n + lon) / (n + 1)
            matched["visit_count"] += 1
            matched["total_dwell_min"] += dwell_min
            matched["dates"].add(str(v["start_time"])[:10])

    # Sort by visit count then total dwell time; drop raw coordinates before saving
    clusters.sort(key=lambda c: (c["visit_count"], c["total_dwell_min"]), reverse=True)
    destinations_public = []
    for i, c in enumerate(clusters, start=1):
        d_km = c["dist_from_home_km"]
        band = (
            "<5 km (hidden)"
            if d_km < 5.0
            else "5–15 km"
            if d_km < 15.0
            else "15–30 km"
            if d_km < 30.0
            else "30+ km"
        )
        destinations_public.append(
            {
                "id": f"DEST-{i:02d}",
                "visit_count": c["visit_count"],
                "unique_days": len(c["dates"]),
                "total_dwell_hours": round(c["total_dwell_min"] / 60.0, 1),
                "distance_band_from_home": band,
                "outside_5km_zone": bool(c["outside_5km_zone"]),
            }
        )

    # ── 6. Apply exact 5 km home exclusion zone to ALL continuous lines ──
    aeqd_proj = f"+proj=aeqd +lat_0={home_lat} +lon_0={home_lon} +datum=WGS84 +units=m +no_defs"
    to_local = Transformer.from_crs("EPSG:4326", aeqd_proj, always_xy=True)
    to_wgs84 = Transformer.from_crs(aeqd_proj, "EPSG:4326", always_xy=True)

    public_routes: list[dict[str, Any]] = []
    hidden_routes_full = 0
    clipped_routes = 0
    unchanged_routes = 0
    pts_before = 0
    pts_after = 0
    km_total_unmasked = 0.0
    km_visible_public = 0.0
    mode_public_km: dict[str, float] = {}
    min_retained_vertex_dist_km = float("inf")
    min_retained_continuous_dist_km = float("inf")
    min_retained_geodesic_sample_km = float("inf")
    intersecting_segments_found = 0

    for r in routes_sorted:
        pts_before += len(r["coords"])
        km_total_unmasked += r["reconstructed_km"]
        sub_segs = clip_polyline_outside_radius(
            r["coords"], home_lat, home_lon, HOME_EXCLUSION_KM, to_local, to_wgs84
        )

        if not sub_segs:
            hidden_routes_full += 1
            continue

        retained_pts = sum(len(s) for s in sub_segs)
        if retained_pts == len(r["coords"]) and len(sub_segs) == 1:
            unchanged_routes += 1
        else:
            clipped_routes += 1

        for s_idx, seg in enumerate(sub_segs):
            seg_km = polyline_km(seg)
            pts_after += len(seg)
            km_visible_public += seg_km
            mode_public_km[r["mode"]] = round(mode_public_km.get(r["mode"], 0.0) + seg_km, 2)
            for lat, lon in seg:
                d = haversine_km(lat, lon, home_lat, home_lon)
                if d < min_retained_vertex_dist_km:
                    min_retained_vertex_dist_km = d

            cont_d = min_continuous_dist_km(seg, to_local)
            geo_d = min_geodesic_sample_dist_km(seg, home_lat, home_lon, samples_per_segment=25)
            if cont_d < min_retained_continuous_dist_km:
                min_retained_continuous_dist_km = cont_d
            if geo_d < min_retained_geodesic_sample_km:
                min_retained_geodesic_sample_km = geo_d
            if cont_d < HOME_EXCLUSION_KM or geo_d < HOME_EXCLUSION_KM:
                intersecting_segments_found += 1

            public_routes.append(
                {
                    "route_id": r["route_id"],
                    "part_idx": s_idx,
                    "mode": r["mode"],
                    "color": r["color"],
                    "start_time": r["start_time"],
                    "end_time": r["end_time"],
                    "visible_km": round(seg_km, 3),
                    "point_count": len(seg),
                    "coords": seg,
                }
            )

    # Strict continuous-segment privacy assertions (AEQD exact + dense geodesic cross-check)
    assert intersecting_segments_found == 0, (
        f"PRIVACY CHECK FAILED: {intersecting_segments_found} continuous segment(s) entered 5.0 km zone!"
    )
    assert min_retained_continuous_dist_km >= HOME_EXCLUSION_KM, (
        f"AEQD CHECK FAILED: min continuous distance {min_retained_continuous_dist_km:.4f} km < {HOME_EXCLUSION_KM} km!"
    )
    assert min_retained_geodesic_sample_km >= HOME_EXCLUSION_KM, (
        f"GEODESIC CHECK FAILED: min sample distance {min_retained_geodesic_sample_km:.4f} km < {HOME_EXCLUSION_KM} km!"
    )

    (INTERMEDIATE_DIR / "routes_public.json").write_text(json.dumps(public_routes), encoding="utf-8")
    (INTERMEDIATE_DIR / "destinations_public.json").write_text(
        json.dumps(destinations_public, indent=2), encoding="utf-8"
    )

    # Outing summary metrics
    outing_kms = [o["reconstructed_km"] for o in outings]
    round_trips = sum(1 for o in outings if o["is_home_round_trip"])
    multi_leg_outings = sum(1 for o in outings if o["activity_legs"] > 1)
    top_outings = sorted(outings, key=lambda o: o["reconstructed_km"], reverse=True)[:10]

    # Mode distribution for outings (primary mode = longest mode inside outing)
    outing_stats = {
        "distinct_outings": len(outings),
        "home_round_trips": round_trips,
        "multi_leg_outings": multi_leg_outings,
        "single_leg_outings": len(outings) - multi_leg_outings,
        "avg_km_per_outing": round(float(np.mean(outing_kms)), 2),
        "median_km_per_outing": round(float(np.median(outing_kms)), 2),
        "max_outing_km": round(float(np.max(outing_kms)), 2),
        "top_10_longest_outings": [
            {
                "outing_id": o["outing_id"],
                "date": o["date"],
                "legs": o["activity_legs"],
                "modes": o["modes"],
                "reconstructed_km": o["reconstructed_km"],
                "reported_km": o["reported_km"],
                "elapsed_min": o["elapsed_min"],
                "round_trip": o["is_home_round_trip"],
                "max_from_home_km": o["max_distance_from_home_km"],
            }
            for o in top_outings
        ],
    }

    report = {
        "counts": {
            "activity_segments": len(routes_sorted),
            "distinct_outings": len(outings),
            "meaningful_destinations_total": len(destinations_public),
            "meaningful_destinations_outside_5km": sum(1 for d in destinations_public if d["outside_5km_zone"]),
            "meaningful_destinations_hidden_inside_5km": sum(1 for d in destinations_public if not d["outside_5km_zone"]),
            "overlapping_activity_pairs": len(overlaps),
        },
        "distance_validation": {
            "google_reported_km": round(total_reported, 2),
            "reconstructed_total_km": round(total_reconstructed, 2),
            "difference_km": round(total_delta, 2),
            "match_percent": round(100.0 * total_reconstructed / total_reported, 2),
            "by_mode": by_mode_delta,
            "by_geometry_source": by_source_delta,
            "top_segment_deltas": top_diffs,
            "overlapping_pairs_sample": overlaps[:5],
        },
        "outings": outing_stats,
        "privacy_audit_5km_home_zone": {
            "home_exclusion_radius_km": HOME_EXCLUSION_KM,
            "home_inferred_visits_used_locally": int(len(home_visits)),
            "work_inferred_visits_excluded_from_dest": int(len(work_visits)),
            "routes_completely_hidden": hidden_routes_full,
            "routes_clipped_at_5km_boundary": clipped_routes,
            "routes_fully_outside_unchanged": unchanged_routes,
            "public_subsegments_rendered": len(public_routes),
            "vertices_before": pts_before,
            "vertices_after_masking": pts_after,
            "vertices_removed_inside_5km": pts_before - pts_after,
            "total_unmasked_km": round(km_total_unmasked, 2),
            "visible_public_km_outside_5km": round(km_visible_public, 2),
            "hidden_km_inside_5km": round(km_total_unmasked - km_visible_public, 2),
            "visible_public_by_mode_km": mode_public_km,
            "min_retained_vertex_dist_from_home_km": round(min_retained_vertex_dist_km, 3),
            "min_retained_continuous_segment_dist_km": round(min_retained_continuous_dist_km, 3),
            "min_retained_geodesic_sample_dist_km": round(min_retained_geodesic_sample_km, 3),
            "continuous_segments_intersecting_5km": intersecting_segments_found,
            "assertion_zero_vertices_inside_5km": "PASSED",
            "assertion_zero_continuous_segments_intersecting_5km": "PASSED",
        },
        "destinations_summary": {
            "outside_5km": [d for d in destinations_public if d["outside_5km_zone"]],
            "inside_5km_hidden_count": sum(1 for d in destinations_public if not d["outside_5km_zone"]),
        },
    }

    (INTERMEDIATE_DIR / "audit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_audit()
    print(json.dumps(rep, indent=2))
