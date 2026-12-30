# Animation and Video Rendering Pipeline

Modules:
- Preview generator: [preview_frames.py](file:///d:/Google%20Trips%202026%20video/src/animation/preview_frames.py)
- Final video renderer: [render_video.py](file:///d:/Google%20Trips%202026%20video/src/rendering/render_video.py)

---

## Four-Act Storyboard (`52.0 s` / `1,560` Frames @ `30 FPS`)

| Act | Time Range | Frames | Zoom / Basemap | Visual Focus & Typography |
| :--- | :--- | :--- | :--- | :--- |
| **Act 1 — Opening Reveal** | `0.0 – 6.5 s` | `0 – 194` | `z11` overview (`1.00× → 1.08×` ease push-in) | Soft full public network, fade-in/out `GOOGLE MAPS TIMELINE` / `2026` / `OCT — DEC • 73 OUTINGS • 763 KM*` / `*5 km home privacy zone excluded` |
| **Act 2 — Journey Playback** | `6.5 – 34.5 s` | `195 – 1034` | `z12` core (`1.04× – 1.18×` gentle sine zoom) | Progressive drawing of all `110` privacy-masked sub-segments Oct → Dec 2026, smooth camera tracking, pulsing white GPS marker, live HUD (`MONTH 2026`, cumulative `KM`, active mode) |
| **Act 3 — Hero Corridor** | `34.5 – 42.5 s` | `1035 – 1274` | `z13` close-up (`1.00× → 1.12×`) | Dimmed context routes, bright white-cyan `33.7 KM` longest visible corridor (`TRAIN • 2026-12-02`) drawing smoothly with pulsing marker |
| **Act 4 — Finale Stats** | `42.5 – 52.0 s` | `1275 – 1559` | `z11` overview (`1.09× → 1.00×` pull-back) | Bright full network, slide-up translucent dark-glass stats card, count-up to `763.4 KM`, `73 DISTINCT OUTINGS • 22 DESTINATIONS (>5 KM)`, animated bars for all `5` modes |

Cross-dissolve transitions use `ease_in_out_cubic` blending:
- Act 1 → Act 2: `15` frames (`0.50 s`)
- Act 2 → Act 3: `18` frames (`0.60 s`)
- Act 3 → Act 4: `18` frames (`0.60 s`)

---

## Progressive Route Drawing and Timing

- **Arc-length interpolation (`_polyline_partial`):** Computes cumulative Euclidean pixel lengths along each projected polyline and returns the exact sub-polyline up to fraction `frac ∈ [0, 1]` plus the interpolated tip coordinate for the GPS marker.
- **Duration weighting:** Act 2 weights each sub-segment by `max(1.2, sqrt(visible_km))` so short walking/cycling/moto trips remain readable while long train corridors receive smooth, unhurried screen time.
- **Incremental caching (`get_act2_completed`):** Completed Act 2 routes are drawn once onto a persistent `RGBA` layer rather than re-blurring all previous routes on every frame, keeping render performance high.
- **Multi-pass neon glow:** Combines a wide Gaussian-blurred color glow (`width=9–18`, `radius=6.0–9.5 px`) beneath a crisp core stroke (`width=2–4`, pure white on active/hero segments).

---

## Smooth Camera Tracking and Safe Viewport

- **Sub-pixel cropping (`_zoom_crop_rgba`):** Crops the pre-built `1080 × 1920` dark satellite + terrain basemap at float precision with `Image.Resampling.BILINEAR`, clamping edges cleanly so black borders never appear.
- **Low-pass exponential smoothing (Act 2):**
  - Clamps camera target inside the safe central box (`[0.25*W, 0.75*W]` × `[0.25*H, 0.75*H]`).
  - Smooths camera position with factor `0.08` per frame and zoom with factor `0.06` per frame.
  - Prevents sudden snaps or marker dropouts during fast transitions between distant trips.
- **Act 3 framing:** Blends camera center between viewport midpoint and clamped hero tip (`0.45` weight) so the `33.7 km` corridor stays centered throughout its draw animation.

---

## Pulsing White GPS Marker Animation

Implemented in `_draw_pulsing_marker`:
- Driven by continuous sine phase `phase = frame_idx * 0.22`.
- **Outer halo:** Accent mode color, radius oscillating `30 – 40 px`, Gaussian blur `radius=7.5 px`, alpha `65 – 110`.
- **Pulse ring:** Crisp white `2 px` stroke, radius oscillating `18 – 26 px`, fading out as it expands.
- **Core dot:** Solid white `#FFFFFF` circle (`radius=9.5 px`).

---

## Typography, Overlays, and Glassmorphic Stats Card

- **Fonts:** System Segoe UI (`segoeuib.ttf` bold, `segoeuil.ttf` light) with Arial/Calibri fallbacks.
- **Scrims (`_make_scrim_array`):** Smooth vertical dark RGBA gradients at top (`24%` height) and bottom (`28%` height) ensure high white-text contrast over detailed satellite textures.
- **Separate RGBA compositing:** All translucent UI panels (including the Act 4 stats card and unfilled dark-grey progress bar tracks `fill=(255, 255, 255, 36)`) are drawn onto fresh transparent `RGBA` layers and merged via `Image.alpha_composite` to preserve proper alpha blending.
- **Legend & Attribution:** Centered 5-mode legend (`TRAIN`, `MOTO`, `CAR`, `WALK`, `BIKE`) and bottom attribution text remain crisp across frames.

---

## FFmpeg Video Encoding Pipeline

Encoded frame-by-frame via `imageio` using the **bundled `imageio-ffmpeg` binary** (no system-wide FFmpeg installation required):

- **Binary:** `.venv\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe`
- **Codec:** `libx264` (`h264 (High)` profile)
- **Pixel format:** `yuv420p` (progressive, maximum device compatibility)
- **Rate control:** `CRF 18` (visually transparent high quality), `preset = medium`
- **Faststart:** `-movflags +faststart` (moves `moov` atom to file head for instant mobile/web playback)
- **Frame blocking:** `macro_block_size = 1` (exact `1080 × 1920` output)
