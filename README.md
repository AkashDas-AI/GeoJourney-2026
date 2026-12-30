# Google Maps Travel Timeline 2026 Video

Local-first geospatial processing, route reconstruction, animation, and video rendering project for `Timeline.json`.

## Privacy Notice

- `Timeline.json` is kept strictly read-only and untouched in the workspace root.
- All parsing, filtering, route reconstruction, and rendering run locally.
- Raw GPS coordinates are never transmitted to external services.

## Project Structure

- `Timeline.json` — Original untouched Google Maps Timeline export (read-only)
- `config/` — Styling, camera, and rendering configuration files
- `src/`
  - `processing/` — Local parsing, schema normalization, cleaning, and filtering
  - `routing/` — Route reconstruction, smoothing, and trip segmentation
  - `animation/` — Map rendering, camera choreography, and cinematic HUD overlays
  - `rendering/` — Frame assembly and FFmpeg MP4 encoding pipeline
- `data/`
  - `intermediate/` — Generated intermediate datasets (ignored by Git)
  - `tiles_cache/` — Optional offline map tile cache (ignored by Git)
- `assets/`
  - `fonts/` — Fonts for titles and overlays
  - `audio/` — Optional background audio tracks
- `outputs/`
  - `previews/` — Test stills and low-resolution preview clips
  - `final/` — Final rendered MP4 video(s)
- `logs/` — Processing and rendering logs
