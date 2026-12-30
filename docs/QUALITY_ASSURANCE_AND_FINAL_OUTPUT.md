# Quality Assurance and Final Output

## Final Video Deliverable

- **Path:** [google_maps_timeline_2026.mp4](file:///d:/Google%20Trips%202026%20video/outputs/final/google_maps_timeline_2026.mp4)
- **File Size:** **`55.03 MB`** (`57,699,293` bytes)
- **Render Duration:** `269.4 s` (`4 min 29 s`)

---

## Technical Stream Verification

Verified with bundled `ffmpeg version 9.0.2` (`imageio-ffmpeg 0.8.2`) and `imageio.get_reader`:

| Field | Verified Value | Status |
| :--- | :--- | :--- |
| Container | `mov,mp4,m4a,3gp,3g2,mj2` (`isom / avc1`) | `PASS` |
| Video Codec | `h264 (High)` (`libx264`) | `PASS` |
| Pixel Format | `yuv420p (progressive)` | `PASS` |
| Resolution | `1080 × 1920` (Vertical `9:16`) | `PASS` |
| Frame Rate | `30.0 fps` (`30 tbr`, `15360 tbn`) | `PASS` |
| Duration | `00:00:52.00` (`1,560` frames) | `PASS` |
| Bitrate | `8,876 kb/s` (video stream `8,873 kb/s`) | `PASS` |
| Faststart Atom | `-movflags +faststart` enabled | `PASS` |
| Sample Decode Test | Frames `0`, `780`, `1559` decoded cleanly `(1920, 1080, 3)` | `PASS` |

---

## Visual QA Frame Inspection

Eight milestone PNG frames were extracted automatically during rendering into `logs/render_qa_frames/`:

| Frame File | Timeline Position | Inspection Result |
| :--- | :--- | :--- |
| `qa_01_start.png` | Frame `0` (`0.0 s`) | Clean opening satellite frame, privacy gap visible |
| `qa_02_opening_title.png` | Frame `105` (`3.5 s`) | Crisp `2026` title, `OCT — DEC • 73 OUTINGS • 763 KM*`, legend & attribution legible |
| `qa_03_transition_to_journey.png` | Frame `210` (`7.0 s`) | Smooth transition into `OCTOBER 2026 • 7.8 KM` with glowing yellow cycling marker centered |
| `qa_04_mid_journey.png` | Frame `600` (`20.0 s`) | Sharp `z12` view, active white-cyan train trail, marker locked on tip (`NOVEMBER 2026 • 356.2 KM`) |
| `qa_05_hero_corridor_start.png` | Frame `1065` (`35.5 s`) | Smooth cross-dissolve into `z13` hero corridor |
| `qa_06_hero_corridor_mid.png` | Frame `1170` (`39.0 s`) | Crisp `33.7 KM` longest visible corridor, pulsing marker at apex, real river/terrain relief |
| `qa_07_transition_to_finale.png` | Frame `1320` (`44.0 s`) | Smooth pull-back to full `z11` network |
| `qa_08_ending_finale.png` | Frame `1545` (`51.5 s`) | Glass card with `763.4 KM`, `73 DISTINCT OUTINGS • 22 DESTINATIONS (>5 KM)`, all `5` modes (`633 / 63 / 56 / 8 / 3 km`), clear attribution |

No missing frames, flickering, marker jumps, off-screen dropouts, or visual artifacts were found.

---

## Approved Preview Frames (`outputs/previews/`)

| Preview File | Size | Purpose |
| :--- | ---: | :--- |
| `01_opening_overview.png` | `3,658,211` bytes | Title & privacy-masked overview (`z11`) |
| `02_mid_journey_glow.png` | `3,707,398` bytes | Mid-journey active route & marker (`z12`) |
| `03_closeup_hero_route.png` | `3,708,393` bytes | Hero corridor close-up & 3D relief (`z13`) |
| `04_finale_stats.png` | `3,308,614` bytes | Complete 5-mode finale stats card (`z11`) |

---

## Final Integrity Confirmation

- **`Timeline.json`:** Verified untouched at exact original size **`15,110,100` bytes**.
- **Privacy Guarantee:** Final video used exclusively `routes_public.json` after exact AEQD continuous-segment clipping (`0` vertices and `0` segments inside `5.0 km`, closest point `5.005 km` continuous / `5.004 km` geodesic sample).
- **Preserved Artifacts:** All intermediate datasets, audit reports, tile caches (`146` satellite + `146` terrain), approved preview frames, QA milestone frames, and source modules remain intact.
