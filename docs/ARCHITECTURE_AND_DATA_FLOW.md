# Architecture and Data Flow

## Workspace Directory Structure

```text
D:\Google Trips 2026 video\
├── Timeline.json                    # Original Android export (read-only)
├── .venv\                           # Isolated Python 3.11.0 environment
├── .gitignore                       # Blocks personal data, cache, venv & renders
├── requirements.txt                 # Minimal local-only dependency manifest
├── README.md                        # Top-level project overview
├── config\
│   └── video_config.json            # Video, basemap, grading & palette settings
├── src\
│   ├── processing\
│   │   └── parse_timeline.py        # Schema normalization, cleaning & spatial summary
│   ├── routing\
│   │   ├── reconstruct.py           # Route merging, spike filtering & smoothing
│   │   └── audit_journeys.py        # Distinct outings, distance audit & 5 km AEQD clipping
│   ├── animation\
│   │   ├── basemap.py               # Tile cache, Terrarium DEM hillshade & dark grading
│   │   └── preview_frames.py        # Four 1080x1920 vertical preview PNG generators
│   └── rendering\
│       └── render_video.py          # 4-act 52s animation & FFmpeg H.264 encoder
├── data\
│   ├── intermediate\                # Cleaned CSVs, unmasked/masked JSON & audit reports
│   └── tiles_cache\                 # 146 satellite + 146 terrain cached XYZ tiles
├── assets\
│   ├── fonts\                       # Reserved for custom fonts (system Segoe UI used)
│   └── audio\                       # Reserved for optional audio tracks
├── outputs\
│   ├── previews\                    # Four approved 1080x1920 PNG previews
│   └── final\
│       └── google_maps_timeline_2026.mp4
├── logs\
│   └── render_qa_frames\            # 8 extracted milestone QA frames from final MP4
└── docs\                            # Complete technical documentation repository
```

---

## Module Relationship Diagram

```mermaid
flowchart TD
    SRC["Timeline.json (Read-Only)"] --> PARSE["src/processing/parse_timeline.py"]
    PARSE --> CSV["activities.csv / visits.csv / timeline_path.csv / raw_positions.csv"]
    PARSE --> BBOX["bbox_local.json + summary.json"]
    CSV --> RECON["src/routing/reconstruct.py"]
    RECON --> ROUTES["routes.json + routes_validation.json"]
    ROUTES --> AUDIT["src/routing/audit_journeys.py"]
    CSV --> AUDIT
    AUDIT --> PUB["routes_public.json (5 km AEQD Clipped)"]
    AUDIT --> DEST["destinations_public.json + audit_report.json"]

    CFG["config/video_config.json"] --> BASE["src/animation/basemap.py"]
    EOX["EOX Sentinel-2 Cloudless"] --> CACHE["data/tiles_cache/"]
    AWS["AWS Terrarium DEM"] --> CACHE
    CACHE --> BASE

    CFG --> PREV["src/animation/preview_frames.py"]
    BASE --> PREV
    PUB --> PREV
    BBOX --> PREV
    PREV --> PNGS["outputs/previews/*.png"]

    CFG --> REND["src/rendering/render_video.py"]
    BASE --> REND
    PUB --> REND
    BBOX --> REND
    AUDIT --> REND
    REND --> FFMPEG["Bundled imageio-ffmpeg (libx264)"]
    FFMPEG --> MP4["outputs/final/google_maps_timeline_2026.mp4"]
    REND --> QA["logs/render_qa_frames/*.png"]
```

---

## End-to-End Processing Workflow

1. **Ingestion & Normalization (`parse_timeline.py`):**
   - Loads `Timeline.json` read-only.
   - Extracts `activity`, `visit`, `timelinePath`, and accurate `rawSignals.position` records (`GPS`, `WIFI`, `WIFI_ONLY`, `accuracyMeters <= 150 m`).
   - Ignores `wifiScan` MAC scans and `activityRecord` confidence lists.
   - Computes spatial bounding box, regional span in km, and recommended Web Mercator zoom levels (`z11` overview, `z12` core).

2. **Route Reconstruction (`reconstruct.py`):**
   - Combines each of the `223` activity segments with matching `timelinePath` and high-accuracy `rawSignals.position` points inside a `±2 min` time window.
   - Removes near-duplicates (`<15 m`) and implausible speed spikes, then applies light endpoint-pinned moving-average smoothing.
   - Writes `routes.json` and `routes_validation.json`.

3. **Journey Audit & Privacy Masking (`audit_journeys.py`):**
   - Verifies `0` overlapping activity segments and decomposes the `44.82 km` delta vs. Google's reported distance.
   - Groups `223` legs into **`73` distinct outings** and clusters non-home/work visits into **`29` meaningful destinations**.
   - Clips every continuous route polyline against a `5.0 km + 5 m` circular exclusion zone centered at home using local **AEQD projection (`pyproj`) + Shapely**.
   - Runs independent vertex, continuous-line, and dense geodesic sampling assertions (`PASSED`).
   - Outputs `routes_public.json`, `destinations_public.json`, and `audit_report.json`.

4. **Basemap & 3D Terrain Compositing (`basemap.py`):**
   - Fetches coarse regional XYZ tiles once from **EOX Sentinel-2 Cloudless** and **AWS Open Data Terrarium**, caching them locally in `data/tiles_cache/`.
   - Decodes elevation PNGs to meters, computes Lambertian hillshade relief, applies dark cinematic color grading, cool shadow tint, and atmospheric vignette.

5. **Preview Generation (`preview_frames.py`):**
   - Renders four `1080 × 1920` PNG frames strictly from `routes_public.json` for visual approval prior to full video encoding.

6. **Video Rendering & Encoding (`render_video.py`):**
   - Pre-builds three offline dark satellite + terrain canvases (`z11`, `z12`, `z13`).
   - Renders `1,560` frames across 4 choreographed acts (`52.00 s` at `30 FPS`).
   - Encodes directly via bundled `imageio-ffmpeg` (`libx264`, `yuv420p`, `crf=18`, `preset=medium`, `-movflags +faststart`).
   - Extracts `8` milestone QA PNGs to `logs/render_qa_frames/`.
