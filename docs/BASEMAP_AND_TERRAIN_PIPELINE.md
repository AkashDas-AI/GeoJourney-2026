# Basemap and 3D Terrain Pipeline

Module: [basemap.py](file:///d:/Google%20Trips%202026%20video/src/animation/basemap.py)  
Configuration: [video_config.json](file:///d:/Google%20Trips%202026%20video/config/video_config.json)

---

## Satellite and Elevation Provider Verification

Before selecting basemap sources, candidates were evaluated for spatial resolution, Web Mercator zoom coverage (`z11–z13` required), API/key requirements, licensing, and privacy:

| Provider | Max Resolution / Zoom | API Key / Cost | Terms / Attribution | Selection Decision |
| :--- | :--- | :--- | :--- | :--- |
| **NASA Blue Marble: Next Generation** | `500 m/px` (~z8–z9) | None (public domain) | Credit NASA Earth Observatory | **Rejected** — 7× to 28× too blurry for `z11` (`70.3 m/px`) to `z13` (`~17.6 m/px`) |
| **EOX Sentinel-2 Cloudless** (`s2cloudless-2024_3857`) | **`~10 m/px` (z0–z13)** | **None** | Free for personal/non-commercial use; mandatory attribution | **Selected** — crisp real cloud-free satellite imagery matching `z11–z13` |
| **Esri World Imagery** | `~0.3–1 m/px` (z0–z18+) | Technically optional | Terms restrict automated batch downloading of raw tiles | **Not selected** — avoided terms-of-use risk |
| **AWS Open Data Terrain Tiles (Terrarium DEM)** | Global bare-earth DEM | **None** | Open data (SRTM / GMTED / 3DEP / ETOPO1 credits via Tilezen) | **Selected** — real elevation data for 3D terrain hillshade relief |

### Mandatory On-Screen Attribution

Displayed continuously on every preview frame and every frame of the final video:

```text
Satellite: EOxCloudless by EOX IT Services GmbH (modified Copernicus Sentinel data) | Terrain: AWS Open Data / Mapzen
```

---

## Privacy-First Tile Retrieval and Local Caching

- **URL Templates:**
  - Satellite: `https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2024_3857/default/g/{z}/{y}/{x}.jpg`
  - Terrain: `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png`
- **No GPS Leakage:** Tile requests transmit **only** coarse regional Web Mercator `z/x/y` tile indices covering the broad viewport bounds. No user coordinates, routes, stops, homes, or timestamps are ever sent.
- **Retry & Timeout:** `urllib.request` with custom `User-Agent`, `timeout=20s`, and up to `2` retries with linear backoff (`0.8s * (attempt + 1)`).
- **Local Cache Inventory (`data/tiles_cache/`):**
  - **Satellite tiles (`satellite/`):** `146` JPEG tiles (`2.47 MB`)
  - **Terrain tiles (`terrain/`):** `146` PNG tiles (`4.04 MB`)
  - **Total cache size:** **`6.51 MB`**
- Once cached, preview regeneration and the entire 1,560-frame video render run **100% offline**.

---

## 3D Terrain Decoding and Hillshade Relief

1. **Terrarium Elevation Decoding (`decode_terrarium`):**
   ```text
   elevation_m = (R * 256.0 + G + B / 256.0) - 32768.0
   ```
2. **Lambertian Hillshade (`compute_hillshade`):**
   - Computes spatial gradients `dy, dx = np.gradient(elevation * z_factor, pixel_size_m)`.
   - Uses `z_factor = 3.2` for `z <= 10` and `2.2` for closer zooms.
   - Lighting parameters from `video_config.json`:
     - `sun_azimuth_deg`: `315.0°` (northwest key light)
     - `sun_altitude_deg`: `38.0°`
   - Modulates image luminance gently around `0.55`:
     `relief_mod = 1.0 + (hs - 0.55) * relief_strength * 2.2` (only when `np.ptp(dem_crop) > 5.0 m`).

---

## Dark Cinematic Grading Pipeline

Applied inside `build_viewport_basemap` to every assembled `1080 × 1920` viewport:

| Stage | Parameter | Configured Value | Purpose |
| :--- | :--- | :--- | :--- |
| Color saturation | `saturation` | `0.76` | Subdues raw daytime greens so neon routes stand out |
| Contrast boost | `contrast` | `1.20` | Crisp riverbanks, urban grids, and terrain texture |
| Darkening | `brightness` | `0.52` | Rich nocturnal cinematic satellite mood |
| Shadow tint | `cool_shadow_tint` | `[0.90, 0.96, 1.08]` | Subtle obsidian-blue tone |
| Terrain relief | `relief_strength` | `0.40` | Subtle 3D elevation depth over real geography |
| Edge vignette | Radial falloff | `0.48–1.0` clamp | Draws viewer eye toward the glowing central routes |
