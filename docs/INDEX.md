# GeoJourney-2026 — Technical Documentation Index

This `docs/` directory contains the complete technical documentation for the **completed GeoJourney-2026** project — a local-first, privacy-masked cinematic satellite-map travel timeline video generated from an Android Google Maps Timeline export.

All documentation files in this folder reflect the **actual, already-executed implementation** and verified project artifacts. No raw GPS coordinates, home or work coordinates, place identifiers, or Wi-Fi MAC addresses appear anywhere in these documents.

---

## Project Snapshot

| Attribute | Value |
| :--- | :--- |
| **Project Name** | GeoJourney-2026 |
| **Input Dataset** | `Timeline.json` (`15,110,100` bytes, read-only, untouched) |
| **Coverage Window** | `2026-10-01` → `2026-12-30` (`+05:30`) |
| **Reconstructed Activity Legs** | `223` (`1,126.67 km` vs. `1,171.49 km` Google-reported) |
| **Distinct Outings** | `73` (`47` home round trips, `51` multi-leg) |
| **Privacy Exclusion Zone** | `5.0 km` geodesic radius (`+5 m` safety buffer) — `PASSED` |
| **Visible Public Distance (`>5 km`)** | `763.37 km` across `110` clipped sub-segments |
| **Final Video** | `outputs/final/google_maps_timeline_2026.mp4` |
| **Specifications** | `1080 × 1920` (9:16), `30 FPS`, `52.00 s`, `1,560` frames, H.264, `55.03 MB` |
| **Status** | Completed & verified |

---

## Documentation Map

| Document | Scope |
| :--- | :--- |
| [PROJECT_OVERVIEW.md](file:///d:/Google%20Trips%202026%20video/docs/PROJECT_OVERVIEW.md) | Objectives, visual identity, video specifications, key metrics, and final deliverables |
| [DATA_ACQUISITION_AND_PROVENANCE.md](file:///d:/Google%20Trips%202026%20video/docs/DATA_ACQUISITION_AND_PROVENANCE.md) | Android export steps, `Timeline.json` schema analysis, data tiers, and provenance chain |
| [ARCHITECTURE_AND_DATA_FLOW.md](file:///d:/Google%20Trips%202026%20video/docs/ARCHITECTURE_AND_DATA_FLOW.md) | Repository layout, module responsibilities, Mermaid architecture & data-flow diagrams |
| [GEOSPATIAL_PROCESSING_AND_ROUTING.md](file:///d:/Google%20Trips%202026%20video/docs/GEOSPATIAL_PROCESSING_AND_ROUTING.md) | Parsing, coordinate conversion, spike filtering, smoothing, outing grouping, and distance validation |
| [PRIVACY_AND_GEOMETRY_CLIPPING.md](file:///d:/Google%20Trips%202026%20video/docs/PRIVACY_AND_GEOMETRY_CLIPPING.md) | `5.0 km` home exclusion zone, `pyproj` AEQD + Shapely continuous-line clipping, and audit results |
| [BASEMAP_AND_TERRAIN_PIPELINE.md](file:///d:/Google%20Trips%202026%20video/docs/BASEMAP_AND_TERRAIN_PIPELINE.md) | Satellite/DEM provider verification, licensing, coarse tile caching, hillshade relief & dark grading |
| [ANIMATION_AND_VIDEO_RENDERING.md](file:///d:/Google%20Trips%202026%20video/docs/ANIMATION_AND_VIDEO_RENDERING.md) | Preview generation, 4-act storyboard, camera tracking, GPS marker animation, FFmpeg H.264 pipeline |
| [ENVIRONMENT_AND_CONFIGURATION.md](file:///d:/Google%20Trips%202026%20video/docs/ENVIRONMENT_AND_CONFIGURATION.md) | Python `.venv`, installed packages, `config/video_config.json` reference, `.gitignore`, and reproducibility |
| [DEVELOPMENT_LOG_AND_DEBUGGING.md](file:///d:/Google%20Trips%202026%20video/docs/DEVELOPMENT_LOG_AND_DEBUGGING.md) | Phase-by-phase build log, bugs encountered and resolved, and known technical limitations |
| [QUALITY_ASSURANCE_AND_FINAL_OUTPUT.md](file:///d:/Google%20Trips%202026%20video/docs/QUALITY_ASSURANCE_AND_FINAL_OUTPUT.md) | FFmpeg metadata check, frame-level visual QA, preview evolution, and integrity confirmation |

---

## Maintenance Rule

- Keep **all** project technical documentation exclusively inside `docs/`.
- Use **FULL CAPITAL LETTERS** filenames without numerical prefixes.
- Keep documentation synchronized with the actual source code, configuration, audit artifacts, and rendered outputs whenever the project evolves.
