# Development Log and Debugging Record

## Chronological Project Execution

1. **Workspace Inspection & Schema Discovery:**
   - Located `Timeline.json` (`15,110,100` bytes).
   - Identified modern on-device Google Maps Timeline format (`semanticSegments`, `rawSignals`, `userLocationProfile`).
   - Noted key casing difference: camelCase `latLng` in `semanticSegments` vs. PascalCase `LatLng` in `rawSignals.position`.
   - Verified `2026-10-01` → `2026-12-30` (`+05:30`) date coverage.

2. **Project Scaffolding & Environment Setup:**
   - Created organized directories (`config/`, `src/`, `data/`, `assets/`, `outputs/`, `logs/`), `.gitignore`, `README.md`, and minimal `requirements.txt`.
   - Created isolated Python `3.11.0` `.venv` and installed dependencies including `imageio-ffmpeg 0.8.2` (`ffmpeg 9.0.2`).
   - Verified imports and passed synthetic H.264 encode test.

3. **Satellite Imagery & Terrain Research:**
   - Ruled out NASA Blue Marble (`500 m/px`) due to insufficient sharpness at `z11–z13`.
   - Selected **EOX Sentinel-2 Cloudless** (`~10 m/px`) + **AWS Open Data Terrarium DEM** (no API keys required, personal non-commercial use with attribution).

4. **Geospatial Pipeline & Route Reconstruction:**
   - Built `parse_timeline.py` and `reconstruct.py`.
   - Confirmed vertical travel footprint (`24.26 km × 58.46 km`), matching `9:16` framing.
   - Reconstructed all `223` activity legs (`1,126.67 km` vs. `1,171.49 km` reported; `0` endpoints-only).

5. **Initial Preview Generation:**
   - Downloaded coarse regional XYZ tiles (`146` satellite + `146` terrain tiles, `6.51 MB`).
   - Rendered initial four `1080 × 1920` preview frames.

6. **Distinct Journey, Distance & Privacy Audit:**
   - Built `audit_journeys.py`.
   - Grouped `223` activity legs into `73` distinct outings and `29` anonymized meaningful destinations (`22` outside `5 km`).
   - Verified `0` overlapping activity pairs and attributed the `44.82 km` delta to chord simplification & smoothing.
   - Applied initial vertex-based `5.0 km` exclusion (`682.36 km` visible).

7. **Targeted Corrections & Exact Continuous-Line Privacy Upgrade:**
   - Upgraded `audit_journeys.py` to exact `pyproj` AEQD + Shapely `LineString.difference(disk)` clipping (`+5 m` safety buffer) + dense geodesic sampling.
   - Caught `4` chord segments crossing the `5 km` circle and accurately restored clipped outer spans (`763.37 km` visible).
   - Fixed `02_mid_journey_glow.png` marker placement inside the safe central viewport.
   - Added missing **Cycling (`3 km`, `#FFD600`)** row to `04_finale_stats.png` and fixed translucent dark-glass bar tracks.
   - User visually approved all four corrected preview frames.

8. **Final Video Rendering & QA:**
   - Built `render_video.py` and rendered `1,560` frames (`52.00 s`, `30 FPS`, `1080 × 1920`, H.264) in `269.4 s` completely offline → `outputs/final/google_maps_timeline_2026.mp4` (`55.03 MB`).
   - Verified technical metadata via bundled FFmpeg, decoded sample frames, and visually inspected extracted QA frames.

---

## Issues Encountered and Resolutions

| Issue | Cause | Fix Applied |
| :--- | :--- | :--- |
| `pip install` failed in sandbox | No network access inside sandbox | Ran package installation and initial tile caching outside sandbox; all subsequent processing/rendering ran offline |
| `ValueError: could not broadcast input array from shape (1920,) into shape (1920,1080)` | 1D alpha array assigned to 2D RGBA channel in `_add_vertical_scrim` | Changed `alpha` to `alpha[:, None]` |
| Pillow `DeprecationWarning: 'mode' parameter is deprecated` | Explicit `mode="RGBA"` passed to `Image.fromarray` | Removed deprecated `mode` argument |
| Solid white unfilled progress bars in `04_finale_stats.png` | Low-alpha rectangles drawn directly on opaque RGBA base image | Drawn on a dedicated transparent `RGBA` layer and composited with `Image.alpha_composite` |
| Static GPS marker off-screen in `02_mid_journey_glow.png` | Chosen point on `subset2[-1]` fell outside viewport bounds after masking | Added safe-viewport search (`140 px` X, `320 px` top, `220 px` bottom) ensuring marker sits directly on a visible active route |
| Chord segments crossing `5 km` zone undetected by vertex-only filter | Straight lines between two points outside `5 km` can bisect the circle | Upgraded to exact Shapely AEQD `LineString.difference(disk)` clipping + `25`-sample/segment geodesic assertion |
| Extra `z13` tiles missing offline after privacy clipping shifted hero midpoint | Clipped hero midpoint moved slightly from unmasked midpoint | Fetched adjacent `z13` tiles once into `data/tiles_cache/`; offline rendering now self-contained |

---

## Known Technical Limitations

- **No Standalone `ffprobe`:** System-wide `ffprobe` is not installed; video metadata verification uses the bundled `imageio-ffmpeg` binary (`ffmpeg -i`) and `imageio`.
- **No Audio Track:** The final MP4 is intentionally visual-only (`assets/audio/` reserved for future optional soundtrack addition).
- **No Map Labels:** Pure satellite + DEM terrain basemap without city/street text labels, prioritizing clean cinematic aesthetics and privacy.
- **Temporal Scope:** `Timeline.json` contains data only from `2026-10-01` to `2026-12-30` (Q4 2026).
- **Chord Simplification:** Sparse `timelinePath` points on curved corridors introduce a `3.83%` (`44.82 km`) difference vs. Google's internal distance estimate.
- **Zoom Ceiling:** EOX Sentinel-2 Cloudless provides sharp native detail up to `z13` (`~10 m/px`); zooming beyond `z13` would upscale raster pixels.
