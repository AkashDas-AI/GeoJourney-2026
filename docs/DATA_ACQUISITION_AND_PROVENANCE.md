# Data Acquisition and Provenance

## Original Export Procedure (Android Device)

The input dataset `Timeline.json` was exported directly from Google Maps Timeline on an Android device using the on-device Timeline export flow:

1. Opened **Settings** on the Android device.
2. Navigated to **Location → Location Services → Timeline**.
3. Selected the **Google account** associated with Google Maps Timeline.
4. Selected **Export Timeline Data**.
5. Tapped **Continue** to confirm and generate the JSON export file.
6. Placed the resulting **`Timeline.json`** file directly into the workspace root: `D:\Google Trips 2026 video\Timeline.json`.

> **Read-Only Guarantee:** Throughout the entire development, auditing, previewing, and rendering lifecycle, `Timeline.json` remained strictly read-only and untouched at **`15,110,100` bytes** (~`14.4 MB`).

---

## Exported Schema Analysis

`Timeline.json` uses Google's newer on-device Timeline JSON format containing **three top-level keys**:

| Top-Level Key | Type | Record Count | Date Range (`+05:30`) | Purpose |
| :--- | :--- | ---: | :--- | :--- |
| `semanticSegments` | `list` | `1,333` | `2026-10-01` → `2026-12-30` | Interpreted visits, activity legs, and sampled `timelinePath` sequences |
| `rawSignals` | `list` | `31,129` | `2026-11-30` → `2026-12-30` | Device-level position fixes, activity recognition records, and Wi-Fi scans |
| `userLocationProfile` | `dict` | `2` keys | Aggregate profile | `frequentPlaces` (`14` entries) and `persona.travelModeAffinities` (`5` modes) |

### `semanticSegments` Breakdown

Monthly distribution: **October 2026:** `442`, **November 2026:** `430`, **December 2026:** `461`.

- **`timelinePath` (`915` segments, `11,726` points):** Contains `point` (degree-symbol coordinate string) and `time` (ISO-8601).
- **`activity` (`223` segments):** Contains `start.latLng`, `end.latLng`, `distanceMeters`, `probability`, `topCandidate.{type, probability}`, and optional `parking` (`40` segments).
  - Modes: `MOTORCYCLING` (`75`), `IN_TRAIN` (`55`), `WALKING` (`46`), `IN_PASSENGER_VEHICLE` (`40`), `CYCLING` (`7`).
- **`visit` (`195` segments):** Contains `hierarchyLevel`, `probability`, and `topCandidate.{placeId, placeLocation.latLng, semanticType, probability}`.
  - Semantic types: `UNKNOWN` (`159`), `INFERRED_WORK` (`26`), `INFERRED_HOME` (`10`).

### `rawSignals` Breakdown

Monthly distribution: **November 2026:** `187`, **December 2026:** `30,942`.

- **`position` (`9,664`):** Contains **`LatLng`** *(note PascalCase vs. camelCase `latLng` in `semanticSegments`)*, `accuracyMeters`, `altitudeMeters` (`9,313`), `speedMetersPerSecond` (`9,313`), `source`, and `timestamp`.
  - Sources: `WIFI` (`5,622`), `GPS` (`3,520`), `WIFI_ONLY` (`351`), `CELL` (`148`), `UNKNOWN` (`23`).
- **`activityRecord` (`8,857`):** Timestamped probable activity confidence arrays (not needed for geometry rendering).
- **`wifiScan` (`12,608`):** Raw nearby Wi-Fi MAC addresses and RSSI values (**intentionally ignored and stripped** during parsing).

### Coordinate Format Note

All coordinates in `Timeline.json` use degree-symbol strings (e.g., `"<lat>°, <lng>°"`), parsed locally with the regex `_COORD_RE` in `src/processing/parse_timeline.py`.

---

## Data Tier Separation and Provenance Chain

To prevent accidental leakage of private location data and maintain clear lineage, the project separates data into five strict tiers:

| Tier | Location | Contents | Git Status | Used For |
| :--- | :--- | :--- | :--- | :--- |
| **1. Original Source** | `Timeline.json` | Unmodified Android export including raw signals & Wi-Fi scans | Ignored | Read-only input to `parse_timeline.py` |
| **2. Intermediate Processed** | `data/intermediate/activities.csv`, `visits.csv`, `timeline_path.csv`, `raw_positions.csv`, `bbox_local.json`, `routes.json` | Cleaned, normalized, spike-filtered, unmasked local datasets (Wi-Fi MACs removed) | Ignored | Input to `reconstruct.py` & `audit_journeys.py` |
| **3. Privacy-Masked Public** | `data/intermediate/routes_public.json`, `destinations_public.json`, `audit_report.json`, `summary.json`, `routes_validation.json` | Exact `5.0 km` home-excluded geometry, anonymized destination IDs, aggregate stats | Ignored (local) | **Only** source fed into preview & video renderers |
| **4. Preview & QA Assets** | `outputs/previews/*.png`, `logs/render_qa_frames/*.png` | Static `1080 × 1920` visual verification stills | Ignored | Design approval & post-render visual QA |
| **5. Final Deliverable** | `outputs/final/google_maps_timeline_2026.mp4` | Rendered `52.00 s` vertical H.264 MP4 | Ignored | Final shareable video |

---

## Privacy Safeguards During Data Handling

- `wifiScan` records (MAC addresses and RSSI) are never written to any intermediate file.
- `placeId` values and `userLocationProfile.frequentPlaces` are excluded from public route and destination outputs.
- Home centroid coordinates are computed solely **in memory** inside `audit_journeys.py` and are never printed to stdout, logs, reports, or documentation.
- Satellite and terrain tile requests use only coarse rounded regional XYZ tile indices cached locally in `data/tiles_cache/` — never individual trip points, stops, or timestamps.
