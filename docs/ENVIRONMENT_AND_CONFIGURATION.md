# Environment and Configuration

## Python Environment

- **Interpreter:** Python `3.11.0` (`C:\Users\rishi\AppData\Local\Programs\Python\Python311\python.exe`)
- **Isolated Virtual Environment:** `D:\Google Trips 2026 video\.venv\`
- **System Tools Checked:** Git (`available`), Node.js (`available`), `winget` (`available`), system-wide FFmpeg/ffprobe (`not installed` — intentionally replaced by bundled `imageio-ffmpeg`), CairoSVG (`not installed`, not required).

---

## Installed Dependencies (`requirements.txt`)

| Package | Constraint (`requirements.txt`) | Installed Version | Role |
| :--- | :--- | :--- | :--- |
| `numpy` | `>=1.26,<3` | `2.4.6` | Vectorized array math, hillshade gradients, scrims |
| `pandas` | `>=2.1,<3` | `2.3.3` | Tabular cleaning, grouping, CSV export |
| `shapely` | `>=2.0,<3` | `2.2.0` | Exact `LineString.difference(disk)` privacy clipping |
| `pyproj` | `>=3.6,<4` | `3.7.2` | Local Azimuthal Equidistant (`+proj=aeqd`) transforms |
| `matplotlib` | `>=3.8,<4` | `3.11.2` | Diagnostic/visualization support |
| `Pillow` | `>=10.0,<12` | `11.3.0` | Tile mosaicking, glow blur, compositing, typography |
| `imageio` | `>=2.34,<3` | `2.39.0` | Video frame writer/reader interface |
| `imageio-ffmpeg` | `>=0.5,<1` | `0.8.2` | Bundles `ffmpeg 9.0.2` static binary locally |
| `tqdm` | `>=4.66,<5` | `4.70.2` | Frame rendering progress bar |

*(No cloud API clients, geocoding libraries, or unnecessary packages were installed.)*

---

## Configuration Reference (`config/video_config.json`)

| Section | Key | Value |
| :--- | :--- | :--- |
| `video` | `orientation` | `"vertical"` |
| `video` | `width` / `height` | `1080` / `1920` |
| `video` | `fps` | `30` |
| `video` | `duration_seconds` | `52` |
| `video` | `codec` / `pixel_format` | `"libx264"` / `"yuv420p"` |
| `video` | `crf` / `preset` | `18` / `"medium"` |
| `basemap` | `provider` | `"eox_sentinel2_cloudless"` |
| `basemap` | `tile_size` | `256` |
| `basemap.dark_grade` | `brightness` / `contrast` / `saturation` | `0.52` / `1.20` / `0.76` |
| `basemap.dark_grade` | `cool_shadow_tint` | `[0.90, 0.96, 1.08]` |
| `basemap.dark_grade` | `relief_strength` | `0.40` |
| `basemap.dark_grade` | `sun_azimuth_deg` / `sun_altitude_deg` | `315.0` / `38.0` |
| `style` | `background_hex` | `"#05070B"` |
| `style` | `marker_color` / `typography_color` | `"#FFFFFF"` / `"#FFFFFF"` |
| `style` | `subtle_text_color` | `"#C8D3E0"` |
| `style.mode_colors` | `IN_TRAIN` / `MOTORCYCLING` / `IN_PASSENGER_VEHICLE` / `WALKING` / `CYCLING` / `UNKNOWN` | `#00E5FF` / `#FF6D00` / `#FF2E88` / `#A8FF35` / `#FFD600` / `#B0BEC5` |

---

## Privacy Exclusions (`.gitignore`)

The following sensitive or generated paths are excluded from version control:

- `Timeline.json`
- `data/intermediate/`
- `data/tiles_cache/`
- `.venv/`, `__pycache__/`, `*.py[cod]`, `*.egg-info/`
- `outputs/previews/`, `outputs/final/`
- `logs/`

---

## Pipeline Reproduction Sequence (Reference Only)

For future reference *(already executed — do not rerun unless updating inputs)*:

```powershell
# Activate or call isolated venv directly
.\.venv\Scripts\python.exe -m src.processing.parse_timeline
.\.venv\Scripts\python.exe -m src.routing.reconstruct
.\.venv\Scripts\python.exe -m src.routing.audit_journeys
.\.venv\Scripts\python.exe -m src.animation.preview_frames
.\.venv\Scripts\python.exe -m src.rendering.render_video
```
