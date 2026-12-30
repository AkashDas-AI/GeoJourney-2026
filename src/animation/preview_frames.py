"""Generate 4 privacy-masked, cinematic 1080x1920 vertical preview frames.

Uses ONLY data/intermediate/routes_public.json (strict 5 km home exclusion zone
applied — zero vertices inside 5 km of home) and local cached satellite/terrain tiles.

Outputs to outputs/previews/:
  - 01_opening_overview.png
  - 02_mid_journey_glow.png
  - 03_closeup_hero_route.png
  - 04_finale_stats.png
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from src.animation.basemap import build_viewport_basemap, latlon_to_world_px, load_config

ROOT_DIR = Path(__file__).resolve().parents[2]
INTERMEDIATE_DIR = ROOT_DIR / "data" / "intermediate"
PREVIEW_DIR = ROOT_DIR / "outputs" / "previews"


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\segoeuil.ttf",
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
        ]
    )
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _project_routes(
    routes: list[dict[str, Any]],
    center_lat: float,
    center_lon: float,
    z: int,
    w: int,
    h: int,
    tile_size: int = 256,
) -> list[tuple[dict[str, Any], list[tuple[float, float]]]]:
    cx, cy = latlon_to_world_px(center_lat, center_lon, z, tile_size)
    left = cx - w / 2.0
    top = cy - h / 2.0
    projected = []
    for r in routes:
        pts = []
        for lat, lon in r["coords"]:
            wx, wy = latlon_to_world_px(lat, lon, z, tile_size)
            pts.append((wx - left, wy - top))
        if len(pts) >= 2:
            projected.append((r, pts))
    return projected


def _draw_glowing_routes(
    base: Image.Image,
    projected: list[tuple[dict[str, Any], list[tuple[float, float]]]],
    alpha_scale: float = 1.0,
    highlight_route_id: int | None = None,
) -> Image.Image:
    w, h = base.size
    glow_wide = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    glow_mid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    core = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    dw = ImageDraw.Draw(glow_wide)
    dm = ImageDraw.Draw(glow_mid)
    dc = ImageDraw.Draw(core)

    for r, pts in projected:
        rgb = _hex_to_rgb(r["color"])
        is_hero = highlight_route_id is not None and r["route_id"] == highlight_route_id
        dim = 0.32 if (highlight_route_id is not None and not is_hero) else 1.0
        a_scale = alpha_scale * dim

        w_wide = 16 if is_hero else 10
        w_mid = 8 if is_hero else 4
        w_core = 3 if is_hero else 2

        dw.line(pts, fill=(*rgb, int(min(255, 78 * a_scale))), width=w_wide, joint="curve")
        dm.line(pts, fill=(*rgb, int(min(255, 145 * a_scale))), width=w_mid, joint="curve")
        core_col = (255, 255, 255, int(min(255, 240 * a_scale))) if is_hero else (*rgb, int(min(255, 230 * a_scale)))
        dc.line(pts, fill=core_col, width=w_core, joint="curve")

    glow_wide = glow_wide.filter(ImageFilter.GaussianBlur(radius=9.5))
    glow_mid = glow_mid.filter(ImageFilter.GaussianBlur(radius=3.5))

    out = base.convert("RGBA")
    out = Image.alpha_composite(out, glow_wide)
    out = Image.alpha_composite(out, glow_mid)
    out = Image.alpha_composite(out, core)
    return out


def _draw_gps_marker(img: Image.Image, x: float, y: float, accent_rgb: tuple[int, int, int]) -> Image.Image:
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    r_outer = 36
    d.ellipse((x - r_outer, y - r_outer, x + r_outer, y + r_outer), fill=(*accent_rgb, 75))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=8))

    ring = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ring)
    dr.ellipse((x - 22, y - 22, x + 22, y + 22), outline=(255, 255, 255, 155), width=2)
    dr.ellipse((x - 10, y - 10, x + 10, y + 10), fill=(255, 255, 255, 255))

    out = Image.alpha_composite(img.convert("RGBA"), overlay)
    return Image.alpha_composite(out, ring)


def _add_vertical_scrim(img: Image.Image, top_alpha: int = 165, bottom_alpha: int = 195) -> Image.Image:
    w, h = img.size
    grad = np.zeros((h, w, 4), dtype=np.uint8)
    y = np.arange(h, dtype=np.float32)
    top_mask = np.clip(1.0 - y / (h * 0.24), 0.0, 1.0) ** 1.4
    bot_mask = np.clip((y - h * 0.72) / (h * 0.28), 0.0, 1.0) ** 1.4
    alpha = np.clip(top_mask * top_alpha + bot_mask * bottom_alpha, 0, 232).astype(np.uint8)
    grad[:, :, 0] = 5
    grad[:, :, 1] = 8
    grad[:, :, 2] = 14
    grad[:, :, 3] = alpha[:, None]
    return Image.alpha_composite(img.convert("RGBA"), Image.fromarray(grad))


def _draw_attribution(img: Image.Image, text: str) -> Image.Image:
    w, h = img.size
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    font = _load_font(18, bold=False)
    bbox = d.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    d.text(((w - tw) / 2, h - 42), text, font=font, fill=(212, 222, 235, 195))
    return Image.alpha_composite(img.convert("RGBA"), ov)


def _draw_legend_pills(img: Image.Image, y: int, mode_colors: dict[str, str]) -> Image.Image:
    w, h = img.size
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    labels = [
        ("TRAIN", mode_colors["IN_TRAIN"]),
        ("MOTO", mode_colors["MOTORCYCLING"]),
        ("CAR", mode_colors["IN_PASSENGER_VEHICLE"]),
        ("WALK", mode_colors["WALKING"]),
        ("BIKE", mode_colors["CYCLING"]),
    ]
    font = _load_font(20, bold=True)
    # Center legend row horizontally
    gap = 42
    total_w = 0
    widths = []
    for name, _ in labels:
        bb = d.textbbox((0, 0), name, font=font)
        lw = 22 + (bb[2] - bb[0])
        widths.append(lw)
        total_w += lw
    total_w += gap * (len(labels) - 1)
    cx = (w - total_w) / 2

    for (name, hx), lw in zip(labels, widths):
        rgb = _hex_to_rgb(hx)
        d.ellipse((cx, y + 6, cx + 14, y + 20), fill=(*rgb, 255))
        d.text((cx + 22, y), name, font=font, fill=(238, 244, 252, 235))
        cx += lw + gap

    return Image.alpha_composite(img.convert("RGBA"), ov)


def generate_previews() -> list[Path]:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    cfg = load_config()
    w = int(cfg["video"]["width"])
    h = int(cfg["video"]["height"])
    attr = cfg["basemap"]["attribution"]
    mode_colors = cfg["style"]["mode_colors"]

    bbox = json.loads((INTERMEDIATE_DIR / "bbox_local.json").read_text(encoding="utf-8"))
    summary = json.loads((INTERMEDIATE_DIR / "summary.json").read_text(encoding="utf-8"))
    audit = json.loads((INTERMEDIATE_DIR / "audit_report.json").read_text(encoding="utf-8"))
    public_routes = json.loads((INTERMEDIATE_DIR / "routes_public.json").read_text(encoding="utf-8"))

    full_lat = (bbox["full"]["min_lat"] + bbox["full"]["max_lat"]) / 2.0
    full_lon = (bbox["full"]["min_lon"] + bbox["full"]["max_lon"]) / 2.0
    core_lat = (bbox["core_p01_p99"]["min_lat"] + bbox["core_p01_p99"]["max_lat"]) / 2.0
    core_lon = (bbox["core_p01_p99"]["min_lon"] + bbox["core_p01_p99"]["max_lon"]) / 2.0

    z_overview = int(summary["recommended_zoom"]["full_overview_z"])
    z_core = int(summary["recommended_zoom"]["core_region_z"])
    z_hero = min(13, z_core + 1)

    # Pick longest visible public segment for close-up hero frame
    hero_route = max(public_routes, key=lambda r: r["visible_km"])
    hero_pts = hero_route["coords"]
    hero_mid = hero_pts[len(hero_pts) // 2]

    priv = audit["privacy_audit_5km_home_zone"]
    outings_cnt = audit["counts"]["distinct_outings"]
    dest_pub_cnt = audit["counts"]["meaningful_destinations_outside_5km"]
    visible_km = priv["visible_public_km_outside_5km"]

    saved: list[Path] = []

    # ── FRAME 1: Opening Overview (z11, privacy-masked) ─────────────────
    base1 = build_viewport_basemap(full_lat, full_lon, z_overview, w, h, cfg, use_terrain=True)
    proj1 = _project_routes(public_routes, full_lat, full_lon, z_overview, w, h)
    f1 = _draw_glowing_routes(base1, proj1, alpha_scale=0.78)
    f1 = _add_vertical_scrim(f1, top_alpha=190, bottom_alpha=175)
    t1 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(t1)

    font_eyebrow = _load_font(26, bold=True)
    font_year = _load_font(128, bold=True)
    font_sub = _load_font(31, bold=False)

    t_eye = "GOOGLE MAPS TIMELINE"
    bb = d1.textbbox((0, 0), t_eye, font=font_eyebrow)
    d1.text(((w - (bb[2] - bb[0])) / 2, 160), t_eye, font=font_eyebrow, fill=(140, 224, 255, 235))

    t_yr = "2026"
    bb = d1.textbbox((0, 0), t_yr, font=font_year)
    d1.text(((w - (bb[2] - bb[0])) / 2, 200), t_yr, font=font_year, fill=(255, 255, 255, 255))

    t_sub = f"OCT — DEC  •  {outings_cnt} OUTINGS  •  {visible_km:,.0f} KM*"
    bb = d1.textbbox((0, 0), t_sub, font=font_sub)
    d1.text(((w - (bb[2] - bb[0])) / 2, 360), t_sub, font=font_sub, fill=(228, 236, 246, 235))

    t_note = "*5 km home privacy zone excluded"
    fn = _load_font(20, bold=False)
    bb = d1.textbbox((0, 0), t_note, font=fn)
    d1.text(((w - (bb[2] - bb[0])) / 2, 412), t_note, font=fn, fill=(185, 200, 218, 195))

    f1 = Image.alpha_composite(f1, t1)
    f1 = _draw_legend_pills(f1, h - 115, mode_colors)
    f1 = _draw_attribution(f1, attr)
    p1 = PREVIEW_DIR / "01_opening_overview.png"
    f1.convert("RGB").save(p1, optimize=True)
    saved.append(p1)

    # ── FRAME 2: Mid-Journey Glow + Animated White GPS Marker (z12) ─────
    base2 = build_viewport_basemap(core_lat, core_lon, z_core, w, h, cfg, use_terrain=True)
    subset2 = public_routes[: max(2, int(len(public_routes) * 0.65))]
    proj2 = _project_routes(subset2, core_lat, core_lon, z_core, w, h)
    f2 = _draw_glowing_routes(base2, proj2, alpha_scale=1.0)

    # Pick the most recent active route segment in subset2 whose marker point sits
    # strictly inside the safe central viewport (never clipped or off-screen).
    safe_margin_x, safe_top, safe_bot = 140, 320, 220
    chosen_marker: tuple[float, float, tuple[int, int, int]] | None = None
    for r, pts in reversed(proj2):
        # Sample along the active route polyline so the marker sits directly on it
        sample_candidates = [pts[len(pts) // 2], pts[0], pts[-1]]
        for px, py in sample_candidates:
            if safe_margin_x <= px <= w - safe_margin_x and safe_top <= py <= h - safe_bot:
                chosen_marker = (px, py, _hex_to_rgb(r["color"]))
                break
        if chosen_marker is not None:
            break
    if chosen_marker is None:
        raise RuntimeError("No active route point fell inside the safe viewport for Frame 2!")
    mx, my, m_rgb = chosen_marker
    f2 = _draw_gps_marker(f2, mx, my, m_rgb)
    f2 = _add_vertical_scrim(f2, top_alpha=160, bottom_alpha=175)

    t2 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(t2)
    vis_sub_km = sum(r["visible_km"] for r in subset2)
    d2.text((70, 95), "NOVEMBER 2026", font=_load_font(26, bold=True), fill=(0, 229, 255, 240))
    d2.text((70, 132), f"{vis_sub_km:,.1f} KM", font=_load_font(68, bold=True), fill=(255, 255, 255, 255))
    d2.text((70, 218), "OUTSIDE 5 KM PRIVACY ZONE  •  ACTIVE ROUTE", font=_load_font(23, bold=False), fill=(210, 220, 232, 225))
    f2 = Image.alpha_composite(f2, t2)
    f2 = _draw_legend_pills(f2, h - 115, mode_colors)
    f2 = _draw_attribution(f2, attr)
    p2 = PREVIEW_DIR / "02_mid_journey_glow.png"
    f2.convert("RGB").save(p2, optimize=True)
    saved.append(p2)

    # ── FRAME 3: Close-up Hero Route + 3D Relief (z13, privacy-masked) ──
    base3 = build_viewport_basemap(hero_mid[0], hero_mid[1], z_hero, w, h, cfg, use_terrain=True)
    proj3 = _project_routes(public_routes, hero_mid[0], hero_mid[1], z_hero, w, h)
    f3 = _draw_glowing_routes(base3, proj3, alpha_scale=1.0, highlight_route_id=hero_route["route_id"])
    hero_proj = next(pts for r, pts in proj3 if r["route_id"] == hero_route["route_id"])
    hx, hy = hero_proj[len(hero_proj) // 2]
    f3 = _draw_gps_marker(f3, hx, hy, _hex_to_rgb(hero_route["color"]))
    f3 = _add_vertical_scrim(f3, top_alpha=160, bottom_alpha=165)

    t3 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d3 = ImageDraw.Draw(t3)
    d3.text((70, 95), "LONGEST VISIBLE CORRIDOR", font=_load_font(26, bold=True), fill=(0, 229, 255, 240))
    d3.text((70, 132), f"{hero_route['visible_km']:.1f} KM", font=_load_font(74, bold=True), fill=(255, 255, 255, 255))
    mode_lbl = hero_route["mode"].replace("IN_", "").replace("_", " ")
    d3.text((70, 224), f"{mode_lbl}  •  {hero_route['start_time'][:10]}", font=_load_font(26, bold=False), fill=(215, 225, 236, 225))
    f3 = Image.alpha_composite(f3, t3)
    f3 = _draw_attribution(f3, attr)
    p3 = PREVIEW_DIR / "03_closeup_hero_route.png"
    f3.convert("RGB").save(p3, optimize=True)
    saved.append(p3)

    # ── FRAME 4: Finale Full Network + Properly Composited Glass Card ───
    f4 = _draw_glowing_routes(base1, proj1, alpha_scale=0.95)
    f4 = _add_vertical_scrim(f4, top_alpha=170, bottom_alpha=225)

    # Separate RGBA overlay so translucent card AND bar tracks composite cleanly
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dc = ImageDraw.Draw(card)
    dc.rounded_rectangle(
        (70, h - 570, w - 70, h - 85),
        radius=34,
        fill=(10, 15, 24, 210),
        outline=(255, 255, 255, 48),
        width=2,
    )

    dc.text((120, h - 525), "2026 YEAR IN MOTION  •  PRIVACY MASKED", font=_load_font(23, bold=True), fill=(0, 229, 255, 240))
    dc.text((120, h - 487), f"{visible_km:,.1f} KM", font=_load_font(76, bold=True), fill=(255, 255, 255, 255))
    dc.text(
        (120, h - 399),
        f"{outings_cnt} DISTINCT OUTINGS  •  {dest_pub_cnt} DESTINATIONS  (>5 KM)",
        font=_load_font(21, bold=False),
        fill=(195, 208, 224, 225),
    )

    # Translucent dark glass track bars + glowing mode fills (ALL 5 transport modes)
    by_mode = priv["visible_public_by_mode_km"]
    ordered_modes = [
        "IN_TRAIN",
        "IN_PASSENGER_VEHICLE",
        "MOTORCYCLING",
        "WALKING",
        "CYCLING",
    ]
    bar_y = h - 340
    max_km = max(by_mode.values())
    for m_name in ordered_modes:
        m_km = float(by_mode.get(m_name, 0.0))
        rgb = _hex_to_rgb(mode_colors.get(m_name, "#B0BEC5"))
        short = m_name.replace("IN_", "").replace("_", " ").title()
        dc.text((120, bar_y), short, font=_load_font(24, bold=False), fill=(228, 236, 246, 235))
        dc.text((w - 235, bar_y), f"{m_km:,.0f} km", font=_load_font(24, bold=True), fill=(255, 255, 255, 245))
        bar_w = int(380 * (m_km / max_km))
        # Properly composited translucent dark-grey unfilled track
        dc.rounded_rectangle((380, bar_y + 9, 760, bar_y + 21), radius=6, fill=(255, 255, 255, 36))
        dc.rounded_rectangle((380, bar_y + 9, 380 + max(10, bar_w), bar_y + 21), radius=6, fill=(*rgb, 245))
        bar_y += 45

    f4 = Image.alpha_composite(f4, card)
    f4 = _draw_attribution(f4, attr)
    p4 = PREVIEW_DIR / "04_finale_stats.png"
    f4.convert("RGB").save(p4, optimize=True)
    saved.append(p4)

    return saved


if __name__ == "__main__":
    paths = generate_previews()
    for p in paths:
        print(f"Saved: {p} ({p.stat().st_size:,} bytes)")
