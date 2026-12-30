# GeoJourney-2026

A local-first Python pipeline that converts an Android Google Maps Timeline export (`Timeline.json`) into a vertical, dark satellite-map animation with 3D terrain hillshade relief, smooth camera tracking, and continuous geometric privacy masking.

![Python](https://img.shields.io/badge/Python-3.11.0-3776AB?logo=python&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-2.4.6-013243?logo=numpy&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.3.3-150458?logo=pandas&logoColor=white)
![Shapely](https://img.shields.io/badge/Shapely-2.2.0-2E7D32)
![PyProj](https://img.shields.io/badge/PyProj-3.7.2-1565C0)
![Matplotlib](https://img.shields.io/badge/Matplotlib-3.11.2-11557C)
![Pillow](https://img.shields.io/badge/Pillow-11.3.0-4B8BBE)
![ImageIO](https://img.shields.io/badge/ImageIO-2.39.0-6A1B9A)
![FFmpeg](https://img.shields.io/badge/FFmpeg-9.0.2_(bundled)-007808?logo=ffmpeg&logoColor=white)
![JSON](https://img.shields.io/badge/Input-Timeline.json-424242?logo=json&logoColor=white)
![Geospatial](https://img.shields.io/badge/Domain-Geospatial_Analysis-00838F)
![Satellite](https://img.shields.io/badge/Basemap-Sentinel--2_Cloudless-0D47A1)
![Privacy](https://img.shields.io/badge/Privacy-5_km_AEQD_Clipping-2E7D32)
![Video](https://img.shields.io/badge/Output-1080x1920_30fps_H.264-B71C1C)

---

## Table of Contents

- [Project Demo](#project-demo)
- [Visual Gallery](#visual-gallery)
- [Project Overview](#project-overview)
- [Motivation](#motivation)
- [Objectives](#objectives)
- [Key Features](#key-features)
- [Video Preview](#video-preview)
- [Technology Stack](#technology-stack)
- [Architecture Overview](#architecture-overview)
- [Repository Directory Structure](#repository-directory-structure)
- [Data Provenance and Google Maps Timeline Export](#data-provenance-and-google-maps-timeline-export)
- [Data Processing Pipeline](#data-processing-pipeline)
- [Journey and Route Reconstruction](#journey-and-route-reconstruction)
- [Geospatial Processing](#geospatial-processing)
- [Privacy Protection and 5 km Geometry Clipping](#privacy-protection-and-5-km-geometry-clipping)
- [Satellite Imagery and Terrain Rendering](#satellite-imagery-and-terrain-rendering)
- [Animation and Video Rendering](#animation-and-video-rendering)
- [Final Video Specifications](#final-video-specifications)
- [Installation and Environment Setup](#installation-and-environment-setup)
- [Dependencies](#dependencies)
- [Configuration](#configuration)
- [Execution Instructions](#execution-instructions)
- [Documentation Links](#documentation-links)
- [Privacy and Security Considerations](#privacy-and-security-considerations)
- [Known Limitations](#known-limitations)
- [Data Attribution and Acknowledgements](#data-attribution-and-acknowledgements)
- [Future Improvements](#future-improvements)
- [License](#license)

---

## Project Demo

**Somewhere Between Here and There | 2026**

A cinematic travel recap generated using GeoJourney-2026, transforming Google Maps Timeline data into a privacy-preserving geospatial visualization and animated travel video.

- **Watch on YouTube (Unlisted):** [https://youtube.com/shorts/N9Q2irFfBz8](https://youtube.com/shorts/N9Q2irFfBz8)

[![Somewhere Between Here and There 2026 Video Preview](images/01-final-video-preview.png)](https://youtube.com/shorts/N9Q2irFfBz8)

*Thumbnail extracted directly from frame 105 (3.5 s) of the rendered MP4 output. Click the image or link above to open the unlisted YouTube Short.*

---

## Visual Gallery

All visual evidence below is extracted from existing privacy-masked project outputs or generated programmatically from aggregate metadata. No raw Timeline records, exact private coordinates, or protected home/work locations are displayed.

| Preview | Asset | What It Demonstrates |
| :---: | :--- | :--- |
| ![Final Video Preview](images/01-final-video-preview.png) | `images/01-final-video-preview.png` | **Opening title frame** extracted from the final MP4 (`1080 x 1920`, scaled to `640 x 1138`), showing the dark satellite overview and `5 km` exclusion gap. |
| ![Route Overview](images/02-route-overview.png) | `images/02-route-overview.png` | **Complete privacy-masked route network** with the glassmorphic finale card summarizing `763.4 km` visible across all five transport modes (`633 / 63 / 56 / 8 / 3 km`). |
| ![Satellite and Terrain Rendering](images/05-terrain-satellite.png) | `images/05-terrain-satellite.png` | **Sentinel-2 Cloudless satellite imagery and Terrarium DEM relief** at `z13`, featuring the `33.7 km` longest visible train corridor and mandatory EOX/AWS attribution. |
| ![Rendered Animation Frame](images/06-rendered-frame.png) | `images/06-rendered-frame.png` | **Mid-journey rendered animation frame** (frame `600`, `20.0 s`) from the final MP4 showing progressive trail glow, pulsing white GPS marker, and live HUD (`356.2 KM`). |

### Technical Diagrams

![Privacy Exclusion Zone Continuous Geometry Clipping](images/03-privacy-clipping.png)
*`images/03-privacy-clipping.png`: Anonymized schematic illustrating local AEQD (`+proj=aeqd`) projection and Shapely `LineString.difference(disk)` clipping around the `5.0 km + 5 m` exclusion zone, including detection of chord-bisecting segments.*

![Chronological Activity Timeline Oct-Dec 2026](images/04-journey-timeline.png)
*`images/04-journey-timeline.png`: Daily stacked visible distance by transport mode and cumulative distance curve across Q4 2026 (`110` public sub-segments, `763.37 km` outside `5 km`).*

![GeoJourney-2026 System Architecture and Data Flow](images/07-project-architecture.png)
*`images/07-project-architecture.png`: End-to-end architecture mapping actual source modules from read-only `Timeline.json` ingestion through AEQD privacy clipping, offline tile caching, animation, and H.264 MP4 encoding.*

---

## Project Overview

GeoJourney-2026 transforms raw on-device location history exported from Google Maps Timeline into a 52-second vertical (`9:16`) MP4 video designed for mobile viewing. Every stage of data ingestion, cleaning, route reconstruction, outing grouping, privacy clipping, terrain hillshading, frame compositing, and H.264 video encoding executes locally in Python.

Verified project metrics for the Q4 2026 dataset (`2026-10-01` to `2026-12-30`, `+05:30`):

| Metric | Value |
| :--- | :--- |
| Input `semanticSegments` | `1,333` (`915` `timelinePath`, `223` `activity`, `195` `visit`) |
| Input `rawSignals` | `31,129` (`9,664` `position`, `8,857` `activityRecord`, `12,608` `wifiScan` ignored) |
| Activity segments | `223` (`0` overlapping pairs) |
| Distinct outings | `73` (`47` home round trips, `51` multi-leg, `22` single-leg) |
| Meaningful destinations | `29` total (`22` outside 5 km privacy zone, `7` hidden) |
| Google-reported distance | `1,171.49 km` |
| Reconstructed geometry distance | `1,126.67 km` (`96.17%` match) |
| Visible public distance (outside 5 km) | `763.37 km` across `110` clipped sub-segments |
| Final rendered video | `1080 x 1920`, `30 FPS`, `52.00 s` (`1,560` frames), H.264, `55.03 MB` |

---

## Motivation

Google's migration to on-device Timeline storage makes `Timeline.json` exports rich in personal travel history, but difficult to visualize safely without uploading sensitive GPS coordinates to third-party cloud editors or mapping APIs. GeoJourney-2026 solves this with a fully local, reproducible Python pipeline that produces documentary-style satellite visuals while keeping raw coordinates off external services and clipping sensitive home-area geometry before rendering.

---

## Objectives

- Keep the original `Timeline.json` export strictly read-only throughout every stage.
- Perform all parsing, cleaning, routing, privacy masking, and video rendering locally.
- Reconstruct accurate travel polylines and distinguish raw activity legs from independent outings.
- Apply mathematically exact continuous-line clipping around a 5 km home exclusion zone.
- Render real dark-graded satellite imagery blended with genuine 3D terrain relief rather than a flat vector map.
- Produce a high-compatibility vertical H.264 MP4 (`1080 x 1920`, `30 FPS`, ~`52 s`) using a bundled local FFmpeg binary.
- Document every technical decision, audit result, and processing stage thoroughly inside `docs/`.

---

## Key Features

- **Read-Only Local Ingestion:** Normalizes both camelCase (`latLng`) and PascalCase (`LatLng`) degree-symbol strings while discarding raw Wi-Fi MAC scans.
- **Route Reconstruction & Filtering:** Merges activity segments with `timelinePath` and accurate `rawSignals` GPS/Wi-Fi fixes, filters implausible speed spikes, and smooths interior vertices while pinning endpoints.
- **Distinct Outing Analysis:** Groups consecutive activity legs into independent outings using home departures/returns, chronological gaps, and geographic continuity.
- **Exact Continuous-Line Privacy Masking:** Uses `pyproj` local Azimuthal Equidistant (`+proj=aeqd`) projection and Shapely `LineString.difference(disk)` to clip polylines strictly outside a `5.0 km + 5 m` safety boundary, verified by dense geodesic sampling.
- **Satellite + 3D Terrain Basemap:** Composites cached EOX Sentinel-2 Cloudless imagery with decoded AWS Open Data Terrarium DEM elevation hillshading and dark cinematic grading.
- **4-Act Progressive Animation:** Smooth zoom transitions, arc-length progressive route drawing, low-pass camera tracking, pulsing white GPS marker, live HUD counter, and animated glassmorphic statistics card.
- **Bundled FFmpeg Encoding:** Encodes directly via `imageio-ffmpeg` (`libx264`, `yuv420p`, `CRF 18`, `-movflags +faststart`) with no system-wide FFmpeg installation required.

---

## Video Preview

The final rendered video (`outputs/final/google_maps_timeline_2026.mp4`, approximately `55.03 MB`) is intentionally excluded from Git via `.gitignore` because it exceeds GitHub's recommended `50 MB` file-size threshold.

The finished recap is hosted externally as an **unlisted YouTube Short**: [Somewhere Between Here and There | 2026](https://youtube.com/shorts/N9Q2irFfBz8). See the [Project Demo](#project-demo) and [Visual Gallery](#visual-gallery) sections above for the clickable preview and curated stills.

---

## Technology Stack

| Layer | Technology | Version | Purpose |
| :--- | :--- | :--- | :--- |
| Language | Python | `3.11.0` | Core pipeline and rendering |
| Numeric / Tabular | NumPy, Pandas | `2.4.6`, `2.3.3` | Vectorized math, hillshading, CSV processing |
| Geospatial | Shapely, PyProj | `2.2.0`, `3.7.2` | AEQD projection and exact geometry clipping |
| Visualization / Imaging | Matplotlib, Pillow | `3.11.2`, `11.3.0` | Diagnostic support, compositing, typography, glow |
| Video Encoding | ImageIO, `imageio-ffmpeg` | `2.39.0`, `0.8.2` | Frame streaming and bundled FFmpeg `9.0.2` (`libx264`) |
| Progress Reporting | `tqdm` | `4.70.2` | Console progress during frame rendering |
| Basemap Imagery | EOX Sentinel-2 Cloudless | `s2cloudless-2024_3857` | Real cloud-free satellite imagery (`~10 m/px`) |
| Elevation Data | AWS Open Data Terrain Tiles | Terrarium PNG | Global DEM for Lambertian 3D relief shading |

---

## Architecture Overview

GeoJourney-2026 is structured as a unidirectional modular pipeline that strictly separates private source data, intermediate cleaned data, privacy-masked public geometry, basemap compositing, and video rendering.

```mermaid
flowchart LR
    A["Timeline.json (Read-Only)"] --> B["parse_timeline.py"]
    B --> C["Intermediate CSVs + bbox_local.json"]
    C --> D["reconstruct.py"]
    D --> E["routes.json"]
    E --> F["audit_journeys.py"]
    C --> F
    F --> G["routes_public.json (5 km AEQD Clipped)"]
    H["config/video_config.json"] --> I["basemap.py + tiles_cache"]
    G --> J["preview_frames.py"]
    I --> J
    G --> K["render_video.py"]
    I --> K
    K --> L["google_maps_timeline_2026.mp4 (Excluded from Git)"]
```

Detailed module relationships and execution flow are documented in [docs/ARCHITECTURE_AND_DATA_FLOW.md](docs/ARCHITECTURE_AND_DATA_FLOW.md).

---

## Repository Directory Structure

```text
GeoJourney-2026/
├── .gitignore
├── README.md
├── requirements.txt
├── config/
│   └── video_config.json
├── docs/
│   ├── INDEX.md
│   ├── PROJECT_OVERVIEW.md
│   ├── DATA_ACQUISITION_AND_PROVENANCE.md
│   ├── ARCHITECTURE_AND_DATA_FLOW.md
│   ├── GEOSPATIAL_PROCESSING_AND_ROUTING.md
│   ├── PRIVACY_AND_GEOMETRY_CLIPPING.md
│   ├── BASEMAP_AND_TERRAIN_PIPELINE.md
│   ├── ANIMATION_AND_VIDEO_RENDERING.md
│   ├── ENVIRONMENT_AND_CONFIGURATION.md
│   ├── DEVELOPMENT_LOG_AND_DEBUGGING.md
│   └── QUALITY_ASSURANCE_AND_FINAL_OUTPUT.md
├── images/
│   └── .gitkeep
└── src/
    ├── __init__.py
    ├── processing/
    │   ├── __init__.py
    │   └── parse_timeline.py
    ├── routing/
    │   ├── __init__.py
    │   ├── reconstruct.py
    │   └── audit_journeys.py
    ├── animation/
    │   ├── __init__.py
    │   ├── basemap.py
    │   └── preview_frames.py
    └── rendering/
        ├── __init__.py
        └── render_video.py
```

Local-only directories excluded by `.gitignore` (not tracked in Git): `Timeline.json`, `data/intermediate/`, `data/tiles_cache/`, `outputs/previews/`, `outputs/final/`, `logs/`, and `.venv/`.

---

## Data Provenance and Google Maps Timeline Export

The source file `Timeline.json` was exported directly from an Android device using Google's on-device Timeline export flow:

1. Open **Settings**.
2. Navigate to **Location -> Location Services -> Timeline**.
3. Select the Google account associated with Google Maps Timeline.
4. Select **Export Timeline Data**.
5. Tap **Continue** to generate `Timeline.json`.

The exported file is placed in the repository root as a read-only input (`15,110,100` bytes). Full schema analysis and data tier separation are available in [docs/DATA_ACQUISITION_AND_PROVENANCE.md](docs/DATA_ACQUISITION_AND_PROVENANCE.md).

---

## Data Processing Pipeline

Implemented in `src/processing/parse_timeline.py`:

- Loads `Timeline.json` without modifying it.
- Extracts `activity`, `visit`, `timelinePath`, and filtered `rawSignals.position` entries (`GPS`, `WIFI`, `WIFI_ONLY` with `accuracyMeters <= 150 m`).
- Discards `wifiScan` MAC/RSSI records and `activityRecord` confidence arrays.
- Parses degree-symbol coordinate strings across both `latLng` and `LatLng` keys.
- Computes spatial bounds, vertical span (`24.26 km` wide by `58.46 km` tall), and recommended Web Mercator zoom levels (`z11` overview, `z12` core, `z13` hero close-up).

---

## Journey and Route Reconstruction

Implemented in `src/routing/reconstruct.py` and `src/routing/audit_journeys.py`:

- Combines each of the `223` activity segments with matching `timelinePath` and accurate `rawSignals` fixes within a `+/- 2 minute` window (`60` raw-GPS-enriched legs, `163` `timelinePath` legs, `0` endpoints-only legs).
- Removes near-duplicates (`< 15 m`) and teleport spikes (`> 260 km/h` train, `> 180 km/h` other modes).
- Applies 3-point moving-average smoothing to interior vertices while pinning start/end points.
- Groups consecutive legs into `73` distinct outings based on home departures/returns (`<= 0.8 km`), time gaps (`> 90 min` or `> 15 to 20 min` around home), and geographic discontinuities (`> 1.5 km`).
- Clusters non-home, non-work visits (`>= 10 min` dwell, `0.6 km` radius) into `29` meaningful destinations (`22` outside the 5 km privacy zone, `7` hidden).

### Distance Comparison

| Measurement | Distance |
| :--- | :--- |
| Google-reported `distanceMeters` (223 legs) | `1,171.49 km` |
| Reconstructed polyline geometry (223 legs) | `1,126.67 km` (`96.17%` match) |
| Difference | `44.82 km` (`3.83%`) |

**Why the distance differs:** Zero overlapping activity pairs exist, so there is no double-counting. The `44.82 km` negative delta results from chord simplification between sparse `timelinePath` waypoints on curved rail/road alignments and light moving-average smoothing. Just three segments account for `19.95 km` (`44.5%`) of the difference.

---

## Geospatial Processing

- Great-circle distances use the Haversine formula (`R = 6,371.0088 km`).
- Tile coordinates and pixel resolutions use Web Mercator (`EPSG:3857`).
- Privacy clipping transforms WGS84 coordinates (`EPSG:4326`) into a local Azimuthal Equidistant projection (`+proj=aeqd`) centered on the locally derived home centroid so distances and circular clipping are exact in meters.

---

## Privacy Protection and 5 km Geometry Clipping

Implemented in `src/routing/audit_journeys.py`:

- Identifies the home centroid strictly in memory from `10` `INFERRED_HOME` visits (never printed, logged, or stored in public outputs). Excludes `26` `INFERRED_WORK` visits from the destination list.
- Constructs a circular disk of radius `5,000 m + 5 m` safety buffer in local AEQD meters using Shapely.
- Performs `LineString.difference(exclusion_disk)` on every route so that neither vertices nor continuous connecting chords can cross inside the 5 km zone.
- Runs dual verification assertions before rendering:
  - Exact AEQD continuous distance: minimum **`5.005 km`** (`PASSED`).
  - Dense geodesic sampling (`25` samples/segment): minimum **`5.004 km`** (`PASSED`).
  - Continuous segments intersecting `5.0 km`: **`0`**.

Masking disposition across `223` activity legs: `115` completely hidden, `52` clipped at the boundary, `56` unchanged (`110` public sub-segments retained, `763.37 km` visible outside 5 km, `363.31 km` hidden inside 5 km).

### Visible Public Distance by Transport Mode (`> 5 km`)

| Mode | Exact (`km`) | Display | Color |
| :--- | :--- | :--- | :--- |
| Train (`IN_TRAIN`) | `632.89` | `633 km` | `#00E5FF` |
| Passenger Vehicle (`IN_PASSENGER_VEHICLE`) | `62.89` | `63 km` | `#FF2E88` |
| Motorcycling (`MOTORCYCLING`) | `56.30` | `56 km` | `#FF6D00` |
| Walking (`WALKING`) | `8.20` | `8 km` | `#A8FF35` |
| Cycling (`CYCLING`) | `3.07` | `3 km` | `#FFD600` |
| **Total** | **`763.37`** | **`763.4 KM`** | Sum of rounded modes: `763 km` |

---

## Satellite Imagery and Terrain Rendering

Implemented in `src/animation/basemap.py`:

- **Satellite:** EOX Sentinel-2 Cloudless (`s2cloudless-2024_3857`, `~10 m/px`, zoom `0` to `13`, no API key required). Chosen over NASA Blue Marble (`500 m/px`), which is too coarse for `z11` to `z13`.
- **Terrain DEM:** AWS Open Data Terrain Tiles (Terrarium PNG), decoded locally via `(R * 256 + G + B / 256) - 32768` and shaded with Lambertian hillshading (`azimuth = 315°`, `altitude = 38°`, `relief_strength = 0.40`).
- **Privacy-First Caching:** Fetches only coarse regional XYZ tile indices (`146` satellite + `146` terrain tiles, `6.51 MB` total) into `data/tiles_cache/`. All preview and video rendering executes offline.
- **Dark Cinematic Grading:** `brightness = 0.52`, `contrast = 1.20`, `saturation = 0.76`, cool obsidian tint `[0.90, 0.96, 1.08]`, and subtle radial vignette.

---

## Animation and Video Rendering

Implemented in `src/animation/preview_frames.py` and `src/rendering/render_video.py`:

1. **Act 1 (`0.0 to 6.5 s`, `z11`):** Opening overview push-in with title typography and soft public network glow.
2. **Act 2 (`6.5 to 34.5 s`, `z12`):** Chronological progressive drawing of all `110` clipped sub-segments with incremental layer caching, smooth low-pass camera tracking, pulsing white GPS marker, and live HUD counter.
3. **Act 3 (`34.5 to 42.5 s`, `z13`):** Close-up showcase of the longest visible corridor (`33.7 km`, `IN_TRAIN`, `2026-12-02`) with dimmed background context.
4. **Act 4 (`42.5 to 52.0 s`, `z11`):** Pull-back to complete network with animated translucent dark-glass statistics card and all five mode progress bars.

---

## Final Video Specifications

Verified using the bundled `imageio-ffmpeg` binary (`ffmpeg 9.0.2`) and `imageio`:

| Specification | Value |
| :--- | :--- |
| Output file | `outputs/final/google_maps_timeline_2026.mp4` (excluded from Git) |
| Resolution | `1080 x 1920` (vertical `9:16`) |
| Frame rate | `30.0 fps` (`1,560` frames) |
| Duration | `00:00:52.00` |
| Codec / Profile | H.264 (`libx264`, High profile) |
| Pixel format | `yuv420p` (progressive) |
| Bitrate / Size | `8,876 kb/s` / `55.03 MB` (`57,699,293` bytes) |
| Streaming flag | `-movflags +faststart` |

---

## Installation and Environment Setup

Requires Python `3.11.0` on Windows (or compatible Python `>= 3.11` environment).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

No system-wide FFmpeg installation is required because `imageio-ffmpeg` provides a bundled local FFmpeg executable inside `.venv`.

---

## Dependencies

Declared in `requirements.txt`:

- `numpy>=1.26,<3`
- `pandas>=2.1,<3`
- `shapely>=2.0,<3`
- `pyproj>=3.6,<4`
- `matplotlib>=3.8,<4`
- `Pillow>=10.0,<12`
- `imageio>=2.34,<3`
- `imageio-ffmpeg>=0.5,<1`
- `tqdm>=4.66,<5`

---

## Configuration

All rendering, basemap, grading, and color parameters are centralized in `config/video_config.json`:

- **`video`:** Dimensions (`1080 x 1920`), `fps` (`30`), `duration_seconds` (`52`), `codec` (`libx264`), `pixel_format` (`yuv420p`), `crf` (`18`), `preset` (`medium`).
- **`basemap`:** Tile URL templates, attribution text, `tile_size` (`256`), and `dark_grade` parameters.
- **`style`:** Background hex, marker/text colors, and per-mode neon hex palette.

---

## Execution Instructions

Place your own Android Google Maps export as `Timeline.json` in the repository root, then run the modular pipeline in order:

```powershell
.\.venv\Scripts\python.exe -m src.processing.parse_timeline
.\.venv\Scripts\python.exe -m src.routing.reconstruct
.\.venv\Scripts\python.exe -m src.routing.audit_journeys
.\.venv\Scripts\python.exe -m src.animation.preview_frames
.\.venv\Scripts\python.exe -m src.rendering.render_video
```

Note: Internet access is required only once during `preview_frames` to populate `data/tiles_cache/`; subsequent preview and video renders run offline.

---

## Documentation Links

Main entry point: [docs/INDEX.md](docs/INDEX.md)

- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [Data Acquisition and Provenance](docs/DATA_ACQUISITION_AND_PROVENANCE.md)
- [Architecture and Data Flow](docs/ARCHITECTURE_AND_DATA_FLOW.md)
- [Geospatial Processing and Routing](docs/GEOSPATIAL_PROCESSING_AND_ROUTING.md)
- [Privacy and Geometry Clipping](docs/PRIVACY_AND_GEOMETRY_CLIPPING.md)
- [Basemap and Terrain Pipeline](docs/BASEMAP_AND_TERRAIN_PIPELINE.md)
- [Animation and Video Rendering](docs/ANIMATION_AND_VIDEO_RENDERING.md)
- [Environment and Configuration](docs/ENVIRONMENT_AND_CONFIGURATION.md)
- [Development Log and Debugging](docs/DEVELOPMENT_LOG_AND_DEBUGGING.md)
- [Quality Assurance and Final Output](docs/QUALITY_ASSURANCE_AND_FINAL_OUTPUT.md)

---

## Privacy and Security Considerations

- **Never publish raw data:** `Timeline.json`, `data/intermediate/`, `data/tiles_cache/`, `outputs/previews/`, `outputs/final/`, and `logs/` are excluded by `.gitignore`.
- **Important disclaimer:** A 5 km home exclusion zone substantially reduces disclosure of a home location in rendered maps, but it does **not** guarantee complete anonymity. Corridors, frequent destinations, timing patterns, and external context can still be identifying depending on the viewer. Always review rendered frames and videos before sharing publicly.
- **No external coordinate APIs:** No geocoding services, API keys, or cloud credentials are used by this repository.

---

## Known Limitations

- Standalone `ffprobe` is not installed system-wide; technical verification uses the bundled `imageio-ffmpeg` binary and `imageio`.
- The final MP4 is visual-only (no audio track).
- No city, road, or landmark text labels are overlaid on the satellite imagery.
- The source export covers Q4 2026 (`2026-10-01` to `2026-12-30`).
- Sparse waypoints on curved alignments cause a `3.83%` distance difference relative to Google's internal estimate.
- Native sharpness for EOX Sentinel-2 Cloudless stops at Web Mercator zoom `z13`.

---

## Data Attribution and Acknowledgements

- **Satellite Imagery:** EOxCloudless by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2024). Free for non-commercial use with attribution.
- **Elevation / Terrain Data:** AWS Open Data Terrain Tiles (Mapzen / Tilezen, compiled from open datasets including SRTM, GMTED2010, 3DEP/NED, and ETOPO1).
- **Source Location Data:** Personal Google Maps Timeline on-device JSON export.

---

## Future Improvements

The following items are potential enhancements and are **not** currently implemented:

- Optional background music/SFX synchronization via `assets/audio/`.
- Configurable privacy exclusion zones for multiple sensitive locations (for example, both home and work radii).
- Automated unit tests and CI workflow checks for parsing, distance calculations, and privacy clipping assertions.
- Optional CLI flags for date-range filtering, custom resolution presets, and map-label overlays.
- Publishing rendered demo videos as GitHub Release assets.

---

## License

No license has been selected or added to this repository yet. All rights remain reserved by the repository author until an explicit `LICENSE` file is added.
