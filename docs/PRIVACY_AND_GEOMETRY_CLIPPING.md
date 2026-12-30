# Privacy and Continuous Geometry Clipping

## Design Goal

Ensure that **no private home location, home-vicinity street geometry, or inferred work stop** is disclosed in any rendered preview frame or the final MP4 video. A vertex-only filter is insufficient because a straight line segment connecting two points outside a circle can still cut straight across the interior of that circle.

---

## Local Home & Work Identification

Implemented inside [audit_journeys.py](file:///d:/Google%20Trips%202026%20video/src/routing/audit_journeys.py):

- Computes the **home centroid** in memory as the median `(lat, lon)` of the **`10` `INFERRED_HOME`** visits in `visits.csv`.
- Computes the **work centroid** in memory as the median `(lat, lon)` of the **`26` `INFERRED_WORK`** visits to exclude them from public destinations.
- **Neither centroid is ever printed to stdout, logged, written to JSON, or included in documentation.**

---

## Exact Continuous-Line Clipping (`pyproj` + `Shapely`)

To achieve sub-meter geometric precision around the exclusion boundary:

1. **Local Azimuthal Equidistant Projection (`+proj=aeqd`):**
   ```text
   +proj=aeqd +lat_0=<home_lat> +lon_0=<home_lon> +datum=WGS84 +units=m +no_defs
   ```
   Distances and bearings from the home origin `(0, 0)` are exact in meters.
2. **Circular Exclusion Disk:**
   `Point(0.0, 0.0).buffer(5000.0 + 5.0, resolution=128)` — adds a **`+5 m` safety epsilon** so WGS84 round-trip rounding never dips below `5.000 km`.
3. **Boolean Geometry Difference:**
   `clipped = LineString(local_pts).difference(exclusion_disk)`
   - Splits any crossing polyline cleanly right at the exact `5.005 km` boundary.
   - Discards tiny degenerate fragments (`length < 15 m` or `< 2` vertices).
   - Transforms surviving outside-only sub-segments back to WGS84 (`round(6)` decimals) and stores them in `data/intermediate/routes_public.json`.

---

## Independent Dual Verification

Every retained sub-segment in `routes_public.json` must pass **both** independent assertions before the script exits:

1. **Exact AEQD Continuous Distance (`min_continuous_dist_km`):** Measures `Point(0, 0).distance(LineString(local_pts))` directly against the entire continuous line geometry.
2. **Dense Geodesic Sampling (`min_geodesic_sample_dist_km`):** Evaluates Haversine distance at **`25` evenly spaced sample points** along every line segment.

`render_video.py` also checks `assertion_zero_continuous_segments_intersecting_5km == "PASSED"` and `continuous_segments_intersecting_5km == 0` before encoding a single frame.

---

## Privacy Audit Results

From [audit_report.json](file:///d:/Google%20Trips%202026%20video/data/intermediate/audit_report.json):

| Metric | Result |
| :--- | :--- |
| Exclusion radius | `5.0 km` geodesic (`+5 m` buffer) |
| Activity legs input | `223` |
| Routes **completely hidden** (entirely inside `5 km`) | **`115`** |
| Routes **clipped & split** at `5 km` boundary | **`52`** |
| Routes **fully outside** (unchanged) | **`56`** |
| Public sub-segments rendered | **`110`** |
| Vertices before → after masking | `1,472` → **`678`** (`794` removed) |
| Total unmasked distance | `1,126.67 km` |
| Hidden distance inside `5 km` | **`363.31 km`** |
| **Visible public distance (`>5 km`)** | **`763.37 km`** |
| Continuous segments intersecting `5.0 km` | **`0`** |
| Min distance — retained vertices | **`5.004 km`** (`PASSED`) |
| Min distance — continuous `LineString` (AEQD) | **`5.005 km`** (`PASSED`) |
| Min distance — dense geodesic samples | **`5.004 km`** (`PASSED`) |

### Key Finding From Upgrading to Continuous-Segment Clipping

Upgrading from vertex-only dropping to exact Shapely AEQD clipping:
- Caught **`4` additional routes** whose endpoints lay outside `5 km` but whose connecting chord passed through the `5 km` home circle (`routes_fully_outside_unchanged` moved from `60` → `56`).
- Recovered the legitimate **`5 km → outer boundary`** portions of long boundary-crossing trips (`visible_public_km_outside_5km` corrected from `682.36 km` → **`763.37 km`**).

### Visible Public Distance by Transport Mode (`>5 km`)

| Mode | Exact (`km`) | Rounded Display | Share |
| :--- | ---: | ---: | ---: |
| Train (`IN_TRAIN`) | `632.89` | **`633 km`** | `82.9%` |
| Passenger Vehicle (`IN_PASSENGER_VEHICLE`) | `62.89` | **`63 km`** | `8.2%` |
| Motorcycling (`MOTORCYCLING`) | `56.30` | **`56 km`** | `7.4%` |
| Walking (`WALKING`) | `8.20` | **`8 km`** | `1.1%` |
| Cycling (`CYCLING`) | `3.07` | **`3 km`** | `0.4%` |
| **Total** | **`763.37`** *(sum of rounded mode values: `763 km`)* | **`763.4 KM`** | `100.0%` |
