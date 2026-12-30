# Project Overview and Objectives

## Purpose

**GeoJourney-2026** transforms a personal Android Google Maps Timeline export (`Timeline.json`) into a vertical, cinematic, dark satellite-map animation highlighting travel patterns from **October through December 2026** while strictly preserving personal location privacy.

## Core Objectives

1. **Preserve Original Source Data:** Treat `Timeline.json` as strictly read-only throughout every stage (never modified, renamed, overwritten, or deleted).
2. **Local-First Processing:** Parse, clean, analyze, reconstruct, mask, and render location data locally on disk without sending raw GPS coordinates to external geocoding or cloud services.
3. **Privacy-Safe Public Output:** Enforce a strict **`5.0 km` geodesic home exclusion zone** using exact continuous-line geometry clipping so that no home-area vertices, segments, or identifying destinations appear in rendered visuals.
4. **Cinematic Visual Quality:** Present real high-resolution satellite imagery blended with genuine 3D terrain hillshade relief, dark atmospheric grading, glowing mode-coded routes, a pulsing white GPS marker, smooth camera tracking, and clean white typography.
5. **Reproducible Modular Architecture:** Separate parsing, route reconstruction, auditing/privacy masking, basemap compositing, preview generation, and video encoding into well-defined Python modules driven by a central JSON configuration file.

## Target & Achieved Video Specifications

| Specification | Target | Final Output |
| :--- | :--- | :--- |
| **Orientation** | Vertical `9:16` | Vertical `9:16` |
| **Resolution** | `1080 × 1920` | `1080 × 1920` |
| **Frame Rate** | `30 FPS` | `30.0 fps` |
| **Duration** | ~`50–55 s` | `52.00 s` (`1,560` frames) |
| **Container** | MP4 | MP4 (`isom / avc1`, `faststart`) |
| **Video Codec** | H.264 | `h264 (High)` / `libx264` |
| **Pixel Format** | Standard playable | `yuv420p (progressive)` |
| **Bitrate / Size** | High-quality mobile/web | `8,876 kb/s` / `55.03 MB` |

## Visual Identity

- **Basemap:** Dark-graded real **EOX Sentinel-2 Cloudless** (`s2cloudless-2024_3857`) satellite imagery with **AWS Open Data Terrarium DEM** Lambertian hillshade relief and subtle atmospheric vignette.
- **Transport-Mode Color Palette** (from [video_config.json](file:///d:/Google%20Trips%202026%20video/config/video_config.json)):
  - **Train (`IN_TRAIN`):** Electric Cyan `#00E5FF`
  - **Motorcycling (`MOTORCYCLING`):** Radiant Amber-Orange `#FF6D00`
  - **Passenger Vehicle (`IN_PASSENGER_VEHICLE`):** Cinematic Magenta-Pink `#FF2E88`
  - **Walking (`WALKING`):** Crisp Lime `#A8FF35`
  - **Cycling (`CYCLING`):** Solar Gold `#FFD600`
  - **Unknown (`UNKNOWN`):** Soft Silver-Blue `#B0BEC5`
- **Active GPS Marker:** White core (`#FFFFFF`) with translucent pulse ring and accent-colored Gaussian bloom halo.
- **Typography:** Clean Windows Segoe UI / Arial sans-serif hierarchy in crisp white (`#FFFFFF`) and cool slate (`#C8D3E0`), backed by smooth dark vertical gradient scrims.

## Final Deliverables

- **Final Video:** [google_maps_timeline_2026.mp4](file:///d:/Google%20Trips%202026%20video/outputs/final/google_maps_timeline_2026.mp4) (`55.03 MB`)
- **Approved Previews:** Four `1080 × 1920` PNG frames in `outputs/previews/`
- **QA Frame Captures:** Eight extracted milestone frames in `logs/render_qa_frames/`
- **Audit & Route Artifacts:** `data/intermediate/audit_report.json`, `routes_public.json`, `destinations_public.json`, `routes_validation.json`, and `summary.json`
- **Technical Documentation:** Complete repository inside `docs/`
