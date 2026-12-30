"""Local-cached satellite imagery & 3D terrain hillshade compositor.

Providers (no API key required, free for personal non-commercial use):
  - EOX Sentinel-2 Cloudless (up to ~10m/px, zoom 0-13)
  - AWS Open Data Terrain Tiles / Terrarium (global DEM elevation)

Privacy design:
  - Only coarse padded regional XYZ tile indices are fetched.
  - No raw GPS coordinates, routes, stops, or timestamps are ever sent.
  - All fetched tiles are cached locally in data/tiles_cache/.
"""

from __future__ import annotations

import io
import json
import math
import time
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageEnhance

ROOT_DIR = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT_DIR / "data" / "tiles_cache"
CONFIG_PATH = ROOT_DIR / "config" / "video_config.json"


def load_config() -> dict[str, Any]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def latlon_to_world_px(lat: float, lon: float, z: int, tile_size: int = 256) -> tuple[float, float]:
    """Convert WGS84 lat/lon to global Web Mercator pixel coordinates at zoom z."""
    lat_c = max(min(lat, 85.05112878), -85.05112878)
    scale = tile_size * (2.0**z)
    x = (lon + 180.0) / 360.0 * scale
    y = (1.0 - math.asinh(math.tan(math.radians(lat_c))) / math.pi) / 2.0 * scale
    return x, y


def world_px_to_latlon(wx: float, wy: float, z: int, tile_size: int = 256) -> tuple[float, float]:
    """Convert global Web Mercator pixel coordinates back to WGS84 lat/lon."""
    scale = tile_size * (2.0**z)
    lon = wx / scale * 360.0 - 180.0
    n = math.pi - 2.0 * math.pi * wy / scale
    lat = math.degrees(math.atan(0.5 * (math.exp(n) - math.exp(-n))))
    return lat, lon


def _download_bytes(url: str, timeout: int = 20, retries: int = 2) -> bytes:
    headers = {"User-Agent": "Timeline2026PersonalVideo/1.0 (personal non-commercial)"}
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt < retries:
                time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch tile {url}: {last_err}")


def fetch_tile(kind: str, url_template: str, z: int, x: int, y: int) -> Path:
    """Fetch and locally cache a single XYZ tile (satellite or terrain)."""
    ext = "png" if kind == "terrain" else "jpg"
    tile_path = CACHE_DIR / kind / str(z) / str(x) / f"{y}.{ext}"
    if tile_path.exists() and tile_path.stat().st_size > 100:
        return tile_path

    n = 2**z
    x_wrapped = x % n
    if not (0 <= y < n):
        raise ValueError(f"Tile y={y} out of range for z={z}")

    url = url_template.format(z=z, x=x_wrapped, y=y)
    raw = _download_bytes(url)
    tile_path.parent.mkdir(parents=True, exist_ok=True)
    tile_path.write_bytes(raw)
    return tile_path


def decode_terrarium(img: Image.Image) -> np.ndarray:
    """Decode AWS Terrarium RGB PNG into elevation array (meters)."""
    rgb = np.asarray(img.convert("RGB"), dtype=np.float32)
    return (rgb[:, :, 0] * 256.0 + rgb[:, :, 1] + rgb[:, :, 2] / 256.0) - 32768.0


def compute_hillshade(
    elevation: np.ndarray,
    azimuth_deg: float = 315.0,
    altitude_deg: float = 38.0,
    pixel_size_m: float = 60.0,
    z_factor: float = 2.8,
) -> np.ndarray:
    """Compute Lambertian hillshade intensity in [0, 1] from DEM elevation."""
    dy, dx = np.gradient(elevation * z_factor, pixel_size_m)
    slope = np.pi / 2.0 - np.arctan(np.sqrt(dx * dx + dy * dy))
    aspect = np.arctan2(-dx, dy)

    az = math.radians(azimuth_deg)
    alt = math.radians(altitude_deg)
    hs = np.sin(alt) * np.sin(slope) + np.cos(alt) * np.cos(slope) * np.cos(az - aspect)
    return np.clip(hs, 0.0, 1.0)


def build_viewport_basemap(
    center_lat: float,
    center_lon: float,
    z: int,
    out_w: int = 1080,
    out_h: int = 1920,
    config: dict[str, Any] | None = None,
    use_terrain: bool = True,
) -> Image.Image:
    """Assemble and dark-grade a satellite + 3D terrain relief image for a viewport."""
    if config is None:
        config = load_config()
    bm_cfg = config["basemap"]
    tile_size = int(bm_cfg["tile_size"])
    sat_url = bm_cfg["satellite_url_template"]
    dem_url = bm_cfg["terrain_url_template"]
    grade = bm_cfg["dark_grade"]

    cx, cy = latlon_to_world_px(center_lat, center_lon, z, tile_size)
    left = cx - out_w / 2.0
    top = cy - out_h / 2.0
    right = left + out_w
    bottom = top + out_h

    tx0 = int(math.floor(left / tile_size))
    ty0 = int(math.floor(top / tile_size))
    tx1 = int(math.floor((right - 1) / tile_size))
    ty1 = int(math.floor((bottom - 1) / tile_size))

    mosaic_w = (tx1 - tx0 + 1) * tile_size
    mosaic_h = (ty1 - ty0 + 1) * tile_size
    sat_mosaic = Image.new("RGB", (mosaic_w, mosaic_h), (8, 12, 18))
    dem_mosaic = np.zeros((mosaic_h, mosaic_w), dtype=np.float32) if use_terrain else None

    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            px = (tx - tx0) * tile_size
            py = (ty - ty0) * tile_size
            sp = fetch_tile("satellite", sat_url, z, tx, ty)
            with Image.open(sp) as im:
                sat_mosaic.paste(im.convert("RGB"), (px, py))

            if use_terrain and dem_mosaic is not None:
                try:
                    dp = fetch_tile("terrain", dem_url, z, tx, ty)
                    with Image.open(dp) as dim:
                        dem_mosaic[py : py + tile_size, px : px + tile_size] = decode_terrarium(dim)
                except Exception:  # noqa: BLE001
                    pass

    # Crop exact viewport
    crop_x = int(round(left - tx0 * tile_size))
    crop_y = int(round(top - ty0 * tile_size))
    sat_crop = sat_mosaic.crop((crop_x, crop_y, crop_x + out_w, crop_y + out_h))

    # Apply cinematic dark satellite color grading
    sat_crop = ImageEnhance.Color(sat_crop).enhance(float(grade["saturation"]))
    sat_crop = ImageEnhance.Contrast(sat_crop).enhance(float(grade["contrast"]))
    sat_crop = ImageEnhance.Brightness(sat_crop).enhance(float(grade["brightness"]))

    arr = np.asarray(sat_crop, dtype=np.float32) / 255.0

    # Subtle cool obsidian shadow tint
    tint = np.array(grade["cool_shadow_tint"], dtype=np.float32).reshape(1, 1, 3)
    arr = np.clip(arr * tint, 0.0, 1.0)

    # Blend subtle 3D terrain hillshade relief
    if use_terrain and dem_mosaic is not None:
        dem_crop = dem_mosaic[crop_y : crop_y + out_h, crop_x : crop_x + out_w]
        if np.ptp(dem_crop) > 5.0:
            px_m = 156543.03392 * math.cos(math.radians(center_lat)) / (2.0**z)
            hs = compute_hillshade(
                dem_crop,
                azimuth_deg=float(grade["sun_azimuth_deg"]),
                altitude_deg=float(grade["sun_altitude_deg"]),
                pixel_size_m=max(px_m, 10.0),
                z_factor=3.2 if z <= 10 else 2.2,
            )
            strength = float(grade["relief_strength"])
            # Center hillshade around 1.0 so valleys darken slightly and ridges catch light
            relief_mod = 1.0 + (hs - 0.55) * strength * 2.2
            arr = np.clip(arr * relief_mod[:, :, None], 0.0, 1.0)

    # Subtle atmospheric edge vignette
    yy, xx = np.mgrid[0:out_h, 0:out_w].astype(np.float32)
    nx = (xx - out_w / 2.0) / (out_w / 2.0)
    ny = (yy - out_h / 2.0) / (out_h / 2.0)
    rad = np.sqrt(nx * nx * 0.85 + ny * ny * 0.65)
    vignette = np.clip(1.0 - 0.42 * np.clip(rad - 0.35, 0.0, 1.2) ** 1.5, 0.48, 1.0)
    arr = np.clip(arr * vignette[:, :, None], 0.0, 1.0)

    return Image.fromarray((arr * 255.0).astype(np.uint8), mode="RGB")
