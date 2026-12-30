"""Render the final 52-second, 1080x1920, 30 FPS H.264 MP4 travel timeline video.

Uses ONLY:
  - Verified privacy-masked geometry: data/intermediate/routes_public.json
    (exact 5.0 km home exclusion zone, zero vertices/segments intersecting 5 km)
  - Local cached satellite + 3D terrain tiles: data/tiles_cache/
  - Bundled local FFmpeg via imageio-ffmpeg

Outputs:
  - outputs/final/google_maps_timeline_2026.mp4
  - logs/render_qa_frames/ (extracted beginning, middle, transition, ending frames)
"""

from __future__ import annotations

import json
import math
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import imageio
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from tqdm import tqdm

from src.animation.basemap import build_viewport_basemap, latlon_to_world_px, load_config

ROOT_DIR = Path(__file__).resolve().parents[2]
INTERMEDIATE_DIR = ROOT_DIR / "data" / "intermediate"
FINAL_DIR = ROOT_DIR / "outputs" / "final"
QA_DIR = ROOT_DIR / "logs" / "render_qa_frames"

OUTPUT_MP4 = FINAL_DIR / "google_maps_timeline_2026.mp4"


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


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


def _polyline_partial(
    pts: list[tuple[float, float]], frac: float
) -> tuple[list[tuple[float, float]], tuple[float, float]]:
    """Return sub-polyline up to arc-length fraction frac in [0, 1] and its tip point."""
    if len(pts) < 2:
        return pts, pts[0]
    frac = max(0.0, min(1.0, frac))
    if frac <= 0.0:
        return [pts[0]], pts[0]
    if frac >= 1.0:
        return pts, pts[-1]

    seg_lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:])]
    total = sum(seg_lens)
    if total <= 1e-6:
        return [pts[0]], pts[0]

    target = total * frac
    acc = 0.0
    out = [pts[0]]
    for i, sl in enumerate(seg_lens):
        if acc + sl >= target:
            local_t = (target - acc) / max(sl, 1e-6)
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * local_t
            y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * local_t
            out.append((x, y))
            return out, (x, y)
        out.append(pts[i + 1])
        acc += sl
    return pts, pts[-1]


def _make_scrim_array(w: int, h: int, top_alpha: int = 165, bot_alpha: int = 195) -> np.ndarray:
    grad = np.zeros((h, w, 4), dtype=np.uint8)
    y = np.arange(h, dtype=np.float32)
    top_mask = np.clip(1.0 - y / (h * 0.24), 0.0, 1.0) ** 1.4
    bot_mask = np.clip((y - h * 0.72) / (h * 0.28), 0.0, 1.0) ** 1.4
    alpha = np.clip(top_mask * top_alpha + bot_mask * bot_alpha, 0, 232).astype(np.uint8)
    grad[:, :, 0] = 5
    grad[:, :, 1] = 8
    grad[:, :, 2] = 14
    grad[:, :, 3] = alpha[:, None]
    return grad


def _build_legend_layer(w: int, h: int, y: int, mode_colors: dict[str, str]) -> Image.Image:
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
    gap = 42
    widths = []
    total_w = 0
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
    return ov


def _build_attribution_layer(w: int, h: int, text: str) -> Image.Image:
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    font = _load_font(18, bold=False)
    bb = d.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    d.text(((w - tw) / 2, h - 42), text, font=font, fill=(212, 222, 235, 195))
    return ov


def _zoom_crop_rgba(img: Image.Image, cx: float, cy: float, zoom: float, out_w: int, out_h: int) -> Image.Image:
    """Smooth sub-pixel crop & resize centered at (cx, cy) with magnification factor zoom >= 1."""
    src_w = out_w / zoom
    src_h = out_h / zoom
    left = max(0.0, min(img.width - src_w, cx - src_w / 2.0))
    top = max(0.0, min(img.height - src_h, cy - src_h / 2.0))
    return img.resize((out_w, out_h), resample=Image.Resampling.BILINEAR, box=(left, top, left + src_w, top + src_h))


def _draw_routes_layer(
    w: int,
    h: int,
    routes_proj: list[tuple[dict[str, Any], list[tuple[float, float]]]],
    alpha_scale: float = 1.0,
    highlight_route_id: int | None = None,
    active_route_idx: int | None = None,
    active_frac: float = 1.0,
    only_up_to_idx: int | None = None,
) -> tuple[Image.Image, tuple[float, float, tuple[int, int, int]] | None]:
    """Render glowing neon routes and return optional (marker_x, marker_y, accent_rgb)."""
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    core = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dc = ImageDraw.Draw(core)
    marker_info: tuple[float, float, tuple[int, int, int]] | None = None

    for idx, (r, pts) in enumerate(routes_proj):
        if only_up_to_idx is not None and idx > only_up_to_idx:
            break
        if len(pts) < 2:
            continue

        is_active = active_route_idx is not None and idx == active_route_idx
        is_hero = highlight_route_id is not None and r["route_id"] == highlight_route_id
        if is_active:
            draw_pts, tip = _polyline_partial(pts, active_frac)
            marker_info = (tip[0], tip[1], _hex_to_rgb(r["color"]))
            if len(draw_pts) < 2:
                continue
        else:
            draw_pts = pts

        rgb = _hex_to_rgb(r["color"])
        dim = 0.28 if (highlight_route_id is not None and not is_hero) else 1.0
        a = alpha_scale * dim

        if is_active or is_hero:
            dg.line(draw_pts, fill=(*rgb, int(min(255, 165 * a))), width=14, joint="curve")
            dc.line(draw_pts, fill=(255, 255, 255, int(min(255, 245 * a))), width=4, joint="curve")
        else:
            dg.line(draw_pts, fill=(*rgb, int(min(255, 120 * a))), width=9, joint="curve")
            dc.line(draw_pts, fill=(*rgb, int(min(255, 228 * a))), width=2, joint="curve")

    glow = glow.filter(ImageFilter.GaussianBlur(radius=6.5))
    combined = Image.alpha_composite(glow, core)
    return combined, marker_info


def _draw_pulsing_marker(
    img: Image.Image, x: float, y: float, accent_rgb: tuple[int, int, int], phase: float
) -> Image.Image:
    w, h = img.size
    pulse = 0.5 + 0.5 * math.sin(phase)
    halo_r = 30 + 10 * pulse
    ring_r = 18 + 8 * pulse

    ov_glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dg = ImageDraw.Draw(ov_glow)
    dg.ellipse((x - halo_r, y - halo_r, x + halo_r, y + halo_r), fill=(*accent_rgb, int(65 + 45 * pulse)))
    ov_glow = ov_glow.filter(ImageFilter.GaussianBlur(radius=7.5))

    ov_crisp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dc = ImageDraw.Draw(ov_crisp)
    dc.ellipse(
        (x - ring_r, y - ring_r, x + ring_r, y + ring_r),
        outline=(255, 255, 255, int(115 + 75 * (1.0 - pulse))),
        width=2,
    )
    dc.ellipse((x - 9.5, y - 9.5, x + 9.5, y + 9.5), fill=(255, 255, 255, 255))

    out = Image.alpha_composite(img, ov_glow)
    return Image.alpha_composite(out, ov_crisp)


def _format_month_year(iso_str: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%B %Y").upper()
    except ValueError:
        return "2026"


def render_video() -> Path:
    t0 = time.time()
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)

    cfg = load_config()
    w = int(cfg["video"]["width"])
    h = int(cfg["video"]["height"])
    fps = int(cfg["video"]["fps"])
    duration_s = float(cfg["video"]["duration_seconds"])
    total_frames = int(round(fps * duration_s))  # 1560 frames @ 52s, 30fps
    attr = cfg["basemap"]["attribution"]
    mode_colors = cfg["style"]["mode_colors"]

    bbox = json.loads((INTERMEDIATE_DIR / "bbox_local.json").read_text(encoding="utf-8"))
    summary = json.loads((INTERMEDIATE_DIR / "summary.json").read_text(encoding="utf-8"))
    audit = json.loads((INTERMEDIATE_DIR / "audit_report.json").read_text(encoding="utf-8"))
    public_routes = json.loads((INTERMEDIATE_DIR / "routes_public.json").read_text(encoding="utf-8"))

    # Safety check: verify zero segments inside 5 km before rendering
    priv = audit["privacy_audit_5km_home_zone"]
    assert priv["assertion_zero_continuous_segments_intersecting_5km"] == "PASSED"
    assert priv["continuous_segments_intersecting_5km"] == 0

    public_routes = sorted(public_routes, key=lambda r: (r["start_time"], r["route_id"], r["part_idx"]))

    full_lat = (bbox["full"]["min_lat"] + bbox["full"]["max_lat"]) / 2.0
    full_lon = (bbox["full"]["min_lon"] + bbox["full"]["max_lon"]) / 2.0
    core_lat = (bbox["core_p01_p99"]["min_lat"] + bbox["core_p01_p99"]["max_lat"]) / 2.0
    core_lon = (bbox["core_p01_p99"]["min_lon"] + bbox["core_p01_p99"]["max_lon"]) / 2.0

    z_overview = int(summary["recommended_zoom"]["full_overview_z"])
    z_core = int(summary["recommended_zoom"]["core_region_z"])
    z_hero = min(13, z_core + 1)

    hero_route = max(public_routes, key=lambda r: r["visible_km"])
    hero_pts = hero_route["coords"]
    hero_mid = hero_pts[len(hero_pts) // 2]

    outings_cnt = audit["counts"]["distinct_outings"]
    dest_pub_cnt = audit["counts"]["meaningful_destinations_outside_5km"]
    visible_km_total = float(priv["visible_public_km_outside_5km"])
    by_mode = priv["visible_public_by_mode_km"]

    # ── Pre-build cached offline satellite + 3D terrain basemaps ────────
    print("Loading cached dark satellite + 3D terrain basemaps (100% offline)...")
    base_overview = build_viewport_basemap(full_lat, full_lon, z_overview, w, h, cfg, use_terrain=True).convert("RGBA")
    base_core = build_viewport_basemap(core_lat, core_lon, z_core, w, h, cfg, use_terrain=True).convert("RGBA")
    base_hero = build_viewport_basemap(hero_mid[0], hero_mid[1], z_hero, w, h, cfg, use_terrain=True).convert("RGBA")

    def project(routes_list: list[dict[str, Any]], clat: float, clon: float, z: int):
        cx, cy = latlon_to_world_px(clat, clon, z, 256)
        left, top = cx - w / 2.0, cy - h / 2.0
        out = []
        for r in routes_list:
            pts = [(latlon_to_world_px(lat, lon, z, 256)[0] - left, latlon_to_world_px(lat, lon, z, 256)[1] - top) for lat, lon in r["coords"]]
            out.append((r, pts))
        return out

    proj_overview = project(public_routes, full_lat, full_lon, z_overview)
    proj_core = project(public_routes, core_lat, core_lon, z_core)
    proj_hero = project(public_routes, hero_mid[0], hero_mid[1], z_hero)

    # Pre-build static full network overlay for fast Act 1 & Act 4 compositing
    full_net_soft, _ = _draw_routes_layer(w, h, proj_overview, alpha_scale=0.82)
    full_net_bright, _ = _draw_routes_layer(w, h, proj_overview, alpha_scale=0.98)

    # Pre-build static UI layers & fonts
    scrim_open = Image.fromarray(_make_scrim_array(w, h, 190, 175))
    scrim_mid = Image.fromarray(_make_scrim_array(w, h, 165, 175))
    scrim_fin = Image.fromarray(_make_scrim_array(w, h, 165, 225))
    legend_ov = _build_legend_layer(w, h, h - 115, mode_colors)
    attr_ov = _build_attribution_layer(w, h, attr)

    f_eyebrow = _load_font(26, bold=True)
    f_year = _load_font(128, bold=True)
    f_sub = _load_font(31, bold=False)
    f_note = _load_font(20, bold=False)
    f_hud_lbl = _load_font(26, bold=True)
    f_hud_big = _load_font(68, bold=True)
    f_hud_sub = _load_font(23, bold=False)
    f_card_eye = _load_font(23, bold=True)
    f_card_big = _load_font(76, bold=True)
    f_card_sub = _load_font(21, bold=False)
    f_row_lbl = _load_font(24, bold=False)
    f_row_val = _load_font(24, bold=True)

    # Timeline weights for Act 2 chronological drawing (proportional to sqrt(visible_km)
    # so short local routes stay visible while long train routes get smooth airtime)
    weights = np.array([max(1.2, math.sqrt(r["visible_km"])) for r in public_routes], dtype=np.float64)
    cum_w = np.cumsum(weights)
    cum_w_norm = cum_w / cum_w[-1]
    cum_km = np.cumsum([r["visible_km"] for r in public_routes])

    # Act boundaries (frames @ 30 FPS, total = 1560 = 52.0s)
    F_ACT1_END = int(6.5 * fps)    # 0..194    Opening overview reveal
    F_ACT2_END = int(34.5 * fps)   # 195..1034 Chronological progressive journey playback
    F_ACT3_END = int(42.5 * fps)   # 1035..1274 Hero corridor close-up (z13)
    # Act 4: 1275..1559 (42.5s..52.0s) Pull-back + finale stats card

    hero_idx = next(i for i, r in enumerate(public_routes) if r["route_id"] == hero_route["route_id"] and r["part_idx"] == hero_route["part_idx"])

    # Pre-build completed-route layer cache during Act 2 so each frame stays blazingly fast
    act2_completed_cache: dict[str, Any] = {"idx": -1, "layer": Image.new("RGBA", (w, h), (0, 0, 0, 0))}

    def get_act2_completed(up_to_exclusive: int) -> Image.Image:
        if up_to_exclusive <= 0:
            return Image.new("RGBA", (w, h), (0, 0, 0, 0))
        if act2_completed_cache["idx"] == up_to_exclusive - 1:
            return act2_completed_cache["layer"]
        # Incremental draw from previous cached index up to up_to_exclusive - 1
        start_i = act2_completed_cache["idx"] + 1
        base_lyr = act2_completed_cache["layer"] if start_i > 0 else Image.new("RGBA", (w, h), (0, 0, 0, 0))
        delta_glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        delta_core = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dg = ImageDraw.Draw(delta_glow)
        dc = ImageDraw.Draw(delta_core)
        for i in range(start_i, up_to_exclusive):
            r, pts = proj_core[i]
            if len(pts) < 2:
                continue
            rgb = _hex_to_rgb(r["color"])
            dg.line(pts, fill=(*rgb, 118), width=9, joint="curve")
            dc.line(pts, fill=(*rgb, 226), width=2, joint="curve")
        delta_glow = delta_glow.filter(ImageFilter.GaussianBlur(radius=6.0))
        merged = Image.alpha_composite(base_lyr, delta_glow)
        merged = Image.alpha_composite(merged, delta_core)
        act2_completed_cache["idx"] = up_to_exclusive - 1
        act2_completed_cache["layer"] = merged
        return merged

    # Pre-build dimmed background for Act 3 hero corridor
    act3_bg_routes, _ = _draw_routes_layer(w, h, proj_hero, alpha_scale=0.85, highlight_route_id=-999999)

    # Smooth camera state for Act 2 tracking inside core viewport
    cam_cx, cam_cy = w / 2.0, h / 2.0
    cam_zoom = 1.0

    # Key QA frames to save as PNGs
    qa_frame_indices = {
        0: "qa_01_start.png",
        int(3.5 * fps): "qa_02_opening_title.png",
        F_ACT1_END + 15: "qa_03_transition_to_journey.png",
        int(20.0 * fps): "qa_04_mid_journey.png",
        F_ACT2_END + 30: "qa_05_hero_corridor_start.png",
        int(39.0 * fps): "qa_06_hero_corridor_mid.png",
        F_ACT3_END + 45: "qa_07_transition_to_finale.png",
        total_frames - 15: "qa_08_ending_finale.png",
    }

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    print(f"Rendering {total_frames} frames ({duration_s:.1f}s @ {fps} FPS, {w}x{h}) -> {OUTPUT_MP4}")
    print(f"Using bundled FFmpeg: {ffmpeg_exe}")

    writer = imageio.get_writer(
        str(OUTPUT_MP4),
        fps=fps,
        codec="libx264",
        pixelformat="yuv420p",
        format="FFMPEG",
        macro_block_size=1,
        output_params=[
            "-crf", str(cfg["video"]["crf"]),
            "-preset", str(cfg["video"]["preset"]),
            "-movflags", "+faststart",
        ],
    )

    try:
        for fi in tqdm(range(total_frames), desc="Rendering frames", unit="f"):
            phase = fi * 0.22

            if fi < F_ACT1_END:
                # ── ACT 1: Opening Satellite Overview Reveal ────────────
                t = fi / max(1, F_ACT1_END - 1)
                zoom = lerp(1.00, 1.08, ease_in_out_cubic(t))
                world = Image.alpha_composite(base_overview, full_net_soft)
                frame = _zoom_crop_rgba(world, w / 2.0, h / 2.0, zoom, w, h)
                frame = Image.alpha_composite(frame, scrim_open)

                # Smooth title fade in/out
                fade_in = ease_out_cubic(min(1.0, fi / 30.0))
                fade_out = 1.0 - ease_in_out_cubic(max(0.0, (fi - (F_ACT1_END - 30)) / 30.0))
                ta = fade_in * fade_out

                ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)
                y_shift = int(20 * (1.0 - fade_in))
                t_eye = "GOOGLE MAPS TIMELINE"
                bb = d.textbbox((0, 0), t_eye, font=f_eyebrow)
                d.text(((w - (bb[2] - bb[0])) / 2, 160 + y_shift), t_eye, font=f_eyebrow, fill=(140, 224, 255, int(235 * ta)))

                t_yr = "2026"
                bb = d.textbbox((0, 0), t_yr, font=f_year)
                d.text(((w - (bb[2] - bb[0])) / 2, 200 + y_shift), t_yr, font=f_year, fill=(255, 255, 255, int(255 * ta)))

                t_sub = f"OCT — DEC  •  {outings_cnt} OUTINGS  •  {visible_km_total:,.0f} KM*"
                bb = d.textbbox((0, 0), t_sub, font=f_sub)
                d.text(((w - (bb[2] - bb[0])) / 2, 360 + y_shift), t_sub, font=f_sub, fill=(228, 236, 246, int(235 * ta)))

                t_nt = "*5 km home privacy zone excluded"
                bb = d.textbbox((0, 0), t_nt, font=f_note)
                d.text(((w - (bb[2] - bb[0])) / 2, 412 + y_shift), t_nt, font=f_note, fill=(185, 200, 218, int(195 * ta)))

                frame = Image.alpha_composite(frame, ov)
                frame = Image.alpha_composite(frame, legend_ov)
                frame = Image.alpha_composite(frame, attr_ov)

            elif fi < F_ACT2_END:
                # ── ACT 2: Progressive Chronological Journey Playback ───
                local_f = fi - F_ACT1_END
                t = local_f / max(1, (F_ACT2_END - F_ACT1_END) - 1)

                # Determine active public sub-segment & local progress fraction
                idx = int(np.searchsorted(cum_w_norm, t, side="right"))
                idx = min(idx, len(public_routes) - 1)
                w_prev = 0.0 if idx == 0 else float(cum_w_norm[idx - 1])
                w_cur = float(cum_w_norm[idx])
                seg_frac = max(0.0, min(1.0, (t - w_prev) / max(w_cur - w_prev, 1e-6)))

                completed = get_act2_completed(idx)
                active_r, active_pts = proj_core[idx]
                draw_pts, tip = _polyline_partial(active_pts, seg_frac)
                rgb = _hex_to_rgb(active_r["color"])

                # Active bright trail layer
                ag = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                ac = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                if len(draw_pts) >= 2:
                    ImageDraw.Draw(ag).line(draw_pts, fill=(*rgb, 175), width=14, joint="curve")
                    ImageDraw.Draw(ac).line(draw_pts, fill=(255, 255, 255, 248), width=4, joint="curve")
                    ag = ag.filter(ImageFilter.GaussianBlur(radius=6.0))

                world = Image.alpha_composite(base_core, completed)
                world = Image.alpha_composite(world, ag)
                world = Image.alpha_composite(world, ac)

                # Smoothly track active marker inside safe viewport using low-pass filter
                target_cx = max(w * 0.25, min(w * 0.75, tip[0]))
                target_cy = max(h * 0.25, min(h * 0.75, tip[1]))
                cam_cx = lerp(cam_cx, target_cx, 0.08)
                cam_cy = lerp(cam_cy, target_cy, 0.08)
                target_zoom = 1.04 + 0.14 * math.sin(t * math.pi)
                cam_zoom = lerp(cam_zoom, target_zoom, 0.06)

                frame = _zoom_crop_rgba(world, cam_cx, cam_cy, cam_zoom, w, h)

                # Project marker into zoomed screen space
                src_w, src_h = w / cam_zoom, h / cam_zoom
                left = max(0.0, min(w - src_w, cam_cx - src_w / 2.0))
                top = max(0.0, min(h - src_h, cam_cy - src_h / 2.0))
                mx = (tip[0] - left) * cam_zoom
                my = (tip[1] - top) * cam_zoom
                if -40 <= mx <= w + 40 and -40 <= my <= h + 40:
                    frame = _draw_pulsing_marker(frame, mx, my, rgb, phase)

                frame = Image.alpha_composite(frame, scrim_mid)

                # Smooth live HUD counter
                prev_km = 0.0 if idx == 0 else float(cum_km[idx - 1])
                cur_km = prev_km + active_r["visible_km"] * seg_frac
                month_lbl = _format_month_year(active_r["start_time"])
                mode_lbl = active_r["mode"].replace("IN_", "").replace("_", " ")

                hud = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                dh = ImageDraw.Draw(hud)
                dh.text((70, 95), month_lbl, font=f_hud_lbl, fill=(*rgb, 240))
                dh.text((70, 132), f"{cur_km:,.1f} KM", font=f_hud_big, fill=(255, 255, 255, 255))
                dh.text((70, 218), f"{mode_lbl}  •  OUTSIDE 5 KM PRIVACY ZONE", font=f_hud_sub, fill=(210, 220, 232, 225))
                frame = Image.alpha_composite(frame, hud)
                frame = Image.alpha_composite(frame, legend_ov)
                frame = Image.alpha_composite(frame, attr_ov)

                # Cross-dissolve first 15 frames smoothly from overview
                if local_f < 15:
                    blend_a = ease_in_out_cubic((local_f + 1) / 15.0)
                    prev_world = _zoom_crop_rgba(Image.alpha_composite(base_overview, full_net_soft), w / 2.0, h / 2.0, 1.08, w, h)
                    prev_world = Image.alpha_composite(prev_world, scrim_open)
                    prev_world = Image.alpha_composite(prev_world, legend_ov)
                    prev_world = Image.alpha_composite(prev_world, attr_ov)
                    frame = Image.blend(prev_world, frame, blend_a)

            elif fi < F_ACT3_END:
                # ── ACT 3: Hero Corridor Close-Up (z13) ─────────────────
                local_f = fi - F_ACT2_END
                t = local_f / max(1, (F_ACT3_END - F_ACT2_END) - 1)
                draw_frac = ease_in_out_cubic(min(1.0, t / 0.85))
                zoom = lerp(1.00, 1.12, ease_in_out_cubic(t))

                _, h_pts = proj_hero[hero_idx]
                h_draw, h_tip = _polyline_partial(h_pts, draw_frac)
                h_rgb = _hex_to_rgb(hero_route["color"])

                hg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                hc = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                if len(h_draw) >= 2:
                    ImageDraw.Draw(hg).line(h_draw, fill=(*h_rgb, 185), width=18, joint="curve")
                    ImageDraw.Draw(hc).line(h_draw, fill=(255, 255, 255, 250), width=4, joint="curve")
                    hg = hg.filter(ImageFilter.GaussianBlur(radius=8.5))

                world = Image.alpha_composite(base_hero, act3_bg_routes)
                world = Image.alpha_composite(world, hg)
                world = Image.alpha_composite(world, hc)

                h_cx = lerp(w / 2.0, max(w * 0.30, min(w * 0.70, h_tip[0])), 0.45)
                h_cy = lerp(h / 2.0, max(h * 0.30, min(h * 0.70, h_tip[1])), 0.45)
                frame = _zoom_crop_rgba(world, h_cx, h_cy, zoom, w, h)

                src_w, src_h = w / zoom, h / zoom
                left = max(0.0, min(w - src_w, h_cx - src_w / 2.0))
                top = max(0.0, min(h - src_h, h_cy - src_h / 2.0))
                mx = (h_tip[0] - left) * zoom
                my = (h_tip[1] - top) * zoom
                if -40 <= mx <= w + 40 and -40 <= my <= h + 40:
                    frame = _draw_pulsing_marker(frame, mx, my, h_rgb, phase)

                frame = Image.alpha_composite(frame, scrim_mid)
                hud = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                dh = ImageDraw.Draw(hud)
                dh.text((70, 95), "LONGEST VISIBLE CORRIDOR", font=f_hud_lbl, fill=(0, 229, 255, 240))
                dh.text((70, 132), f"{hero_route['visible_km']:.1f} KM", font=_load_font(74, bold=True), fill=(255, 255, 255, 255))
                mode_lbl = hero_route["mode"].replace("IN_", "").replace("_", " ")
                dh.text((70, 224), f"{mode_lbl}  •  {hero_route['start_time'][:10]}", font=f_hud_sub, fill=(215, 225, 236, 225))
                frame = Image.alpha_composite(frame, hud)
                frame = Image.alpha_composite(frame, attr_ov)

                if local_f < 18:
                    blend_a = ease_in_out_cubic((local_f + 1) / 18.0)
                    prev_full = Image.alpha_composite(base_core, get_act2_completed(len(public_routes)))
                    prev_full = Image.alpha_composite(prev_full, scrim_mid)
                    prev_full = Image.alpha_composite(prev_full, attr_ov)
                    frame = Image.blend(prev_full, frame, blend_a)

            else:
                # ── ACT 4: Pull-Back & Finale Statistics Card ───────────
                local_f = fi - F_ACT3_END
                dur4 = max(1, (total_frames - F_ACT3_END) - 1)
                t = local_f / dur4

                zoom = lerp(1.09, 1.00, ease_out_cubic(min(1.0, t / 0.45)))
                world = Image.alpha_composite(base_overview, full_net_bright)
                frame = _zoom_crop_rgba(world, w / 2.0, h / 2.0, zoom, w, h)
                frame = Image.alpha_composite(frame, scrim_fin)

                # Slide-up glass stats card + animated bars & count-up
                card_t = ease_out_cubic(min(1.0, max(0.0, (local_f - 12) / 42.0)))
                bar_t = ease_out_cubic(min(1.0, max(0.0, (local_f - 28) / 55.0)))
                y_off = int(90 * (1.0 - card_t))
                alpha_m = card_t

                card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                dc = ImageDraw.Draw(card)
                dc.rounded_rectangle(
                    (70, h - 570 + y_off, w - 70, h - 85 + y_off),
                    radius=34,
                    fill=(10, 15, 24, int(212 * alpha_m)),
                    outline=(255, 255, 255, int(48 * alpha_m)),
                    width=2,
                )
                dc.text((120, h - 525 + y_off), "2026 YEAR IN MOTION  •  PRIVACY MASKED", font=f_card_eye, fill=(0, 229, 255, int(240 * alpha_m)))
                shown_km = visible_km_total * bar_t
                dc.text((120, h - 487 + y_off), f"{shown_km:,.1f} KM", font=f_card_big, fill=(255, 255, 255, int(255 * alpha_m)))
                dc.text(
                    (120, h - 399 + y_off),
                    f"{outings_cnt} DISTINCT OUTINGS  •  {dest_pub_cnt} DESTINATIONS  (>5 KM)",
                    font=f_card_sub,
                    fill=(195, 208, 224, int(225 * alpha_m)),
                )

                ordered_modes = ["IN_TRAIN", "IN_PASSENGER_VEHICLE", "MOTORCYCLING", "WALKING", "CYCLING"]
                bar_y = h - 340 + y_off
                max_km = max(by_mode.values())
                for m_name in ordered_modes:
                    m_km = float(by_mode.get(m_name, 0.0))
                    rgb = _hex_to_rgb(mode_colors.get(m_name, "#B0BEC5"))
                    short = m_name.replace("IN_", "").replace("_", " ").title()
                    dc.text((120, bar_y), short, font=f_row_lbl, fill=(228, 236, 246, int(235 * alpha_m)))
                    dc.text((w - 235, bar_y), f"{m_km:,.0f} km", font=f_row_val, fill=(255, 255, 255, int(245 * alpha_m)))
                    bar_w = int(380 * (m_km / max_km) * bar_t)
                    dc.rounded_rectangle((380, bar_y + 9, 760, bar_y + 21), radius=6, fill=(255, 255, 255, int(36 * alpha_m)))
                    if bar_w > 2:
                        dc.rounded_rectangle((380, bar_y + 9, 380 + max(10, bar_w), bar_y + 21), radius=6, fill=(*rgb, int(245 * alpha_m)))
                    bar_y += 45

                frame = Image.alpha_composite(frame, card)
                frame = Image.alpha_composite(frame, attr_ov)

                # Smooth cross-dissolve from Act 3 hero close-up
                if local_f < 18:
                    blend_a = ease_in_out_cubic((local_f + 1) / 18.0)
                    prev_h = Image.alpha_composite(base_hero, act3_bg_routes)
                    prev_h = Image.alpha_composite(prev_h, scrim_mid)
                    prev_h = Image.alpha_composite(prev_h, attr_ov)
                    frame = Image.blend(prev_h, frame, blend_a)

            rgb_frame = frame.convert("RGB")
            if fi in qa_frame_indices:
                rgb_frame.save(QA_DIR / qa_frame_indices[fi], optimize=True)

            writer.append_data(np.asarray(rgb_frame, dtype=np.uint8))

    finally:
        writer.close()

    elapsed = time.time() - t0
    size_bytes = OUTPUT_MP4.stat().st_size
    print(f"\nDONE in {elapsed:.1f}s -> {OUTPUT_MP4} ({size_bytes / (1024 * 1024):.2f} MB)")
    return OUTPUT_MP4


if __name__ == "__main__":
    render_video()
