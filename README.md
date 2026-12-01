<div align="center">

# maoyu-photo-dynamic-poster

**Turn any photo into a gallery-grade `1080×1440` animated poster video — with two distinct creative engines.**

**English** | [简体中文](README_zh.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-v5.4-brightgreen.svg)](https://skills.sh/maomyu/maoyu-photo-dynamic-poster)

</div>

An open-source **Agent Skill** for Claude Code, Codex, OpenClaw, Antigravity, Cursor, and 70+ AI coding agents (**v5.4**).

- **Mode A · Artistic Dynamic Poster (Default · 100% Offline, Zero API Cost · Expanded to 21 Engines in v5.4!)** — Centered `3:4` poster card over full-bleed snapshot with **21 pure-offline visual engines**: **14 classic artistic media** (gouache flat-graphic, 3-plate risograph, crayon pastel, frosted inner-glow, stipple glow, skyline silhouette, etc.) + **7 brand-new v5.4 avant-garde aesthetics** (**Acid Graphics**, **Aura & Diffusion**, **Holographic Thin-Film Foil**, **2.5D Liquid Chrome**, **Parametric Topographic Iso-Contours**, **FLIR Thermal Imaging**, and **X-Ray Radiography**), all featuring **4-stage live drawing & organic physical growth** (`0% → 100%`).
- **Mode B · Mask Vision Poster (Full-Bleed Hybrid AI + Crisp Vector Typography)** — Full-bleed `1080×1440` editorial motion posters following a **3-stage seamless choreography**: *(1) Original photo smoothly builds into a designed poster first → (2) Chained Seedream 5.5 + Seedance 2.5 First-Last-Frame AI physical metamorphosis (zero 2D alpha ghosting, zero jerky beat-stutter) → (3) Rotating astrolabe graphics, frame-breaking depth overflow, real-time subject-over-text occlusion, and razor-sharp Playwright 2× vector typography locked at native 24fps.*

---

## Quick Install

```bash
npx -y skills add maomyu/maoyu-photo-dynamic-poster -g --all
```

---

## Dual-Mode Routing (Natural Language Auto-Detection)

| Prompt Triggers (EN / ZH) | Mode | Visual & Motion DNA |
|---|---|---|
| **"Make a dynamic poster"** / **"Acid Graphics / Liquid Chrome / Holographic / Thermal / X-Ray / Aura / Parametric poster"** / **「做动态海报」「随手拍变海报」「酸性/光晕/弥散/全息/液态金属/参数化/热成像/X光海报」** *(default)* | **Mode A: Artistic & Avant-Garde Dynamic Poster** *(100% offline · 21 engines)* | Original photo backdrop + centered `900×1200` `3:4` art card; 14 classic artistic media + 7 new v5.4 avant-garde physics/shader engines with `0% → 100%` 4-stage live growth |
| **"Mask poster"** / **"Mask Vision poster"** / **"I2V living poster"** / **「蒙版海报」「蒙版视界」「蒙版动态海报」「图生视频海报」** | **Mode B: Mask Vision Poster** *(`mode: "mask"` · v5.3)* | Full-bleed `1080×1440`; builds the poster on the original photo first so viewers absorb the design, then seamlessly chains Seedream 5.5 + Seedance 2.5 First-Last-Frame AI metamorphosis with crisp vector typography & smooth offline fallback |

---

## Mode B Showcase (New in v5.3 · Mask Vision: Original Poster First → Chained I2V Climax)

> **Golden Rule:** Never feed poster text into AI video models. Clean text-free plates drive AI physical motion & surreal metamorphosis, while **Playwright 2× vector typography** and **live depth occlusion / frame-breaking graphics** composite razor-sharp at native 24fps. *(GIFs below are compressed previews of `1080×1440` 24fps H.264 MP4s.)*

<table>
  <tr>
    <td align="center" width="33%">
      <img src="docs/demos/mask_01_tara_awakening.gif" width="260" alt="AWAKENED — prism_halo × dominion_split" /><br/>
      <strong>01 · AWAKENED / 度母·破壁苏醒</strong><br/>
      <code>prism_halo</code> × <code>dominion_split</code><br/>
      <sub>2D Thangka builds into a dark-studio chromatic-ring poster first → Seedance physically sculpts it into a 3D jade deity → glowing eyes, rising mudra hand, billowing golden silk passing solidly in front of <code>AWAKENED</code> + 3D neon halo & bursting petals</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/mask_02_piran_celestial.gif" width="260" alt="TIDAL INVASION — geo_slice × editorial_depth" /><br/>
      <strong>02 · TIDAL INVASION / 皮兰*星海入侵</strong><br/>
      <code>geo_slice</code> × <code>editorial_depth</code><br/>
      <sub>Living Adriatic harbor first slices into 4 parallel geometric climates with rotating astrolabe arcs → seamlessly transforms as a colossal crimson astronomical moon rises behind the bell tower and 4 glowing bioluminescent jellyfish & sky lanterns lift off the sea</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/mask_03_swans_breakout.gif" width="260" alt="BREAKOUT — neg_frame × frame_noir" /><br/>
      <strong>03 · BREAKOUT / 振翅破界</strong><br/>
      <code>neg_frame</code> × <code>frame_noir</code><br/>
      <sub>Calm true-color pond shifts outer world to crimson motion-blur noir with an 8-handle PS viewfinder box → foreground white swan surges off the water, spreading both colossal wings physically past the white frame borders with crimson-gold neon rim light</sub>
    </td>
  </tr>
</table>

### Mode B · 3-Stage Seamless Evolution Panorama (Original Poster → Physical Transition → Climax)

![Mode B 3-Stage Evolution Panorama](docs/demos/mask_v5_all_frames.jpg)

### Mode B · Hero Still Gallery

![Mode B Hero Still Gallery](docs/demos/mask_v5_showcase.jpg)

---

## Mode A Showcase · New in v5.4: 7 Avant-Garde Visual Engines (Covering 8 Aesthetics · 100% Offline)

> All 7 new avant-garde engines run **100% locally at 30fps (`0` external API credits)** via custom physical/optical shaders & 4-stage live growth (`0% → 100%`) in `scripts/avant_treatments.py` — never static LUT filters!

<table>
  <tr>
    <td align="center" width="25%">
      <img src="docs/demos/avant_01_cairo_acid.gif" width="200" alt="ACID ALLEY — acid_chrome × stepped" /><br/>
      <strong>01 · Acid Graphics</strong><br/>
      <code>acid_chrome</code> × <code>stepped</code><br/>
      <sub>Cyber lime grid & orbits → radial chrome wireframe → high-saturation liquid-warped psychedelic bands → rotating Y2K chrome starbursts</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/demos/avant_02_sakura_aura.gif" width="200" alt="AURA BLOOM — aura_diffusion × serif" /><br/>
      <strong>02 · Aura &amp; Diffusion</strong><br/>
      <code>aura_diffusion</code> × <code>serif</code><br/>
      <sub>Drifting pastel mesh clouds → soft-focus diffused silhouette → breathing concentric aura portal rings &amp; frosted light motes (<code>aura</code> / <code>mesh</code>)</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/demos/avant_03_tara_holo.gif" width="200" alt="HOLOGRAPHIC — holographic × masthead" /><br/>
      <strong>03 · Holographic Foil</strong><br/>
      <code>holographic</code> × <code>masthead</code><br/>
      <sub>Diagonal laser activates pearlescent bas-relief → real thin-film cosine interference spectrum shifts across every surface normal + diamond glints</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/demos/avant_04_apples_chrome.gif" width="200" alt="LIQUID CHROME — liquid_chrome × masthead" /><br/>
      <strong>04 · Liquid Chrome</strong><br/>
      <code>liquid_chrome</code> × <code>masthead</code><br/>
      <sub>Molten silver rims coalesce → 2.5D inflated pillow heightfield swells into silky C4D molten mercury with studio softbox MatCap + floating beads</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="25%">
      <img src="docs/demos/avant_05_piran_parametric.gif" width="200" alt="PARAMETRIC — parametric × transit" /><br/>
      <strong>05 · Parametricism</strong><br/>
      <code>parametric</code> × <code>transit</code><br/>
      <sub>CAD blueprint grid → major index contours plot outward → 24-band analytical anti-aliased iso-contours &amp; wave louvers → gold peak nodes</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/demos/avant_06_swans_thermal.gif" width="200" alt="THERMAL SIGNATURE — thermal_scan × bigtype" /><br/>
      <strong>06 · Thermal FLIR</strong><br/>
      <code>thermal_scan</code> × <code>bigtype</code><br/>
      <sub>Infrared laser scans cold indigo water → living heat conducts violet → crimson → orange → 37.8°C white-hot + isotherms &amp; calibrated scale bar</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/demos/avant_07_thames_xray.gif" width="200" alt="X-RAY STRUCTURE — xray_scan × corners" /><br/>
      <strong>07 · X-Ray Radiography</strong><br/>
      <code>xray_scan</code> × <code>corners</code><br/>
      <sub>Radiographic ruler ticks → kVp exposure slit sweeps down → bright sky turns pitch-black air while cobalt tissue &amp; bone-white trusses illuminate</sub>
    </td>
    <td align="center" width="25%">
      <strong>7 New Engines · 17 Palettes</strong><br/><br/>
      <code>acid_chrome</code> · <code>aura_diffusion</code><br/>
      <code>holographic</code> · <code>liquid_chrome</code><br/>
      <code>parametric</code> · <code>thermal_scan</code><br/>
      <code>xray_scan</code><br/><br/>
      <sub>All 8 aesthetics are also mapped to Mode B Seedream 5.5 + Seedance 2.5 prompts in <code>mask-cinema-dna.md</code>!</sub>
    </td>
  </tr>
</table>

### Mode A v5.4 · 56-Frame Avant-Garde Live-Growth Panorama (7 Styles × 8 Stages)

![Mode A v5.4 56-Frame Avant-Garde Live-Growth Panorama](docs/demos/avant_v54_all_frames.jpg)

### Mode A v5.4 · 7 Avant-Garde Hero Card Gallery

![Mode A v5.4 7 Avant-Garde Hero Card Gallery](docs/demos/avant_v54_showcase.jpg)

---

## Mode A Showcase · Classic Artistic Media (14 Offline Live-Drawing Engines)

> All 6 pieces below were generated **100% offline with zero external paid APIs** from ordinary snapshots (`1080×1440` 30fps H.264 MP4 compressed to GIF for preview):

<table>
  <tr>
    <td align="center" width="33%">
      <img src="docs/demos/01_swans_stipple.gif" width="260" alt="THE WHITE PROCESSION — stipple_glow × corners" /><br/>
      <strong>01 · THE WHITE PROCESSION / 静水行舟</strong><br/>
      <code>stipple_glow</code> × <code>corners</code><br/>
      <sub>Dark emerald water → concentric glowing ripples expand → swan family condenses from luminous stardust → living sine-wave reflections</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/02_piran_flat.gif" width="260" alt="ADRIATIC BELLS — flat_graphic × split" /><br/>
      <strong>02 · ADRIATIC BELLS / 亚得里亚钟声</strong><br/>
      <code>flat_graphic</code> × <code>split</code><br/>
      <sub>Blank cream paper → live ink outlines radiate from the bell tower → 3-pass navy/ochre/terracotta gouache washes → shimmering harbor ripples</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/03_cairo_riso.gif" width="260" alt="OLD STREET — risograph × transit" /><br/>
      <strong>03 · OLD STREET → LIGHT / 旧城长街</strong><br/>
      <code>risograph</code> × <code>transit</code><br/>
      <sub>Blank cotton stock → vanishing-point cobalt wireframe burst → 3 physical ink roller passes (Klein blue / coral / gold) + 6fps misregistration boil</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="33%">
      <img src="docs/demos/04_thames_silhouette.gif" width="260" alt="THAMES DUSK — silhouette × serif" /><br/>
      <strong>04 · THAMES DUSK / 静待暮色沉入泰晤士</strong><br/>
      <code>silhouette</code> × <code>serif</code><br/>
      <sub>Golden sunset sky → skyline & steel bridge trusses enter → dusk deepens into starry night as real window lights twinkle on + rising moon & meteors</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/05_apples_crayon.gif" width="260" alt="ORCHARD STILL LIFE — crayon_pastel × swatch" /><br/>
      <strong>05 · ORCHARD STILL LIFE</strong><br/>
      <code>crayon_pastel</code> × <code>swatch</code><br/>
      <sub>Cold-press paper → live charcoal contour sketching → dual-pass diagonal oil-pastel shading → 6fps hand-drawn line boil</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/06_sakura_innerglow.gif" width="260" alt="SPRING APERTURE — inner_glow × stepped" /><br/>
      <strong>06 · SPRING APERTURE / 仰望春天的天窗</strong><br/>
      <code>inner_glow</code> × <code>stepped</code><br/>
      <sub>Clear blue sky → dark branches grow inward → hand-drawn petals bloom in clusters → frosted inner-glow blush + 28 drifting cherry petals</sub>
    </td>
  </tr>
</table>

### Mode A · 8-Stage Live Growth Panorama (`0.25s → 8.97s`)

![Mode A 8-Stage Live Growth Panorama](docs/demos/growth_6_frames.jpg)

### Mode A · Hero Poster Card Gallery

![Mode A Hero Poster Card Gallery](docs/demos/showcase_6.jpg)

---

## Key Features

### Mode A · Artistic & Avant-Garde Dynamic Posters (21 Engines × 8 Swiss/Editorial Layouts · Offline)
- **7 New Avant-Garde Physics/Shader Engines (v5.4)**: `acid_chrome` (Y2K liquid warp + chrome contour + starbursts), `aura_diffusion` (drifting pastel mesh + concentric breathing aura rings, `variant: "aura" | "mesh"`), `holographic` (real thin-film optical interference rainbow foil), `liquid_chrome` (smooth 2.5D inflated molten mercury MatCap), `parametric` (24-band analytical topographic iso-contours + architectural wave louvers), `thermal_scan` (FLIR Ironbow/Plasma heat conduction + isotherms + scale bar), `xray_scan` (translucent cobalt radiography + surgical bone-white internal trusses/ribs).
- **14 Classic Artistic Media**: `flat_graphic` (outward ink linework → 3-pass gouache washes), `risograph` (vanishing-point wireframe → 3 physical ink rollers + 6fps boil), `crayon_pastel` (live charcoal contours → dual-pass pastel), `inner_glow` (inward branches → frosted luminescence + falling petals), `stipple_glow` (dark-water ripples → stardust), `silhouette` (sunset → starry night real building window lights + rising moon), plus `lineart`, `glow`, `burn`, `cutout`, and photo-preserving cinema modes (`selective_depth`, `editorial_loupe`, `masthead_film`, `sticker_cinema`).

### Mode B · Mask Vision Posters (6 Kinetic Engines × 4 Editorial Depth Layouts · Hybrid I2V)
- **6 Visual Engines**: `prism_halo` (dark studio 3D halo + live per-frame foreground depth occlusion), `geo_slice` (multi-climate geometric slicing + counter-rotating astrolabe rings), `neg_frame` (crimson motion-blur noir + 8-handle PS viewfinder + connected-component frame-breaking breakout & neon rim glow), `eclipse_cut` (blood moon → blazing golden eclipse), `wire_portal` (3D wireframe dual-world portal), `beat_assemble` (staggered dark-stage architectural panels).
- **Chained Multi-Act I2V (`K0 → P_step1 → K1 → K2`)**: Builds a recognizable poster directly on the original photo first (`act1_from: "styled"` / `"raw"`), then chains **Seedream 5.5** keyframe re-imagination + **Seedance 2.5 Flash** First-Last-Frame video segments via `vidmuse` CLI — **zero 2D alpha crossfade ghosting, zero jerky beat-stutter, locked 1:1 native 24fps**.
- **2-Layer SHA-1 Local Cache**: Reimagined keyframes (`reimagine_cache/`) and AI videos (`i2v_cache/`) are cached automatically by content hash — tweaking typography, layouts, or graphic overlays costs **0 credits**. Runs a silky offline fallback when `i2v.enabled: false`.

---

## Usage

### Via AI Agent
After installing, simply send any photo in your AI agent chat:
- **Mode A (default)**: *"Use `maoyu-photo-dynamic-poster` to turn this photo into an artistic dynamic poster."*
- **Mode B (Mask Vision)**: *"Use `maoyu-photo-dynamic-poster` to make a Mask Vision living poster from this photo — build the original poster first, then chain a bold I2V metamorphosis."*

### Via CLI
```bash
# 1. Analyze subject/sky masks & generate treatment contact sheets
python3 skills/maoyu-photo-dynamic-poster/scripts/dynposter.py analyze photo.jpg --work ./out/art_work
python3 skills/maoyu-photo-dynamic-poster/scripts/dynposter.py analyze photo.jpg --mode mask --work ./out/mask_work

# 2. Fast zero-credit hero still check (4-8s) to inspect typography & framing
python3 skills/maoyu-photo-dynamic-poster/scripts/dynposter.py render spec.json --still

# 3. Render full 1080x1440 MP4 + still + 8-frame evolution contact sheet
python3 skills/maoyu-photo-dynamic-poster/scripts/dynposter.py render spec.json

# 4. Concatenate multiple dynamic posters into a showcase reel (auto-normalizes fps & size)
python3 skills/maoyu-photo-dynamic-poster/scripts/dynposter.py concat 01.mp4 02.mp4 03.mp4 --out reel.mp4
```

- Spec & schema reference: [skills/maoyu-photo-dynamic-poster/references/spec.md](skills/maoyu-photo-dynamic-poster/references/spec.md)
- Mode A visual DNA: [skills/maoyu-photo-dynamic-poster/references/style-dna.md](skills/maoyu-photo-dynamic-poster/references/style-dna.md)
- Mode B Mask Vision DNA: [skills/maoyu-photo-dynamic-poster/references/mask-cinema-dna.md](skills/maoyu-photo-dynamic-poster/references/mask-cinema-dna.md)

---

## Requirements

- **OS**: macOS (uses native Apple Vision Framework for foreground segmentation via auto-compiled `segment.swift`; gracefully falls back to contrast segmentation without Swift).
- **Python 3.10+**:
  ```bash
  pip install numpy opencv-python Pillow playwright
  playwright install chromium
  ```
- **FFmpeg**: `brew install ffmpeg`
- **Optional (Mode B AI I2V)**: Authenticated `vidmuse` CLI for Seedream 5.5 image editing & Seedance 2.5 Flash First-Last-Frame video generation (omit or set `"i2v": {"enabled": false}` for smooth offline rendering).

---

## Repository Structure

```text
maoyu-photo-dynamic-poster/
├── LICENSE
├── README.md                             # English README
├── README_zh.md                          # 简体中文 README
├── docs/
│   └── demos/                            # Showcase GIFs & panoramas (not downloaded by `skills add`)
└── skills/
    └── maoyu-photo-dynamic-poster/
        ├── SKILL.md
        ├── references/
        │   ├── mask-cinema-dna.md        # Mode B: 3-stage chained Mask Vision DNA
        │   ├── spec.md                   # Complete dual-mode spec.json reference
        │   └── style-dna.md              # Mode A: 21 artistic & avant-garde media + 8 layouts DNA
        └── scripts/
            ├── dynposter.py              # Unified CLI & Mode A live-growth renderer
            ├── avant_treatments.py       # 7 v5.4 pure-offline avant-garde visual engines (17 palettes)
            ├── mask_cinema.py            # Mode B Mask Vision engine (astrolabe, breakout, depth occlusion)
            ├── vidmuse_i2v.py            # Async VidMuse wrapper (Seedream 5.5 + Seedance 2.5 + SHA-1 cache)
            ├── typeset.py                # Playwright 2x vector typography renderer
            └── segment.swift             # macOS Apple Vision subject segmenter
```

## License

MIT License — see [LICENSE](LICENSE) for details.
