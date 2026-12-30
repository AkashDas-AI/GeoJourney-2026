# Geospatial Processing and Route Reconstruction

## Modules Involved

- **Parsing & Spatial Summary:** [parse_timeline.py](file:///d:/Google%20Trips%202026%20video/src/processing/parse_timeline.py)
- **Route Reconstruction:** [reconstruct.py](file:///d:/Google%20Trips%202026%20video/src/routing/reconstruct.py)
- **Outing Grouping & Distance Audit:** [audit_journeys.py](file:///d:/Google%20Trips%202026%20video/src/routing/audit_journeys.py)

---

## Coordinate Parsing and Geodesic Math

- **Degree-Symbol Parser (`parse_latlng`):** Extracts `(lat, lon)` floats via regex `(-?\d+(?:\.\d+)?)\s*°?\s*,\s*(-?\d+(?:\.\d+)?)\s*°?` and validates bounds (`[-90, 90]`, `[-180, 180]`). Handles both camelCase `latLng` (`semanticSegments`) and PascalCase `LatLng` (`rawSignals.position`).
- **Great-Circle Distance (`haversine_km`):** Uses spherical Earth mean radius `R = 6,371.0088 km` for consistent step filtering, polyline length calculation, outing gap checks, and geodesic privacy verification.
- **Web Mercator Projection (`latlon_to_tile_xy`, `meters_per_pixel`):** Maps WGS84 coordinates into XYZ tile coordinates and calculates exact ground resolution per pixel at the region's mid-latitude.

### Regional Spatial Span & Zoom Selection

Computed locally from all cleaned points (`bbox_local.json` and `summary.json`):

| Metric | Value |
| :--- | :--- |
| Full bounding-box span | **`24.26 km` wide × `58.46 km` tall** (naturally vertical!) |
| Core travel region (`p01–p99`) | **`11.34 km` wide × `30.67 km` tall** |
| Recommended overview zoom | **`z11`** (`70.3 m/px`) |
| Recommended core zoom | **`z12`** (`35.1 m/px`) |
| Hero corridor close-up zoom | **`z13`** (`~17.6 m/px`) |
| Filtered raw altitude range | `min -234.0 m`, `median -13.9 m`, `max 8.0 m` |

---

## Route Reconstruction Algorithm (`reconstruct.py`)

For each of the `223` activity segments sorted chronologically:

1. **Temporal Window Matching:** Opens a window of `[start_time - 2 min, end_time + 2 min]` around the activity endpoints.
2. **Source Selection:**
   - If `≥5` accurate raw position fixes exist (`accuracyMeters <= 65 m`, preferring `GPS` or `WIFI <= 40 m`), combines them with `timelinePath` points (`geometry_source = "raw_gps_enriched"` — `60` routes).
   - Otherwise uses `timelinePath` points (`geometry_source = "timeline_path"` — `163` routes).
   - Result: **`0` endpoints-only routes** (all `223` legs have real intermediate geometry).
3. **Deduplication & Spike Filtering (`deduplicate_and_filter_spikes`):**
   - Drops consecutive points closer than **`15.0 m`**.
   - Drops teleport spikes exceeding **`260 km/h`** (`IN_TRAIN`) or **`180 km/h`** (all other modes) for jumps `>0.5 km`.
   - Always retains the final endpoint.
4. **Endpoint-Pinned Smoothing (`smooth_polyline`):** Applies a `3`-point moving average to interior vertices while pinning start and end points.
5. **Result:** `223` reconstructed polylines totaling `1,472` vertices and **`1,126.67 km`**.

---

## Distance Validation (`1,171.49 km` vs. `1,126.67 km`)

- **Overlap Check:** **`0` overlapping activity pairs** — no double-counting between segments.
- **Google-reported `distanceMeters` total:** `1,171.49 km`
- **Reconstructed polyline total:** `1,126.67 km` (**`96.17%` match**)
- **Total difference:** **`44.82 km` (`3.83%`)**

### Breakdown by Mode

| Mode | Segments | Google Reported (`km`) | Reconstructed (`km`) | Delta (`km`) |
| :--- | ---: | ---: | ---: | ---: |
| `IN_TRAIN` | `55` | `858.32` | `833.92` | `24.41` |
| `MOTORCYCLING` | `75` | `164.83` | `151.04` | `13.80` |
| `IN_PASSENGER_VEHICLE` | `40` | `105.40` | `101.43` | `3.98` |
| `WALKING` | `46` | `29.94` | `28.21` | `1.73` |
| `CYCLING` | `7` | `13.00` | `12.08` | `0.91` |

### Breakdown by Geometry Source

| Source | Segments | Reported (`km`) | Reconstructed (`km`) | Delta (`km`) |
| :--- | ---: | ---: | ---: | ---: |
| `timeline_path` | `163` | `762.42` | `737.23` | `25.19` |
| `raw_gps_enriched` | `60` | `409.07` | `389.44` | `19.63` |

### Cause of the Delta

Chord simplification between sparse waypoints along curved rail/road alignments and light smoothing account for the small negative delta. Three single legs alone contribute `19.95 km` (`44.5%` of the total `44.82 km` difference):
- Route `#211` (`IN_TRAIN`, `9` pts): `34.38` vs. `22.50 km` (`11.88 km` delta)
- Route `#101` (`MOTORCYCLING`, `9` pts): `20.71` vs. `15.55 km` (`5.16 km` delta)
- Route `#220` (`MOTORCYCLING`, `24` pts): `5.21` vs. `2.30 km` (`2.91 km` delta)

---

## Distinct Outing Reconstruction (`audit_journeys.py`)

Raw activity segments represent individual transport legs, not independent outings. Consecutive segments are grouped into a new outing whenever **any** of these rules trigger:

1. Previous leg ended near home (`≤0.8 km` from local home centroid) and gap **`>15 min`**.
2. Current leg starts near home (`≤0.8 km`) and gap **`>20 min`**.
3. Chronological gap **`>90 min`** (`OUTING_GAP_MINUTES`).
4. Geographic discontinuity **`>1.5 km`** (`GEO_GAP_KM`) with gap **`>20 min`**.

### Outing Summary

| Metric | Value |
| :--- | ---: |
| **Total distinct outings** | **`73`** |
| **Home round trips** | `47` |
| **Multi-leg outings** | `51` |
| **Single-leg outings** | `22` |
| **Average / median distance per outing** | `15.43 km` / `8.88 km` |
| **Longest distinct outing** | **`105.77 km`** (`2026-12-02`, `6` legs, `3` modes, `38.3 km` max from home) |

### Meaningful Destination Clustering

Non-home (`>0.8 km`), non-work (`>0.5 km`) visits lasting **`≥10 minutes`** are greedily clustered within **`0.6 km`** radius. Raw cluster centroids are dropped before saving `destinations_public.json`.

- **Total meaningful destinations:** `29`
- **Public (`≥5 km` from home):** `22`
- **Hidden (`<5 km` from home):** `7`
