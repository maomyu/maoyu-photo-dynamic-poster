"""7 Avant-Garde Pure-Offline 4-Stage Visual Engines for Mode A (v5.4).

Each engine plugs directly into dynposter.py's Treatment interface (900x1200 card,
30fps H.264, zero external API cost) and implements a genuine 4-stage physical
growth / live drawing / optical exposure process:

  1. acid_chrome    — 酸性设计 (Acid Graphics / Y2K liquid warp + chrome contour + starbursts)
  2. aura_diffusion — 光晕美学 & 弥散美学 (Aura & Fluid Diffusion Mesh, variant="aura"|"mesh")
  3. holographic    — 全息美学 (Thin-film optical interference rainbow foil + prismatic caustics)
  4. liquid_chrome  — 液态金属 (2.5D heightfield normal-map + studio Chrome MatCap + capillary waves)
  5. parametric     — 参数化设计 (26-band analytical topographic iso-contours + architectural louvers)
  6. thermal_scan   — 热成像美学 (FLIR Ironbow/Plasma heat diffusion + glowing isotherms + scale bar)
  7. xray_scan      — X光透视艺术 (Logarithmic radiographic attenuation + internal rib/vein glow)
"""
from __future__ import annotations

import math

import cv2
import numpy as np

CW, CH = 900, 1200
F32 = np.float32

AVANT_PRESETS = {
    # 1. Acid Graphics
    "acid_lime": dict(bg="#07080b", lo="#4816b8", mid="#ff249e", hi="#c6ff1a", chrome="#f2f7ff", accent="#c6ff1a", ink="#f3ff9c"),
    "acid_cyber": dict(bg="#060812", lo="#1038ff", mid="#00f0ff", hi="#ff2ea6", chrome="#ffffff", accent="#00f0ff", ink="#e8fbff"),
    # 2 & 3. Aura & Diffusion
    "aura_dream": dict(bg="#0a0816", c1="#ff4d9e", c2="#6a5cff", c3="#26e8ff", core="#fff6eb", accent="#ff6bb5", ink="#ffffff"),
    "aura_peach": dict(bg="#faf3ea", c1="#ff6a42", c2="#ff3c8a", c3="#6b7bff", core="#fff9f0", accent="#ff5840", ink="#1a1423"),
    "aura_jade": dict(bg="#071418", c1="#1ef2a8", c2="#3298ff", c3="#b86bff", core="#f2fffb", accent="#48ffc2", ink="#f0fffb"),
    # 4. Holographic
    "holo_pearl": dict(bg="#e8edf6", shadow="#161b2e", foil="#d8e4ff", accent="#7c66ff", ink="#121629"),
    "holo_noir": dict(bg="#090b14", shadow="#080a12", foil="#a8c8ff", accent="#4ef2ff", ink="#f2f7ff"),
    # 5. Liquid Chrome
    "chrome_silver": dict(bg="#080a0e", dark="#050609", mid="#6d788c", hi="#ffffff", tint="#8ec8ff", accent="#c4dcff", ink="#f2f6ff"),
    "chrome_gold": dict(bg="#0c0905", dark="#0b0703", mid="#9c7224", hi="#fff8d6", tint="#ffb838", accent="#ffd466", ink="#fff5da"),
    "chrome_rose": dict(bg="#0e080c", dark="#0d060a", mid="#8f5a74", hi="#fff0f6", tint="#ff8ec8", accent="#ffa8d6", ink="#fff0f7"),
    # 6. Parametric
    "param_ivory": dict(bg="#f4f1ea", fin="#e2ddd2", line="#181c26", accent="#ff3c1f", grid="#c6c2b8", ink="#151820"),
    "param_blueprint": dict(bg="#071224", fin="#0d2244", line="#58d6ff", accent="#ffe14a", grid="#183862", ink="#eaf6ff"),
    "param_obsidian": dict(bg="#090a0d", fin="#151820", line="#e8edf5", accent="#3cff9a", grid="#242936", ink="#f2f5fa"),
    # 7. Thermal Imaging
    "thermal_iron": dict(bg="#04020f", accent="#ff6b2b", ink="#fff5de", mode="iron"),
    "thermal_plasma": dict(bg="#030816", accent="#30f0ff", ink="#f0fbff", mode="plasma"),
    # 8. X-Ray Radiography
    "xray_cobalt": dict(bg="#02060c", tint="#1878b5", mid="#52c8ee", bone="#ebfcff", accent="#48dcff", ink="#dff8ff"),
    "xray_silver": dict(bg="#030406", tint="#4e5e72", mid="#9eb2c8", bone="#f5f8fc", accent="#9cc8ff", ink="#eef4fc"),
}

AVANT_DEFAULTS = {
    "acid_chrome": dict(layout="stepped", palette="acid_lime"),
    "aura_diffusion": dict(layout="serif", palette="aura_dream"),
    "holographic": dict(layout="masthead", palette="holo_noir"),
    "liquid_chrome": dict(layout="masthead", palette="chrome_silver"),
    "parametric": dict(layout="transit", palette="param_blueprint"),
    "thermal_scan": dict(layout="bigtype", palette="thermal_iron"),
    "xray_scan": dict(layout="corners", palette="xray_cobalt"),
}


# ------------------------------------------------------------------ compact math helpers
def hex2rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], F32) / 255.0


def clamp01(x: np.ndarray) -> np.ndarray:
    return np.clip(x, 0.0, 1.0).astype(F32)


def lum(img: np.ndarray) -> np.ndarray:
    return (img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114).astype(F32)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out(x: float) -> float:
    x = min(1.0, max(0.0, float(x)))
    return 1.0 - (1.0 - x) ** 3


def ease_in_out(x: float) -> float:
    x = min(1.0, max(0.0, float(x)))
    return x * x * (3.0 - 2.0 * x)


def blur(a: np.ndarray, s: float) -> np.ndarray:
    if s <= 0:
        return a
    if s > 8:
        k = 4
        h, w = a.shape[:2]
        sm = cv2.resize(a, (max(1, w // k), max(1, h // k)), interpolation=cv2.INTER_AREA)
        sm = cv2.GaussianBlur(sm, (0, 0), s / k)
        return cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(a, (0, 0), s)


def over(dst: np.ndarray, rgb: np.ndarray, a: np.ndarray) -> np.ndarray:
    a = a[..., None] if a.ndim == 2 else a
    return dst * (1.0 - a) + rgb * a


def screen(dst: np.ndarray, add: np.ndarray) -> np.ndarray:
    return 1.0 - (1.0 - dst) * (1.0 - np.clip(add, 0.0, 1.0))


def gradient_ramp(val: np.ndarray, stops: list[tuple[float, str]]) -> np.ndarray:
    """Vectorized multi-stop RGB LUT mapping for [0,1] scalar fields."""
    v = np.clip(val, 0.0, 1.0)
    pos = np.array([s[0] for s in stops], F32)
    cols = np.stack([hex2rgb(s[1]) for s in stops], axis=0)
    out = np.empty(v.shape + (3,), F32)
    flat = v.ravel()
    for ch in range(3):
        out[..., ch] = np.interp(flat, pos, cols[:, ch]).reshape(v.shape)
    return out


def _draw_starburst(lay: np.ndarray, cx: float, cy: float, r_out: float, r_in: float,
                    angle_deg: float = 0.0, points: int = 4, val: float = 1.0):
    """Crisp Y2K / Acid 4-point or 8-point concave chrome starburst."""
    pts = []
    for i in range(points * 2):
        th = math.radians(angle_deg + i * (180.0 / points))
        r = r_out if (i % 2 == 0) else r_in
        pts.append([int(round(cx + math.cos(th) * r)), int(round(cy + math.sin(th) * r))])
    cv2.fillPoly(lay, [np.array(pts, np.int32)], float(val), cv2.LINE_AA)


def _subject_mask(c, min_cov: float = 0.07, max_cov: float = 0.86) -> tuple[np.ndarray, bool]:
    """Return (soft_mask, is_isolated_subject).
    Prevents tiny or corner-stuck spurious Vision/blob detections from crushing full-scene photos."""
    if c.subj is not None:
        m_bin = (c.subj > 0.5)
        cov = float(m_bin.mean())
        if min_cov <= cov <= max_cov:
            ys, xs = np.where(m_bin)
            cy, cx = float(ys.mean()) / CH, float(xs.mean()) / CW
            # Reject small blobs stuck at extreme corners/edges (classic contrast-blob false positive!)
            edge_stuck = cov < 0.22 and (cy > 0.78 or cy < 0.20 or cx < 0.18 or cx > 0.82)
            if not edge_stuck:
                return blur(np.clip(c.subj, 0.0, 1.0), 1.5), True
    # Generous full-frame soft presence for landscapes / streets / botanical canopies
    d = np.sqrt(((c.xx - CW * 0.5) / (CW * 0.68)) ** 2 + ((c.yy - CH * 0.50) / (CH * 0.64)) ** 2)
    return (0.55 + 0.45 * smoothstep(1.25, 0.35, d)).astype(F32), False


def _readability_vignette(rgb: np.ndarray, dark_bg: bool = True, top: float = 0.34, bot: float = 0.42) -> np.ndarray:
    vy = np.linspace(0, 1, CH, dtype=F32)[:, None]
    vig = (smoothstep(0.24, 0.0, vy) * top + smoothstep(0.76, 1.0, vy) * bot)[..., None]
    if dark_bg:
        return rgb * (1.0 - vig)
    return rgb * (1.0 - vig * 0.45) + vig * 0.45


def make_avant_treatments(BaseTreatment):
    """Build the 7 avant-garde Treatment subclasses inheriting dynposter.Treatment cleanly."""

    class AcidChrome(BaseTreatment):
        """1. 酸性设计 (Acid Graphics): Y2K cyber grid + chrome starbursts + high-saturation
        liquid-warped psychedelic bands + razor chrome contours + chromatic fringe."""
        name = "acid_chrome"
        hero_p = 0.90

        def setup(self):
            c = self.c
            self.bg_c = self.col("bg", "#07080b")
            self.lo_c = self.col("lo", "#4816b8")
            self.mid_c = self.col("mid", "#ff249e")
            self.hi_c = self.col("hi", "#c6ff1a")
            self.chr_c = self.col("chrome", "#f2f7ff")

            # Equalized high-contrast structure for punchy acid posterization
            L = lum(c.img)
            u8 = np.uint8(np.clip(L * 255, 0, 255))
            clahe = cv2.createCLAHE(clipLimit=3.2, tileGridSize=(8, 8))
            Le = clahe.apply(u8).astype(F32) / 255.0
            self.Le = blur(Le, 0.8)

            # Psychedelic 5-stop acid gradient map + subtle halftone screen texture
            acid = gradient_ramp(self.Le, [
                (0.00, self.P.get("bg", "#07080b")),
                (0.26, self.P.get("lo", "#4816b8")),
                (0.54, self.P.get("mid", "#ff249e")),
                (0.78, self.P.get("hi", "#c6ff1a")),
                (0.95, self.P.get("chrome", "#f2f7ff")),
            ])
            # Fine halftone dots in midtones for authentic underground print grit
            dot = 0.5 + 0.5 * np.sin(c.xx * 0.92 + c.yy * 0.42) * np.sin(c.xx * 0.42 - c.yy * 0.92)
            mid_band = smoothstep(0.18, 0.45, self.Le) * smoothstep(0.90, 0.62, self.Le)
            self.acid_art = clamp01(acid * (1.0 - 0.16 * mid_band[..., None] * (dot < 0.35)[..., None]))

            # Sharp chrome metallic contour wireframe
            sm = cv2.bilateralFilter(u8, 7, 45, 7)
            ed = cv2.Canny(sm, 45, 125).astype(F32) / 255.0
            k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            self.edges = blur(cv2.dilate(ed, k3), 0.6)

            # Perspective Y2K wireframe grid + central distortion oval
            grid = np.zeros((CH, CW), F32)
            for gx in range(0, CW, 60):
                cv2.line(grid, (gx, 0), (gx, CH), 0.28, 1)
            for gy in range(0, CH, 60):
                cv2.line(grid, (0, gy), (CW, gy), 0.28, 1)
            for r_ell in (240, 310, 380):
                cv2.ellipse(grid, (CW // 2, int(CH * 0.50)), (r_ell, int(r_ell * 0.42)), -18, 0, 360, 0.72, 2, cv2.LINE_AA)
            self.grid = grid

            # Subject focus mask + radial reveal distance
            self.subj_m, self.has_subj = _subject_mask(c)
            self.r_dist = np.sqrt(((c.xx - CW * 0.5) / (CW * 0.56)) ** 2 + ((c.yy - CH * 0.5) / (CH * 0.54)) ** 2)

        def base(self, t):
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            rgb = screen(rgb, self.hi_c[None, None] * (self.grid * 0.18)[..., None])
            return clamp01(rgb + self.c.grain)

        def frame(self, t, p, show):
            c = self.c
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            if not show:
                return clamp01(rgb + c.grain), None

            # Stage 1 (0.00 -> 0.26): Cyber grid & distorted orbital ellipses illuminate
            k1 = ease_out(min(1.0, p / 0.26))
            rgb = screen(rgb, self.hi_c[None, None] * (self.grid * 0.52 * k1)[..., None])

            # Stage 2 (0.16 -> 0.52): Chrome contour wireframe traces outward radially
            k2 = ease_out(max(0.0, (p - 0.16) / 0.36))
            if k2 > 0.01:
                w_rad = smoothstep(k2 * 1.25, k2 * 1.25 - 0.18, self.r_dist)
                rgb = screen(rgb, self.chr_c[None, None] * (self.edges * w_rad * 0.92)[..., None])

            # Stage 3 (0.38 -> 0.76): Liquid-warped psychedelic acid bands flood in!
            k3 = ease_out(max(0.0, (p - 0.38) / 0.38))
            if k3 > 0.01:
                # Continuous liquid psychedelic warp (subtle enough to keep subject crystal-recognizable!)
                warp_amt = (5.0 + 7.5 * (1.0 - k3 * 0.35)) * float(c.params.get("warp", 1.0))
                dx = warp_amt * np.sin(c.yy * 0.018 - t * 2.4) * np.cos(c.xx * 0.010 + t * 1.1)
                dy = warp_amt * 0.55 * np.cos(c.xx * 0.016 + t * 1.9)
                mx = np.clip(c.xx + dx, 0, CW - 1).astype(F32)
                my = np.clip(c.yy + dy, 0, CH - 1).astype(F32)
                warped = cv2.remap(self.acid_art, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                # Subtle chromatic RGB dispersion on warped highlights
                sh = int(round(3.5 + 2.5 * math.sin(t * 2.2)))
                if sh > 0:
                    w_chr = warped.copy()
                    w_chr[:, sh:, 0] = warped[:, :-sh, 0]
                    w_chr[:, :-sh, 2] = warped[:, sh:, 2]
                    warped = warped * 0.65 + w_chr * 0.35
                # Reveal organically along liquid wave front
                wf = smoothstep(k3 * 1.22, k3 * 1.22 - 0.22, self.r_dist * 0.75 + (1.0 - self.Le) * 0.30)
                sub_w = (0.35 + 0.65 * self.subj_m) if self.has_subj else (0.72 + 0.28 * self.subj_m)
                rgb = over(rgb, warped, wf * sub_w)
                # Re-assert razor chrome contour rim on top
                rgb = screen(rgb, self.chr_c[None, None] * (self.edges * wf * 0.62)[..., None])

            # Stage 4 (0.68 -> 1.00): Rotating Y2K chrome starbursts + diagonal chrome sheen sweep!
            k4 = ease_out(max(0.0, (p - 0.68) / 0.32))
            if k4 > 0.01:
                st = np.zeros((CH, CW), F32)
                _draw_starburst(st, CW * 0.82, CH * 0.24, 54 * k4, 9 * k4, angle_deg=t * 24.0, points=4)
                _draw_starburst(st, CW * 0.16, CH * 0.74, 42 * k4, 7 * k4, angle_deg=-t * 18.0, points=4)
                _draw_starburst(st, CW * 0.86, CH * 0.78, 22 * k4, 4 * k4, angle_deg=t * 35.0, points=4)
                rgb = screen(rgb, self.hi_c[None, None] * (blur(st, 9.0) * 0.75)[..., None])
                rgb = over(rgb, self.chr_c[None, None], st * 0.96)
                # Diagonal glossy chrome sheen sweep
                sw_pos = -0.35 + ((t * 0.28) % 1.8)
                diag = (c.xx / CW + c.yy / CH) * 0.5
                sheen = np.exp(-((diag - sw_pos) / 0.06) ** 2) * 0.28 * k4 * self.Le
                rgb = screen(rgb, self.chr_c[None, None] * sheen[..., None])

            rgb = _readability_vignette(rgb, dark_bg=True, top=0.44, bot=0.40)
            return clamp01(rgb + c.grain), None

    class AuraDiffusion(BaseTreatment):
        """2 & 3. 光晕美学 & 弥散美学 (Aura & Fluid Diffusion Mesh):
        Supports params.variant = 'aura' (ethereal glowing contours + concentric energy rings)
        or 'mesh' (boundary-less fluid gradient mesh diffusing out of the photo's real color mood)."""
        name = "aura_diffusion"
        hero_p = 0.88

        def setup(self):
            c = self.c
            self.bg_c = self.col("bg", "#0a0816")
            self.dark_bg = float(lum(self.bg_c[None, None])[0, 0]) < 0.45
            self.c1 = self.col("c1", "#ff4d9e")
            self.c2 = self.col("c2", "#6a5cff")
            self.c3 = self.col("c3", "#26e8ff")
            self.core = self.col("core", "#fff6eb")
            self.variant = str(c.params.get("variant", "aura"))

            # Multi-scale diffused photo layers (dreamy ethereal blur -> soft mid focus + luminous halo bloom)
            img = c.img
            L = lum(img)
            g = L[..., None]
            vivid = clamp01(g + (img - g) * 1.48)
            # Soft ethereal pastel-tinted bloom so photo merges seamlessly into the aura field
            bloom_src = np.clip(vivid - 0.52, 0.0, 1.0) * 1.9
            dream_bloom = blur(bloom_src, 18.0)
            self.soft_far = blur(vivid, 44.0)
            self.soft_mid = clamp01(screen(blur(vivid, 11.0), dream_bloom * 0.55))
            self.soft_near = clamp01(screen(blur(vivid, 2.8), dream_bloom * 0.62))

            # Luminous botanical/structural petal rim glow for full-scene dreaminess
            u8 = np.uint8(np.clip(L * 255, 0, 255))
            gx = cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3)
            edge_l = np.clip(np.sqrt(gx * gx + gy * gy) * 2.2, 0.0, 1.0)
            self.edge_glow = blur(edge_l, 4.5)

            # Subject energy mask + smooth Euclidean distance field for concentric aura halos!
            self.subj_m, self.has_subj = _subject_mask(c)
            if self.has_subj:
                hard = (self.subj_m > 0.45).astype(np.uint8)
            else:
                # Full-scene photo (e.g. cherry blossom canopy / landscape): center-biased focal aura cloud
                # so concentric energy rings bloom gracefully across the visual heart instead of hugging a corner!
                sat = (img.max(axis=-1) - img.min(axis=-1))
                sal = blur(sat * 0.9 + edge_l * 0.6 + np.abs(L - float(np.median(L))) * 0.5, 26.0)
                c_rad = smoothstep(0.56, 0.14, np.sqrt(((c.xx / CW - 0.50) ** 2 + (c.yy / CH - 0.50) ** 2)))
                energy = (sal * 0.40 + 0.60) * c_rad
                hard = (energy > np.percentile(energy, 74)).astype(np.uint8)
                hard = cv2.morphologyEx(hard, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))

            dist_out = cv2.distanceTransform(1 - hard, cv2.DIST_L2, 5).astype(F32) / float(CW)
            dist_in = cv2.distanceTransform(hard, cv2.DIST_L2, 5).astype(F32) / float(CW)
            self.dist_out = blur(dist_out, 5.0)
            self.dist_in = blur(dist_in, 5.0)
            # Soft ethereal glowing contour rim
            self.rim = clamp01(np.exp(-((self.dist_out + self.dist_in) / 0.026) ** 2).astype(F32) * 0.72 + self.edge_glow * 0.68)

            # Fine tactile frosted glass grain
            rng = np.random.default_rng(c.seed + 203)
            self.frost = (rng.standard_normal((CH, CW)).astype(F32) * 0.024)[..., None]
            self.motes = dict(
                x=rng.uniform(0, CW, 64), y0=rng.uniform(0, CH, 64),
                v=rng.uniform(10, 28, 64), r=rng.uniform(1.2, 3.4, 64), ph=rng.uniform(0, 6.28, 64),
            )

        def _fluid_mesh(self, t: float, k_open: float) -> np.ndarray:
            """4 organically drifting fluid Gaussian gradient blobs."""
            c = self.c
            nx = c.xx / CW
            ny = c.yy / CH
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            blobs = [
                (0.30 + 0.14 * math.sin(t * 0.52), 0.34 + 0.10 * math.cos(t * 0.41), 0.44 * k_open, self.c1, 0.85),
                (0.70 + 0.12 * math.cos(t * 0.46), 0.44 + 0.12 * math.sin(t * 0.55), 0.46 * k_open, self.c2, 0.80),
                (0.46 + 0.15 * math.sin(t * 0.38 + 2.0), 0.68 + 0.10 * math.cos(t * 0.49), 0.48 * k_open, self.c3, 0.76),
                (0.50 + 0.08 * math.cos(t * 0.60), 0.50 + 0.08 * math.sin(t * 0.50), 0.34 * k_open, self.core, 0.46),
            ]
            for bx, by, rad, col, w in blobs:
                if rad <= 0.01:
                    continue
                d2 = ((nx - bx) ** 2 + ((ny - by) * 1.25) ** 2) / (rad * rad + 1e-6)
                g = np.exp(-d2 * 1.40) * w
                if self.dark_bg:
                    rgb = screen(rgb, col[None, None] * g[..., None])
                else:
                    rgb = over(rgb, col[None, None], np.clip(g * 0.72, 0.0, 0.85))
            return rgb

        def base(self, t):
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            return clamp01(rgb + self.frost * 0.7)

        def frame(self, t, p, show):
            c = self.c
            if not show:
                return self.base(t), None

            # Stage 1 (0.00 -> 0.32): Fluid multi-hue diffusion gradient blobs blossom across the canvas
            k1 = ease_out(min(1.0, p / 0.32))
            mesh_rgb = self._fluid_mesh(t, 0.22 + 0.86 * k1)
            rgb = mesh_rgb

            # Stage 2 (0.20 -> 0.64): Full-frame soft-focus diffused photo essence melts smoothly into the gradient field!
            k2 = ease_out(max(0.0, (p - 0.20) / 0.44))
            if k2 > 0.01:
                if self.variant == "mesh":
                    soft_img = self.soft_far * (1.0 - 0.58 * k2) + self.soft_mid * (0.58 * k2)
                    # Harmonize diffused photo with fluid mesh hues
                    harmonized = clamp01(soft_img * 0.66 + mesh_rgb * 0.34)
                    bm = (0.30 + 0.56 * blur(self.subj_m, 26.0)) if self.has_subj else (0.64 + 0.22 * self.subj_m)
                    rgb = over(rgb, harmonized, bm * k2)
                else:
                    soft_img = self.soft_mid * (1.0 - 0.76 * k2) + self.soft_near * (0.76 * k2)
                    # Ethereal dreamy color grading: blend subtle aura tint so photo radiates from within the mist
                    harmonized = clamp01(soft_img * 0.72 + screen(soft_img * 0.45, mesh_rgb * 0.65) * 0.28)
                    bm = (0.34 + 0.58 * blur(self.subj_m, 14.0)) if self.has_subj else (0.58 + 0.32 * self.subj_m)
                    rgb = over(rgb, harmonized, bm * k2)

            # Stage 3 (0.48 -> 0.84): Concentric luminous aura rings radiate outward + glowing ethereal rim!
            k3 = ease_out(max(0.0, (p - 0.48) / 0.36))
            if k3 > 0.01:
                pulse = 0.014 * math.sin(t * 2.1)
                ring1 = np.exp(-((self.dist_out - (0.048 * k3 + pulse)) / 0.024) ** 2) * k3
                ring2 = np.exp(-((self.dist_out - (0.125 * k3 - pulse)) / 0.036) ** 2) * k3 * 0.82
                ring3 = np.exp(-((self.dist_out - (0.215 * k3 + pulse)) / 0.048) ** 2) * k3 * 0.58
                if self.dark_bg:
                    rgb = screen(rgb, self.c1[None, None] * (ring1 * 0.76)[..., None])
                    rgb = screen(rgb, self.c3[None, None] * (ring2 * 0.68)[..., None])
                    rgb = screen(rgb, self.c2[None, None] * (ring3 * 0.56)[..., None])
                    rgb = screen(rgb, self.core[None, None] * (self.rim * k3 * 0.54)[..., None])
                else:
                    rgb = over(rgb, self.c1[None, None], ring1 * 0.42)
                    rgb = over(rgb, self.c2[None, None], ring2 * 0.34)
                    rgb = screen(rgb, self.core[None, None] * (self.rim * k3 * 0.48)[..., None])

            # Stage 4 (0.76 -> 1.00): Luminous mist sparkles drifting gently across the frosted aura
            k4 = ease_out(max(0.0, (p - 0.76) / 0.24))
            if k4 > 0.01:
                mt = self.motes
                pl = np.zeros((CH, CW), F32)
                for i in range(len(mt["x"])):
                    py = (mt["y0"][i] - mt["v"][i] * t) % CH
                    px = mt["x"][i] + 10.0 * math.sin(t * 0.9 + mt["ph"][i])
                    cv2.circle(pl, (int(px), int(py)), int(mt["r"][i]), 0.76 * k4, -1, cv2.LINE_AA)
                rgb = screen(rgb, self.core[None, None] * blur(pl, 1.8)[..., None])

            rgb = _readability_vignette(rgb, dark_bg=self.dark_bg, top=0.38, bot=0.40)
            return clamp01(rgb + self.frost), None

    class Holographic(BaseTreatment):
        """4. 全息美学 (Holographic / Iridescent Foil): True thin-film optical interference
        shader over surface normals & curvature + diagonal laser activation + prismatic caustics."""
        name = "holographic"
        hero_p = 0.88

        def setup(self):
            c = self.c
            self.bg_c = self.col("bg", "#090b14")
            self.dark_bg = float(lum(self.bg_c[None, None])[0, 0]) < 0.45
            self.foil_c = self.col("foil", "#a8c8ff")

            L = lum(c.img)
            # Smooth bas-relief heightfield preserving clean form without noisy speckles
            u8 = np.uint8(np.clip(L * 255, 0, 255))
            sm = cv2.bilateralFilter(u8, 9, 55, 9).astype(F32) / 255.0
            self.height = blur(sm, 1.8)
            gx = cv2.Sobel(self.height, cv2.CV_32F, 1, 0, ksize=5) / 12.0
            gy = cv2.Sobel(self.height, cv2.CV_32F, 0, 1, ksize=5) / 12.0
            norm = np.sqrt(gx * gx + gy * gy + 0.12)
            self.nx = gx / norm
            self.ny = gy / norm
            self.nz = np.sqrt(np.clip(1.0 - self.nx * self.nx - self.ny * self.ny, 0.02, 1.0))
            # Fresnel grazing factor (1 at curving edges, 0 on flat face) -> iconic holographic rim!
            self.fresnel = np.clip((1.0 - self.nz) ** 1.35 * 2.4, 0.0, 1.0)
            self.diag = (c.xx / CW * 0.65 + c.yy / CH * 0.35).astype(F32)
            self.subj_m, self.has_subj = _subject_mask(c)

            # Fine brushed foil diagonal shimmer grain
            self.brushed = (np.sin((c.xx + c.yy * 0.7) * 0.45) * 0.022)[..., None].astype(F32)
            rng = np.random.default_rng(c.seed + 404)
            self.glints = dict(
                x=rng.uniform(CW * 0.1, CW * 0.9, 40), y=rng.uniform(CH * 0.14, CH * 0.86, 40),
                ph=rng.uniform(0, 6.28, 40), r=rng.uniform(6, 18, 40),
            )

        def _spectral(self, phase: np.ndarray) -> np.ndarray:
            """Physical thin-film cosine interference spectrum (pastel-electric iridescent foil)."""
            r = 0.52 + 0.48 * np.cos(phase)
            g = 0.52 + 0.48 * np.cos(phase + 2.094395)
            b = 0.52 + 0.48 * np.cos(phase + 4.188790)
            return np.stack([r, g, b], axis=-1).astype(F32)

        def base(self, t):
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            return clamp01(rgb + self.brushed + self.c.grain)

        def frame(self, t, p, show):
            c = self.c
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            if not show:
                return clamp01(rgb + self.brushed + c.grain), None

            # Virtual incident tilt angle glides continuously -> shimmering rainbow foil response!
            th = t * 0.65
            lx, ly = math.cos(th), math.sin(th)
            ndotl = np.clip(self.nx * lx + self.ny * ly + self.nz * 0.65, 0.0, 1.0)
            spec = np.clip(ndotl ** 5.0 * 1.45, 0.0, 1.0)

            # Stage 1 (0.00 -> 0.30): Diagonal laser beam activates pearlescent silver bas-relief
            k1 = ease_out(min(1.0, p / 0.30))
            beam_d = smoothstep(k1 * 1.15, k1 * 1.15 - 0.16, self.diag)
            beam_line = np.exp(-((self.diag - k1 * 1.08) / 0.025) ** 2) * (1.0 - smoothstep(0.28, 0.36, p))
            silver = (0.14 + 0.72 * self.height + 0.35 * spec)[..., None] * self.foil_c[None, None]
            if not self.dark_bg:
                silver = 0.30 + 0.70 * silver
            rgb = over(rgb, silver, beam_d * (0.35 + 0.65 * self.subj_m))
            rgb = screen(rgb, np.ones(3, F32)[None, None] * (beam_line * 0.90)[..., None])

            # Stage 2 (0.24 -> 0.68): Thin-film rainbow interference floods organically across surface normals!
            k2 = ease_out(max(0.0, (p - 0.24) / 0.44))
            if k2 > 0.01:
                phase = (
                    self.height * 7.2
                    + (self.nx * lx + self.ny * ly) * 4.4
                    + self.diag * 3.8
                    - t * 1.55
                )
                irid = self._spectral(phase)
                # Blend rainbow foil strongly on Fresnel curving planes & highlights while keeping tonal legibility
                foil_w = np.clip(0.38 + 0.62 * self.fresnel + 0.45 * spec, 0.0, 1.0)
                holo = clamp01(silver * (1.0 - foil_w[..., None] * 0.78) + irid * (foil_w * (0.48 + 0.58 * self.height))[..., None] + spec[..., None] * 0.42)
                wave_m = smoothstep(k2 * 1.25, k2 * 1.25 - 0.24, self.diag * 0.55 + (1.0 - self.height) * 0.45)
                rgb = over(rgb, holo, wave_m * (0.32 + 0.68 * self.subj_m))

            # Stage 3 & 4 (0.58 -> 1.00): Prismatic dispersion flares + diamond sparkle caustics!
            k3 = ease_out(max(0.0, (p - 0.58) / 0.34))
            if k3 > 0.01:
                # Sweeping rainbow refraction caustic band
                caustic_pos = -0.2 + ((t * 0.22) % 1.4)
                c_band = np.exp(-((self.diag - caustic_pos) / 0.09) ** 2) * k3
                c_spec = self._spectral(self.diag * 18.0 - t * 3.0)
                rgb = screen(rgb, c_spec * (c_band * (0.18 + 0.45 * self.fresnel))[..., None])
                # Delicate iridescent 4-point diamond glints on bright specular peaks
                gl = self.glints
                slay = np.zeros((CH, CW), F32)
                for i in range(len(gl["x"])):
                    tw = max(0.0, math.sin(t * 2.8 + gl["ph"][i])) ** 3 * k3
                    if tw > 0.12:
                        _draw_starburst(slay, gl["x"][i], gl["y"][i], gl["r"][i] * tw, 1.8, angle_deg=t * 15, points=4, val=tw)
                rgb = screen(rgb, np.ones(3, F32)[None, None] * (blur(slay, 2.0) * 0.75 + slay * 0.90)[..., None])

            rgb = _readability_vignette(rgb, dark_bg=self.dark_bg, top=0.44, bot=0.38)
            return clamp01(rgb + self.brushed * 0.5 + c.grain), None

    class LiquidChrome(BaseTreatment):
        """5. 液态金属 (Liquid Chrome / Molten Mercury): True 2.5D inflated heightfield
        normal-map + high-contrast studio Chrome MatCap environment reflection + fluid ripples."""
        name = "liquid_chrome"
        hero_p = 0.90

        def setup(self):
            c = self.c
            self.bg_c = self.col("bg", "#080a0e")
            self.dark_c = self.col("dark", "#050609")
            self.mid_c = self.col("mid", "#6d788c")
            self.hi_c = self.col("hi", "#ffffff")
            self.tint_c = self.col("tint", "#8ec8ff")

            # Build silky viscous 2.5D molten-mercury heightfield (double bilateral + smooth pillow inflation
            # melts away micro-speckles so reflections glide like heavy C4D liquid chrome instead of crinkled foil!)
            L = lum(c.img)
            u8 = np.uint8(np.clip(L * 255, 0, 255))
            bf = cv2.bilateralFilter(u8, 13, 95, 13)
            bf = cv2.bilateralFilter(bf, 11, 80, 11).astype(F32) / 255.0
            sm1 = blur(bf, 3.8)
            sm2 = blur(bf, 14.0)
            self.subj_m, self.has_subj = _subject_mask(c)
            # Smooth 3D pillow inflation inside subject silhouettes -> lush heavy rounded liquid chrome blobs!
            hard_s = (self.subj_m > 0.45).astype(np.uint8)
            if self.has_subj and hard_s.mean() > 0.04:
                pillow = cv2.distanceTransform(hard_s, cv2.DIST_L2, 5).astype(F32)
                pillow = blur(np.clip(pillow / max(18.0, float(np.percentile(pillow[hard_s > 0], 92))), 0.0, 1.0), 8.0)
            else:
                pillow = blur(self.subj_m, 22.0)
            subj_vol = blur(self.subj_m, 16.0)
            # NEVER hard-clip heightfield peaks (clipping creates flat grey islands in MatCap normal lookup!).
            # Normalize smoothly to [0, 1] so every 3D dome stays a continuous, unbroken liquid mercury curve!
            h_raw = (sm2 * 0.68 + sm1 * 0.32) * (0.38 + 0.62 * subj_vol) + pillow * 0.42
            h_lo, h_hi = float(h_raw.min()), float(h_raw.max())
            self.height = ((h_raw - h_lo) / (h_hi - h_lo + 1e-6)).astype(F32)

            # Extra-smooth analytical ksize=7 gradients -> silky liquid-mirror curvature with zero chatter!
            self.gx0 = cv2.Sobel(self.height, cv2.CV_32F, 1, 0, ksize=7) / 42.0
            self.gy0 = cv2.Sobel(self.height, cv2.CV_32F, 0, 1, ksize=7) / 42.0

            # Synthesize a crisp 256x256 studio Chrome MatCap sphere map!
            my, mx = np.mgrid[-1:1:256j, -1:1:256j].astype(F32)
            # Studio horizon bands: dark obsidian studio floor/ceiling + blazing crisp softbox bands!
            elev = my
            az = mx
            # Classic luxury C4D chrome horizon profile (sharp black-to-white transitions!)
            band1 = np.exp(-((elev + 0.42 + 0.12 * np.sin(az * 3.0)) / 0.14) ** 2) * 1.15
            band2 = np.exp(-((elev - 0.18 + 0.08 * np.cos(az * 2.5)) / 0.07) ** 2) * 0.95
            band3 = np.exp(-((elev - 0.62) / 0.18) ** 2) * 0.55
            dark_cut = np.exp(-((elev + 0.08 + 0.06 * np.sin(az * 2.0)) / 0.11) ** 2)
            rim_g = np.clip(np.sqrt(mx * mx + my * my) ** 2.2, 0.0, 1.0)
            mc = (
                self.dark_c[None, None] * (0.85 + 0.5 * dark_cut[..., None])
                + self.mid_c[None, None] * (0.45 * (1.0 - dark_cut)[..., None])
                + self.hi_c[None, None] * np.clip(band1 + band2, 0.0, 1.35)[..., None]
                + self.tint_c[None, None] * np.clip(band3 + rim_g * 0.48, 0.0, 1.0)[..., None]
            )
            self.matcap = clamp01(mc)

            # Floating background molten mercury droplets
            rng = np.random.default_rng(c.seed + 505)
            self.drops = dict(
                x=rng.uniform(CW * 0.08, CW * 0.92, 18), y0=rng.uniform(CH * 0.10, CH * 0.90, 18),
                r=rng.uniform(6, 22, 18), v=rng.uniform(8, 22, 18), ph=rng.uniform(0, 6.28, 18),
            )

        def _sample_matcap(self, nx: np.ndarray, ny: np.ndarray, rot_deg: float) -> np.ndarray:
            th = math.radians(rot_deg)
            rx = nx * math.cos(th) - ny * math.sin(th)
            ry = nx * math.sin(th) + ny * math.cos(th)
            u = np.clip((rx * 0.5 + 0.5) * 255.0, 0.0, 255.0).astype(F32)
            v = np.clip((ry * 0.5 + 0.5) * 255.0, 0.0, 255.0).astype(F32)
            return cv2.remap(self.matcap, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

        def base(self, t):
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            return clamp01(rgb + self.c.grain)

        def frame(self, t, p, show):
            c = self.c
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            if not show:
                return clamp01(rgb + c.grain), None

            # Stage 1 (0.00 -> 0.28): Molten mercury edge rim glints coalesce
            k1 = ease_out(min(1.0, p / 0.28))
            # Stage 2 (0.18 -> 0.65): 2.5D heightfield physically inflates into heavy sculpted liquid chrome!
            k2 = ease_out(max(0.0, (p - 0.18) / 0.47))
            bump = (0.6 + 5.2 * k2) * float(c.params.get("bump", 1.0))

            # Flowing capillary liquid-mercury wave perturbation
            w_amp = 0.042 * (0.4 + 0.6 * k2)
            wx = w_amp * np.sin(c.yy * 0.022 - t * 2.2 + self.height * 4.5)
            wy = w_amp * np.cos(c.xx * 0.020 + t * 1.8 - self.height * 4.0)
            gx = self.gx0 * bump + wx
            gy = self.gy0 * bump + wy
            inv_n = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
            nx, ny, nz = -gx * inv_n, -gy * inv_n, inv_n

            # Sample live rotating studio chrome reflection MatCap!
            chrome = self._sample_matcap(nx, ny, rot_deg=18.0 * math.sin(t * 0.55))
            # Razor chrome Fresnel rim highlight along sculptural edges
            rim = np.clip((1.0 - nz) ** 1.6 * 2.2, 0.0, 1.0)
            chrome = clamp01(chrome + self.hi_c[None, None] * (rim * 0.32)[..., None])

            # Reveal mask: molten edges appear first (Stage 1), full sculpted chrome body inflates (Stage 2)
            vis = np.clip(rim * k1 * 1.15 + smoothstep(0.05, 0.45, self.height) * k2, 0.0, 1.0)
            vis *= (0.28 + 0.72 * self.subj_m)
            rgb = over(rgb, chrome, vis)

            # Stage 3 & 4 (0.58 -> 1.00): Floating chrome mercury droplets in backdrop + sweeping studio light!
            k3 = ease_out(max(0.0, (p - 0.58) / 0.34))
            if k3 > 0.01:
                dr = self.drops
                for i in range(len(dr["x"])):
                    r = int(round(dr["r"][i] * k3))
                    if r < 3:
                        continue
                    px = int(round(dr["x"][i] + 10.0 * math.sin(t * 0.8 + dr["ph"][i])))
                    py = int(round((dr["y0"][i] - dr["v"][i] * t) % CH))
                    x0, x1 = max(0, px - r), min(CW, px + r + 1)
                    y0, y1 = max(0, py - r), min(CH, py + r + 1)
                    if x1 <= x0 or y1 <= y0:
                        continue
                    yy_d, xx_d = np.mgrid[y0:y1, x0:x1].astype(F32)
                    dx_d = (xx_d - px) / float(r)
                    dy_d = (yy_d - py) / float(r)
                    d2 = dx_d * dx_d + dy_d * dy_d
                    dm = smoothstep(1.0, 0.78, d2)
                    if dm.max() < 0.02:
                        continue
                    # Quick chrome specular sphere shading
                    sp = np.exp(-((dx_d + 0.35) ** 2 + (dy_d + 0.38) ** 2) / 0.14)
                    hor = np.exp(-((dy_d - 0.18) / 0.18) ** 2) * 0.65
                    dc = clamp01(self.dark_c[None, None] + self.tint_c[None, None] * (hor * 0.6)[..., None] + self.hi_c[None, None] * sp[..., None])
                    # Keep droplets delicately in background / margins
                    bg_only = (1.0 - self.subj_m[y0:y1, x0:x1] * 0.85) * dm * 0.88
                    rgb[y0:y1, x0:x1] = over(rgb[y0:y1, x0:x1], dc, bg_only)

            rgb = _readability_vignette(rgb, dark_bg=True, top=0.42, bot=0.38)
            return clamp01(rgb + c.grain), None

    class Parametric(BaseTreatment):
        """6. 参数化设计 (Parametricism / Computational Architecture):
        26-band mathematically crisp iso-elevation topographic ribbons + 3D architectural
        parametric wave louvers + dynamic coordinate grid & curvature nodes."""
        name = "parametric"
        hero_p = 0.90

        def setup(self):
            c = self.c
            self.bg_c = self.col("bg", "#071224")
            self.dark_bg = float(lum(self.bg_c[None, None])[0, 0]) < 0.45
            self.fin_c = self.col("fin", "#0d2244")
            self.line_c = self.col("line", "#58d6ff")
            self.acc_c = self.col("accent", "#ffe14a")
            self.grid_c = self.col("grid", "#183862")

            # Smooth scalar architectural elevation field Z(x, y)
            L = lum(c.img)
            self.subj_m, self.has_subj = _subject_mask(c)
            z_raw = blur(L, 5.5) * 0.78 + blur(self.subj_m, 14.0) * 0.22
            z_min, z_max = float(z_raw.min()), float(z_raw.max())
            self.Z = ((z_raw - z_min) / (z_max - z_min + 1e-6)).astype(F32)

            # Gradient magnitude for analytical constant-pixel-width anti-aliased iso-contours!
            gx = cv2.Sobel(self.Z, cv2.CV_32F, 1, 0, ksize=3) / 4.0
            gy = cv2.Sobel(self.Z, cv2.CV_32F, 0, 1, ksize=3) / 4.0
            self.grad_mag = np.maximum(np.sqrt(gx * gx + gy * gy), 0.0025)
            # Directional shading for 3D sculptural parametric relief
            self.shade = np.clip(0.55 + (gx * 0.65 - gy * 0.75) * 16.0, 0.15, 1.15)

            # Precision CAD drafting grid + ruler border ticks
            grid = np.zeros((CH, CW), F32)
            for gx_i in range(45, CW, 45):
                cv2.line(grid, (gx_i, 0), (gx_i, CH), 0.35 if gx_i % 180 == 0 else 0.14, 1)
            for gy_i in range(45, CH, 45):
                cv2.line(grid, (0, gy_i), (CW, gy_i), 0.35 if gy_i % 180 == 0 else 0.14, 1)
            self.grid = grid

            # Detect local curvature extrema for glowing parametric anchor nodes
            sm_z = blur(self.Z, 10.0)
            dil = cv2.dilate(sm_z, np.ones((65, 65), np.uint8))
            peaks = np.argwhere((sm_z == dil) & (sm_z > 0.55))
            self.nodes = peaks[:14]  # [(y, x), ...]
            self.r_dist = np.sqrt(((c.xx - CW * 0.5) / (CW * 0.58)) ** 2 + ((c.yy - CH * 0.5) / (CH * 0.55)) ** 2)
            self.n_bands = float(c.params.get("bands", 24.0))

        def base(self, t):
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            rgb = over(rgb, self.grid_c[None, None], self.grid * 0.75)
            return clamp01(rgb + self.c.grain)

        def frame(self, t, p, show):
            c = self.c
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            rgb = over(rgb, self.grid_c[None, None], self.grid * 0.80)
            if not show:
                return clamp01(rgb + c.grain), None

            # Continuous parametric phase wave breathing smoothly across the architectural topography!
            wave = 0.032 * math.sin(t * 1.4) + 0.022 * np.sin(c.xx * 0.008 - t * 1.6 + c.yy * 0.004)
            z_live = self.Z + wave * ease_out(max(0.0, (p - 0.35) / 0.5))

            # Stage 1 (0.00 -> 0.32): Primary index topographic contours (every 4th band) plot outward
            k1 = ease_out(min(1.0, p / 0.32))
            w_rad1 = smoothstep(k1 * 1.25, k1 * 1.25 - 0.16, self.r_dist)
            n_maj = self.n_bands / 4.0
            d_maj = np.abs(np.sin(z_live * n_maj * math.pi)) / (self.grad_mag * n_maj * math.pi + 1e-5)
            maj_lines = smoothstep(1.48, 0.32, d_maj) * w_rad1

            # Stage 2 (0.24 -> 0.68): Sculptural shaded louver fins + all 24 dense parametric iso-contours!
            k2 = ease_out(max(0.0, (p - 0.24) / 0.44))
            if k2 > 0.01:
                w_rad2 = smoothstep(k2 * 1.28, k2 * 1.28 - 0.20, self.r_dist)
                # Terraced elevation relief shading
                step_z = np.floor(z_live * self.n_bands) / self.n_bands
                fin_rgb = clamp01(self.bg_c[None, None] * (1.0 - step_z[..., None] * 0.65) + self.fin_c[None, None] * (step_z * 1.35 * self.shade)[..., None])
                rgb = over(rgb, fin_rgb, w_rad2 * 0.88)

                # Analytical anti-aliased dense 24-band iso-contours (crisp CAD line weight!)
                d_all = np.abs(np.sin(z_live * self.n_bands * math.pi)) / (self.grad_mag * self.n_bands * math.pi + 1e-5)
                all_lines = smoothstep(1.02, 0.20, d_all) * w_rad2
                # Parallel architectural parametric louver ribs deflected by Z elevation!
                louver_y = (c.yy - z_live * 48.0) / 14.0
                louver = smoothstep(0.22, 0.05, np.abs(louver_y - np.round(louver_y))) * w_rad2 * 0.24 * self.subj_m

                if self.dark_bg:
                    rgb = screen(rgb, self.line_c[None, None] * np.clip(all_lines * 0.64 + louver, 0.0, 1.0)[..., None])
                else:
                    rgb = over(rgb, self.line_c[None, None], np.clip(all_lines * 0.72 + louver * 0.65, 0.0, 1.0))

            # Render primary major contours crisp & bold on top
            if self.dark_bg:
                rgb = screen(rgb, self.line_c[None, None] * (maj_lines * 0.90)[..., None])
            else:
                rgb = over(rgb, self.line_c[None, None], maj_lines * 0.92)

            # Stage 3 & 4 (0.58 -> 1.00): Glowing accent peak nodes + architectural elevation crosshairs!
            k3 = ease_out(max(0.0, (p - 0.58) / 0.34))
            if k3 > 0.01 and len(self.nodes) > 0:
                nlay = np.zeros((CH, CW), F32)
                for i, (ny_i, nx_i) in enumerate(self.nodes):
                    kn = ease_out(max(0.0, k3 * 1.4 - i * 0.04))
                    if kn <= 0.05:
                        continue
                    r_n = int(round(12 * kn))
                    cv2.circle(nlay, (int(nx_i), int(ny_i)), r_n, 0.75 * kn, 1, cv2.LINE_AA)
                    cv2.circle(nlay, (int(nx_i), int(ny_i)), 3, 1.0 * kn, -1, cv2.LINE_AA)
                    cv2.line(nlay, (int(nx_i) - r_n - 6, int(ny_i)), (int(nx_i) + r_n + 6, int(ny_i)), 0.55 * kn, 1)
                if self.dark_bg:
                    rgb = screen(rgb, self.acc_c[None, None] * (blur(nlay, 4.0) * 0.65 + nlay)[..., None])
                else:
                    rgb = over(rgb, self.acc_c[None, None], nlay * 0.92)

            rgb = _readability_vignette(rgb, dark_bg=self.dark_bg, top=0.45, bot=0.38)
            return clamp01(rgb + c.grain), None

    class ThermalScan(BaseTreatment):
        """7. 热成像美学 (FLIR Infrared Thermography): Authentic multi-scale heat diffusion
        mapped through Ironbow / Plasma LUT + glowing isotherms + calibrated side thermal bar + peak HUD."""
        name = "thermal_scan"
        hero_p = 0.90

        def setup(self):
            c = self.c
            self.bg_c = self.col("bg", "#04020f")
            self.acc_c = self.col("accent", "#ff6b2b")
            self.lut_mode = str(self.P.get("mode", "iron"))

            # Build physically believable thermal signature: luminance + warm-color energy + subject body-heat halo!
            img = c.img
            L = lum(img)
            warm = np.clip(img[..., 0] - img[..., 2] * 0.55, 0.0, 1.0)
            self.subj_m, self.has_subj = _subject_mask(c)
            core_heat = L * 0.62 + warm * 0.24 + blur(self.subj_m, 14.0) * (0.34 if self.has_subj else 0.14)
            # Blend sharp silhouette heat with soft radiant heat conduction halo
            heat = blur(core_heat, 2.2) * 0.72 + blur(core_heat, 16.0) * 0.28
            h_lo, h_hi = float(np.percentile(heat, 3)), float(np.percentile(heat, 99.2))
            self.heat = np.clip((heat - h_lo) / (h_hi - h_lo + 1e-6), 0.0, 1.0).astype(F32)

            if self.lut_mode == "plasma":
                self.stops = [
                    (0.00, "#030716"), (0.18, "#0b2468"), (0.36, "#1678c4"),
                    (0.54, "#8a22b8"), (0.72, "#f02c6c"), (0.88, "#ffb824"), (1.00, "#ffffff"),
                ]
            else:
                # Authentic FLIR Ironbow thermography palette
                self.stops = [
                    (0.00, "#04020f"), (0.16, "#19094a"), (0.34, "#5a0d82"),
                    (0.52, "#a81866"), (0.68, "#e33d38"), (0.82, "#fa8a1c"),
                    (0.93, "#ffdf48"), (1.00, "#ffffff"),
                ]

            # Find hottest peak coordinate for live telemetry tracking reticle!
            sm_h = blur(self.heat, 12.0)
            # Restrict peak away from extreme top/bottom typography margins
            sm_h[:int(CH * 0.16), :] = 0.0
            sm_h[int(CH * 0.84):, :] = 0.0
            py, px = np.unravel_index(int(np.argmax(sm_h)), sm_h.shape)
            self.peak_x, self.peak_y = int(px), int(py)

            # Gradient for clean glowing isotherm contour lines
            gx = cv2.Sobel(self.heat, cv2.CV_32F, 1, 0, ksize=3) / 4.0
            gy = cv2.Sobel(self.heat, cv2.CV_32F, 0, 1, ksize=3) / 4.0
            self.h_grad = np.maximum(np.sqrt(gx * gx + gy * gy), 0.003)

            # Pre-render crisp vertical FLIR thermal legend scale bar (right margin)
            bar_h, bar_w = 340, 14
            by = np.linspace(1.0, 0.0, bar_h, dtype=F32)[:, None].repeat(bar_w, axis=1)
            self.bar_rgb = gradient_ramp(by, self.stops)

        def base(self, t):
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            return clamp01(rgb + self.c.grain)

        def frame(self, t, p, show):
            c = self.c
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            if not show:
                return clamp01(rgb + c.grain), None

            # Stage 1 (0.00 -> 0.30): Infrared sensor laser beam scans top -> bottom exposing raw thermal base!
            k1 = ease_out(min(1.0, p / 0.30))
            scan_y = k1 * CH * 1.06
            exposed = smoothstep(scan_y + 18.0, scan_y - 26.0, c.yy)
            scan_bar = np.exp(-((c.yy - scan_y) / 10.0) ** 2) * (1.0 - smoothstep(0.28, 0.36, p))

            # Stage 2 (0.20 -> 0.66): Heat conducts & ramps from cold indigo -> crimson -> orange -> white-hot!
            k2 = ease_out(max(0.0, (p - 0.20) / 0.46))
            pulse = 0.032 * math.sin(t * 2.4) * ease_out(max(0.0, (p - 0.60) / 0.30))
            h_live = np.clip(self.heat * (0.36 + 0.64 * k2) + pulse * self.subj_m, 0.0, 1.0)
            therm = gradient_ramp(h_live, self.stops)
            rgb = over(rgb, therm, exposed)
            rgb = screen(rgb, np.array([1.0, 0.85, 0.55], F32)[None, None] * (scan_bar * 0.92)[..., None])

            # Stage 3 & 4 (0.54 -> 1.00): Glowing isotherm contours + calibrated scale bar + peak hotspot crosshair!
            k3 = ease_out(max(0.0, (p - 0.54) / 0.32))
            if k3 > 0.01:
                # 7 precision isotherm contour rings
                n_iso = 7.0
                d_iso = np.abs(np.sin(h_live * n_iso * math.pi)) / (self.h_grad * n_iso * math.pi + 1e-5)
                iso = smoothstep(1.5, 0.35, d_iso) * smoothstep(0.25, 0.45, h_live) * k3
                rgb = screen(rgb, np.array([1.0, 0.95, 0.80], F32)[None, None] * (iso * 0.42)[..., None])

                # Right-edge calibrated FLIR thermal color scale bar
                bx0, by0 = CW - 44, int(CH * 0.34)
                bh, bw = self.bar_rgb.shape[:2]
                vis_h = max(2, int(round(bh * k3)))
                rgb[by0:by0 + vis_h, bx0:bx0 + bw] = (
                    rgb[by0:by0 + vis_h, bx0:bx0 + bw] * (1.0 - 0.92 * k3)
                    + self.bar_rgb[:vis_h] * (0.92 * k3)
                )
                hud = np.zeros((CH, CW), F32)
                cv2.rectangle(hud, (bx0 - 2, by0 - 2), (bx0 + bw + 2, by0 + vis_h + 2), 0.78 * k3, 1)
                # Peak hotspot crosshair reticle
                r_c = int(round(22 + 4 * math.sin(t * 3.0)))
                px, py = self.peak_x, self.peak_y
                cv2.circle(hud, (px, py), r_c, 0.88 * k3, 1, cv2.LINE_AA)
                cv2.line(hud, (px - r_c - 10, py), (px - 6, py), 0.92 * k3, 1, cv2.LINE_AA)
                cv2.line(hud, (px + 6, py), (px + r_c + 10, py), 0.92 * k3, 1, cv2.LINE_AA)
                cv2.line(hud, (px, py - r_c - 10), (px, py - 6), 0.92 * k3, 1, cv2.LINE_AA)
                cv2.line(hud, (px, py + 6), (px, py + r_c + 10), 0.92 * k3, 1, cv2.LINE_AA)
                # Subtle continuous telemetry sweep line
                sw_y = int(((t * 110.0) % CH))
                cv2.line(hud, (0, sw_y), (CW, sw_y), 0.14 * k3, 1)
                rgb = screen(rgb, np.ones(3, F32)[None, None] * hud[..., None])

            rgb = _readability_vignette(rgb, dark_bg=True, top=0.30, bot=0.38)
            return clamp01(rgb + c.grain), None

    class XrayScan(BaseTreatment):
        """8. X光艺术 (X-Ray Radiography): Logarithmic radiographic attenuation + multi-scale
        internal bone/vein/rib white luminescence + translucent cobalt-cyan film + lightbox ticks."""
        name = "xray_scan"
        hero_p = 0.90

        def setup(self):
            c = self.c
            self.bg_c = self.col("bg", "#02060c")
            self.bone_c = self.col("bone", "#ebfcff")
            self.acc_c = self.col("accent", "#48dcff")

            L = lum(c.img)
            # X-ray attenuation physics: invert dense darks & boost internal multi-scale structure!
            # Measure local contrast + Sobel structural ribs so veins/petals/bones glow piercingly white
            u8 = np.uint8(np.clip(L * 255, 0, 255))
            clahe = cv2.createCLAHE(clipLimit=2.6, tileGridSize=(8, 8))
            Le = clahe.apply(u8).astype(F32) / 255.0

            # Translucent "soft tissue" negative density (air/sky stays pitch-black; solid objects glow translucent cyan-white!)
            self.subj_m, self.has_subj = _subject_mask(c)
            if self.has_subj:
                subj_l = float(Le[self.subj_m > 0.5].mean())
                bg_l = float(Le[self.subj_m < 0.25].mean()) if (self.subj_m < 0.25).any() else 0.5
                invert_xray = (bg_l > subj_l + 0.04)
            else:
                # Full-scene architectural/botanical radiograph: bright sky/air (>0.45 top mean) -> classic inverted X-ray!
                top_l = float(Le[:int(CH * 0.30), :].mean())
                invert_xray = (top_l > 0.44)

            if invert_xray:
                # Bright air/sky turns pitch-black X-ray negative; solid stone/steel/petals stay translucent cobalt!
                tissue = np.clip((1.0 - Le) * 1.05, 0.0, 1.0) ** 1.25
            else:
                tissue = np.clip(Le, 0.0, 1.0) ** 1.15

            # Multi-scale Difference-of-Gaussians + Sobel internal "skeletal/truss/vein" bone-white illumination!
            # Keep crisp local ribs razor-sharp so buildings/trusses never blow out into a flat white block!
            dog1 = np.abs(blur(Le, 0.9) - blur(Le, 3.8)) * 3.8
            dog2 = np.abs(blur(Le, 2.2) - blur(Le, 9.5)) * 2.1
            gx = cv2.Sobel(Le, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(Le, cv2.CV_32F, 0, 1, ksize=3)
            rib_edge = np.clip(np.sqrt(gx * gx + gy * gy) * 1.45, 0.0, 1.0)

            mask_w = (0.28 + 0.72 * blur(self.subj_m, 6.0)) if self.has_subj else 1.0
            self.soft_tissue = clamp01(tissue * mask_w)
            self.skeleton = clamp01((dog1 * 0.52 + dog2 * 0.28 + rib_edge * 0.68) * mask_w)

            self.stops = [
                (0.00, self.P.get("bg", "#02060c")),
                (0.28, "#072038"),
                (0.55, self.P.get("tint", "#1878b5")),
                (0.80, self.P.get("mid", "#52c8ee")),
                (1.00, self.P.get("bone", "#ebfcff")),
            ]

            # Radiographic millimeter ruler ticks along left/right edges
            ticks = np.zeros((CH, CW), F32)
            for y_t in range(180, CH - 180, 14):
                tl = 16 if (y_t - 180) % 70 == 0 else 7
                cv2.line(ticks, (22, y_t), (22 + tl, y_t), 0.62, 1)
                cv2.line(ticks, (CW - 22 - tl, y_t), (CW - 22, y_t), 0.62, 1)
            # Subtle film frame notches
            cv2.rectangle(ticks, (14, 14), (CW - 14, CH - 14), 0.25, 1)
            self.ticks = ticks

        def base(self, t):
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            rgb = screen(rgb, self.acc_c[None, None] * (self.ticks * 0.35)[..., None])
            return clamp01(rgb + self.c.grain)

        def frame(self, t, p, show):
            c = self.c
            rgb = np.zeros((CH, CW, 3), F32) + self.bg_c[None, None]
            rgb = screen(rgb, self.acc_c[None, None] * (self.ticks * 0.45)[..., None])
            if not show:
                return clamp01(rgb + c.grain), None

            # Stage 1 (0.00 -> 0.30): X-ray horizontal exposure slit sweeps smoothly down the dark film plate
            k1 = ease_out(min(1.0, p / 0.30))
            beam_y = k1 * CH * 1.06
            exposed = smoothstep(beam_y + 20.0, beam_y - 24.0, c.yy)
            slit = np.exp(-((c.yy - beam_y) / 9.0) ** 2) * (1.0 - smoothstep(0.28, 0.36, p))

            # Stage 2 (0.22 -> 0.68): kVp penetration ramps -> translucent cyan outer body + luminous white internal ribs!
            k2 = ease_out(max(0.0, (p - 0.22) / 0.46))
            # Stage 4 (0.72 -> 1.00): Subtle diagnostic depth-focus oscillation between soft-tissue and bone contrast!
            k4 = ease_out(max(0.0, (p - 0.72) / 0.28))
            depth_osc = 0.10 * math.sin(t * 1.7) * k4
            # Keep soft tissue translucent cobalt-cyan (0..0.52) so ONLY crisp internal structural ribs hit surgical white!
            density = clamp01(self.soft_tissue * (0.36 + 0.16 * k2 - depth_osc) + self.skeleton * (0.20 + 0.78 * k2 + depth_osc))
            xray_rgb = gradient_ramp(density, self.stops)
            # Subtle surgical white bloom strictly on sharpest bone/truss highlights (zero white-out blobbing!)
            rib_glow = blur(np.clip(self.skeleton - 0.52, 0.0, 1.0), 4.5) * k2 * 0.36
            xray_rgb = screen(xray_rgb, self.bone_c[None, None] * rib_glow[..., None])

            rgb = over(rgb, xray_rgb, exposed)
            rgb = screen(rgb, self.bone_c[None, None] * (slit * 0.95)[..., None])

            # Stage 3 (0.58 -> 1.00): Diagnostic focal crosshairs + crisp film ticks illuminate
            k3 = ease_out(max(0.0, (p - 0.58) / 0.32))
            if k3 > 0.01:
                rgb = screen(rgb, self.acc_c[None, None] * (self.ticks * 0.55 * k3)[..., None])
                # Delicate traveling X-ray inspection shimmer band
                sw_y = (t * 95.0) % CH
                sw_b = np.exp(-((c.yy - sw_y) / 22.0) ** 2) * 0.14 * k3 * self.soft_tissue
                rgb = screen(rgb, self.bone_c[None, None] * sw_b[..., None])

            rgb = _readability_vignette(rgb, dark_bg=True, top=0.34, bot=0.44)
            return clamp01(rgb + c.grain), None

    return dict(
        acid_chrome=AcidChrome,
        aura_diffusion=AuraDiffusion,
        holographic=Holographic,
        liquid_chrome=LiquidChrome,
        parametric=Parametric,
        thermal_scan=ThermalScan,
        xray_scan=XrayScan,
    )
