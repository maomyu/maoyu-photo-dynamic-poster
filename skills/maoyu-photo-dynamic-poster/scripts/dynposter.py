#!/usr/bin/env python3
"""随手拍动态海报 (photo -> dynamic poster video) engine.

Subcommands
  analyze PHOTO [--work DIR]          masks, palette, treatment previews, recommendation
  render  SPEC.json [--out OUT.mp4]   full video + still + card png + frame sheet
  concat  A.mp4 B.mp4 ... --out X.mp4 collection video (合集)

Canvas & timeline geometry:
1080x1440 canvas, the poster card is a 900x1200 (3:4) rectangle centred at (90,120) over the
original snapshot; typography enters in clear tiers while artwork grows continuously from 0% to 100%.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import typeset  # noqa: E402
import mask_cinema  # noqa: E402
import avant_treatments  # noqa: E402

W, H = 1080, 1440
CX, CY, CW, CH = 90, 120, 900, 1200
CACHE = Path.home() / ".cache" / "photo-dynamic-poster"
ENGINE_VERSION = "v4_"
F32 = np.float32

# ------------------------------------------------------------------ palettes
PRESETS = {
    # silhouette: blue-hour sky (bridge poster) -> warm sunrise
    "klein": dict(top="#0612c4", mid="#2457f0", bottom="#dcefff", shadow="#02040b",
                  dawn_top="#0b1a7a", dawn_mid="#6f8fe0", dawn_bottom="#ffd08a", sun="#fff3cf", ink="#ffffff"),
    "dusk": dict(top="#0a1550", mid="#3f4f9e", bottom="#f3a86c", shadow="#05060d",
                 dawn_top="#120f3a", dawn_mid="#a8608a", dawn_bottom="#ffcf7a", sun="#fff1c4", ink="#ffffff"),
    # glow: deep ocean blue with light beam (falling poster)
    "abyss": dict(top="#020a52", mid="#0a2a9a", bottom="#020c40", glow="#9fd6ff", border="#3aa8ff", ink="#ffffff"),
    "violet": dict(top="#14063f", mid="#3b1a9a", bottom="#0b0430", glow="#d6b8ff", border="#9b6bff", ink="#ffffff"),
    # burn: charcoal paper + fire (scorching poster)
    "ember": dict(paper="#1c1915", fire="#ff6a12", hot="#fff7e2", hot2="#ffc65a", ink="#f4efe7"),
    # lineart: misty pale blue with blue glowing lines (wiper poster)
    "mist": dict(top="#f6fbff", bottom="#bfe6ff", line="#1f93f0", glow="#8fd8ff", blade="#0e0e10", ink="#1b5fae"),
    # cutout flats (plum blossom blue / bread / lantern / drink)
    "sky": dict(base="#2c84ee", ink="#ffffff", accent="#0a1cf0"),
    "klein_flat": dict(base="#1238d8", ink="#ffffff", accent="#ffd400"),
    "cream": dict(base="#f7f1de", ink="#5a3d12", accent="#c8902a"),
    "lime": dict(base="#e8f1b4", ink="#141414", accent="#7b5cff"),
    "lilac": dict(base="#f2efff", ink="#6b4fd8", accent="#ffd84a"),
    "noir": dict(base="#121212", ink="#f2f2f2", accent="#ff4a1a"),
    # photo-preserving & inner-glow presets (v2.0 — from full 38-video audit)
    "crimson_film": dict(tint="#141923", shadow="#0b0d12", accent="#c4302b", glow="#ff8b6b", ink="#f5f1e8"),
    "teal_cinema": dict(tint="#0e222c", shadow="#081319", accent="#5ce1e6", glow="#8ef0ff", ink="#f2f7f8"),
    "slate_hud": dict(tint="#162132", shadow="#0b111c", accent="#4ec5ff", glow="#9adfff", ink="#f4f7fb"),
    "sepia_film": dict(tint="#2e241b", shadow="#16110d", accent="#e6b673", glow="#ffdca8", ink="#f7f1e5"),
    "gallery_white": dict(paper="#f3f1eb", ink="#181818", accent="#a82424", tint="#1c2228"),
    "gallery_dark": dict(paper="#121316", ink="#f1efe9", accent="#d8a24a", tint="#10151c"),
    "ice_glow": dict(top="#f7fcff", bottom="#d4f4ff", glow="#39d5f4", rim="#0ea5d9", ink="#125587", accent="#0ea5d9"),
    "warm_glow": dict(top="#fdfaf2", bottom="#f5ead2", glow="#f3b659", rim="#c97b1e", ink="#543814", accent="#c97b1e"),
    "crimson_glow": dict(top="#fbf6f5", bottom="#f3dedc", glow="#e85852", rim="#a81f24", ink="#5c1619", accent="#a81f24"),
    # pure artistic print / illustration presets (v2.5)
    "flat_crimson": dict(paper="#f3ebd8", shadow="#1d2534", mid="#6d7c91", light="#efe7d4",
                         warm="#c7352d", gold="#e2a63b", outline="#141820", accent="#c7352d", ink="#f7f2e4"),
    "flat_matcha": dict(paper="#eef2c8", shadow="#1b2620", mid="#8aa37c", light="#f5f5dc",
                        warm="#d96b38", gold="#ebc649", outline="#161816", accent="#6b52d9", ink="#161816"),
    "riso_klein": dict(paper="#f4efe2", ink1="#1836b2", ink2="#ef4b3c", ink3="#f2bd32",
                       ink="#162d96", accent="#ef4b3c"),
    "riso_forest": dict(paper="#f3efe1", ink1="#154c3b", ink2="#e45735", ink3="#2f7ed8",
                        ink="#133d30", accent="#e45735"),
    "crayon_warm": dict(paper="#faf5e8", outline="#1d2228", accent="#c82d2d", ink="#1d3528"),
    "stipple_blue": dict(bg="#06122b", glow="#4ec5ff", core="#e8f9ff", accent="#5ce1e6", ink="#ebf7ff"),
}

TREATMENT_DEFAULTS = {
    "flat_graphic": dict(layout="stepped", palette="flat_crimson"),
    "risograph": dict(layout="transit", palette="riso_klein"),
    "crayon_pastel": dict(layout="swatch", palette="crayon_warm"),
    "stipple_glow": dict(layout="corners", palette="stipple_blue"),
    "inner_glow": dict(layout="split", palette="ice_glow"),
    "lineart": dict(layout="split", palette="mist"),
    "cutout": dict(layout="swatch", palette="auto"),
    "silhouette": dict(layout="split", palette="klein"),
    "glow": dict(layout="corners", palette="abyss"),
    "burn": dict(layout="bigtype", palette="ember"),
    "selective_depth": dict(layout="masthead", palette="crimson_film"),
    "editorial_loupe": dict(layout="transit", palette="teal_cinema"),
    "masthead_film": dict(layout="masthead", palette="gallery_white"),
    "sticker_cinema": dict(layout="stepped", palette="slate_hud"),
}
PRESETS.update(avant_treatments.AVANT_PRESETS)
TREATMENT_DEFAULTS.update(avant_treatments.AVANT_DEFAULTS)


# ------------------------------------------------------------------ helpers
def hex2rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], F32) / 255.0


def rgb2hex(c) -> str:
    return "#%02x%02x%02x" % tuple(int(round(min(1, max(0, float(v))) * 255)) for v in c)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def ease(x):
    x = min(1.0, max(0.0, float(x)))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1.0, max(0.0, float(x)))
    return 1 - (1 - x) ** 3


def blur(a, s):
    if s <= 0:
        return a
    if s > 8:  # fast large blur: downsample, blur, upsample
        k = 4
        h, w = a.shape[:2]
        small = cv2.resize(a, (max(1, w // k), max(1, h // k)), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), s / k)
        return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(a, (0, 0), s)


def vgrad(h, w, stops):
    ys = np.linspace(0, 1, h, dtype=F32)
    pos = [p for p, _ in stops]
    cols = np.stack([hex2rgb(c) if isinstance(c, str) else np.asarray(c, F32) for _, c in stops])
    g = np.stack([np.interp(ys, pos, cols[:, i]) for i in range(3)], 1).astype(F32)
    return np.repeat(g[:, None, :], w, 1)


def fbm(h, w, seed, cell=120, octaves=4):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), F32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gh = max(2, int(h / cell * 2 ** o) + 2)
        gw = max(2, int(w / cell * 2 ** o) + 2)
        out += amp * cv2.resize(rng.random((gh, gw)).astype(F32), (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp
        amp *= 0.5
    out /= tot
    return (out - out.min()) / (out.max() - out.min() + 1e-9)


def over(dst, rgb, a):
    a = a[..., None] if a.ndim == 2 else a
    return dst * (1 - a) + rgb * a


def over_prem(dst, prem, opacity=1.0):
    if prem is None:
        return dst
    a = prem[..., 3:4] * opacity
    return dst * (1 - a) + prem[..., :3] * opacity


def screen(dst, add):
    return 1 - (1 - dst) * (1 - np.clip(add, 0, 1))


def lum(img):
    return (img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114).astype(F32)


def load_rgb(path) -> np.ndarray:
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    return np.asarray(im).astype(F32) / 255.0


def cover(img, tw, th, fx=0.5, fy=0.5):
    sh, sw = img.shape[:2]
    s = max(tw / sw, th / sh)
    nw, nh = max(tw, int(math.ceil(sw * s))), max(th, int(math.ceil(sh * s)))
    interp = cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC
    r = cv2.resize(img, (nw, nh), interpolation=interp)
    ox, oy = int(round((nw - tw) * fx)), int(round((nh - th) * fy))
    return np.ascontiguousarray(r[oy:oy + th, ox:ox + tw])


def bbox(mask, thr=0.5):
    ys, xs = np.where(mask > thr)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def draw_dots(layer, pts, radii, vals):
    for (x, y), r, v in zip(pts, radii, vals):
        if v <= 0.003 or not (-20 < x < layer.shape[1] + 20 and -20 < y < layer.shape[0] + 20):
            continue
        cv2.circle(layer, (int(x * 4), int(y * 4)), max(1, int(r * 4)), float(v), -1, cv2.LINE_AA, 2)
    return layer


# ------------------------------------------------------------------ masks
def segmenter() -> Path | None:
    src = HERE / "segment.swift"
    binp = CACHE / "segment"
    if binp.exists() and binp.stat().st_mtime >= src.stat().st_mtime:
        return binp
    if not shutil.which("swiftc"):
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["swiftc", "-O", str(src), "-o", str(binp)], capture_output=True, text=True)
    return binp if r.returncode == 0 else None


def vision_mask(photo: Path, mode: str, out_png: Path, shape) -> np.ndarray | None:
    exe = segmenter()
    if exe is None:
        return None
    try:
        r = subprocess.run([str(exe), str(photo), str(out_png), mode], capture_output=True, text=True, timeout=180)
    except Exception:
        return None
    if r.returncode != 0 or not out_png.exists():
        return None
    m = np.asarray(Image.open(out_png).convert("L")).astype(F32) / 255.0
    if m.shape[:2] != shape[:2]:
        m = cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR)
    return m


def contrast_mask(img, polarity=None, box=None) -> np.ndarray | None:
    """Fallback salient-blob mask: colour distance from the border colour, Otsu, best blob.
    polarity: 'dark' | 'bright' restricts candidates; box: [x0,y0,x1,y1] (0-1) prefers blobs inside."""
    small = cv2.resize(img, (225, 300), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2LAB)
    b = 10
    border = np.concatenate([lab[:b].reshape(-1, 3), lab[-b:].reshape(-1, 3),
                             lab[:, :b].reshape(-1, 3), lab[:, -b:].reshape(-1, 3)])
    ref = np.median(border, 0)
    d = cv2.GaussianBlur(np.linalg.norm(lab - ref, axis=2), (0, 0), 2)
    dl = cv2.GaussianBlur(lab[..., 0] - ref[0], (0, 0), 2)
    d8 = np.uint8(np.clip(d / (d.max() + 1e-6) * 255, 0, 255))
    _, th = cv2.threshold(d8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    best_mask, score = None, 0.0
    pols = {"dark": [dl < 0], "bright": [dl >= 0]}.get(polarity, [dl < 0, dl >= 0])
    # dark-side and bright-side candidates are scored separately: a solid, central blob wins
    # over scattered texture (foam, leaves, reflections)
    for pol in pols:
        cand = ((th > 0) & pol).astype(np.uint8)
        # polarity-specific Otsu so a dark figure is not drowned by bright foam/glare
        v = np.where(pol, np.maximum(d, np.abs(dl)), 0)
        if pol.any() and v.max() > 1e-3:
            v8 = np.uint8(np.clip(v / v.max() * 255, 0, 255))
            t2, _ = cv2.threshold(v8[pol], 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            cand = (cand | ((v8 > t2) & pol)).astype(np.uint8)
        cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        cand = cv2.morphologyEx(cand, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n, lab_, stats, cent = cv2.connectedComponentsWithStats(cand)
        for i in range(1, n):
            area = stats[i, cv2.CC_STAT_AREA] / cand.size
            if area < 0.003 or area > 0.6:
                continue
            comp = (lab_ == i).astype(np.uint8)
            cnts, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            hull = cv2.contourArea(cv2.convexHull(np.concatenate(cnts))) + 1e-6
            solidity = min(1.0, stats[i, cv2.CC_STAT_AREA] / hull)
            cx, cy = cent[i] / [225, 300]
            contrast = float(np.abs(dl[comp > 0]).mean()) / 30.0
            s = math.sqrt(area) * solidity ** 2 * (1.25 - math.hypot(cx - 0.5, cy - 0.5)) * (0.5 + contrast)
            if box is not None:
                inside = box[0] <= cx <= box[2] and box[1] <= cy <= box[3]
                s *= 4.0 if inside else 0.1
            if s > score:
                best_mask, score = comp, s
    if best_mask is None:
        return None
    m = best_mask.astype(F32)
    m = cv2.resize(m, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    return blur(m, 1.5)


def grabcut_mask(img, box) -> np.ndarray | None:
    """Subject inside a normalised box [x0,y0,x1,y1] via GrabCut (used when the agent gives a box)."""
    sw, sh = 450, 600
    small = np.uint8(cv2.resize(img, (sw, sh), interpolation=cv2.INTER_AREA) * 255)
    x0, y0, x1, y1 = [float(v) for v in box]
    rect = (int(x0 * sw), int(y0 * sh), max(2, int((x1 - x0) * sw)), max(2, int((y1 - y0) * sh)))
    mask = np.zeros((sh, sw), np.uint8)
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    try:
        cv2.grabCut(cv2.cvtColor(small, cv2.COLOR_RGB2BGR), mask, rect, bgd, fgd, 6, cv2.GC_INIT_WITH_RECT)
    except cv2.error:
        return None
    m = ((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)).astype(F32)
    if m.mean() < 0.001:
        return None
    m = cv2.resize(m, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    return blur(m, 1.2)


def sky_mask(img, subj) -> np.ndarray:
    """Bright side of a global Otsu split = 'sky'. Big bright pieces are kept even when wires,
    bridges or branches cut the sky apart; small bright specks (windows, glare) go to shadow."""
    L = blur(lum(img), 1.0)
    L8 = np.uint8(np.clip(L * 255, 0, 255))
    t, _ = cv2.threshold(L8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    t /= 255.0
    hard = (L > t).astype(np.uint8)
    n, lab_, stats, _ = cv2.connectedComponentsWithStats(hard, connectivity=4)
    keep = np.zeros_like(hard)
    lower = np.zeros_like(hard)
    for i in range(1, n):
        x, y, w, h, a = stats[i]
        if y <= 2 and a > 0.004 * hard.size:
            keep[lab_ == i] = 1
        elif a > 0.015 * hard.size:
            lower[lab_ == i] = 1
    if keep.any() and lower.any():
        # pieces cut off from the top sky (between wires, under bridges): keep only those matching
        # the top sky colour and simplify into clean graphic shapes
        lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
        ref = lab[keep > 0].mean(0)
        k1 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
        k2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))
        lower = cv2.morphologyEx(cv2.morphologyEx(lower, cv2.MORPH_OPEN, k1), cv2.MORPH_CLOSE, k2)
        n2, lab2, st2, _ = cv2.connectedComponentsWithStats(lower, connectivity=4)
        for i in range(1, n2):
            if st2[i, cv2.CC_STAT_AREA] > 0.015 * hard.size:
                comp = lab2 == i
                if np.linalg.norm(lab[comp].mean(0) - ref) < 16:
                    keep[comp] = 1
    soft = smoothstep(t - 0.035, t + 0.035, L) * blur(cv2.dilate(keep, np.ones((5, 5), np.uint8)).astype(F32), 1.5)
    if subj is not None:
        soft *= 1 - smoothstep(0.3, 0.7, blur(subj, 1.0))
    return soft.astype(F32)


def palette_of(img, k=6):
    small = cv2.resize(img, (120, 160), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(F32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-3)
    _, labels, centers = cv2.kmeans(small, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.ravel(), minlength=k)
    order = np.argsort(-counts)
    return [dict(hex=rgb2hex(centers[i]), weight=round(float(counts[i] / counts.sum()), 3)) for i in order]


def distinct_swatches(pal, n=3):
    cols = [hex2rgb(p["hex"]) for p in pal]
    out = []
    for c in sorted(cols, key=lambda c: -lum(c[None, None])[0, 0]):
        if all(np.linalg.norm(c - o) > 0.25 for o in out):
            out.append(c)
        if len(out) == n:
            break
    while len(out) < n:
        out.append(cols[len(out) % len(cols)])
    return [rgb2hex(c) for c in out]


# ------------------------------------------------------------------ analysis
def analyze(photo: Path, work: Path, focus=(0.5, 0.5), hint: dict | None = None) -> dict:
    """hint (spec["subject"]): {"source": auto|foreground|person|contrast|none,
    "box": [x0,y0,x1,y1] in 0-1 card coords, "polarity": dark|bright, "mask": "path.png"}"""
    work.mkdir(parents=True, exist_ok=True)
    hint = hint or {}
    key = (ENGINE_VERSION + hashlib.sha1(photo.read_bytes()).hexdigest()[:12] + f"_{focus[0]:.2f}_{focus[1]:.2f}_"
           + hashlib.sha1(json.dumps(hint, sort_keys=True).encode()).hexdigest()[:8])
    meta_p = work / "analysis.json"
    if meta_p.exists():
        meta = json.loads(meta_p.read_text())
        if meta.get("key") == key and (work / "card.png").exists():
            return meta
    for stale in ("subject_mask.png", "sky_mask.png"):
        (work / stale).unlink(missing_ok=True)
    full = load_rgb(photo)
    card = cover(full, CW, CH, *focus)
    cv2.imwrite(str(work / "card.png"), cv2.cvtColor(np.uint8(card * 255), cv2.COLOR_RGB2BGR))

    def to_card(m):
        return None if m is None else np.clip(cover(m[..., None].repeat(3, 2), CW, CH, *focus)[..., 0], 0, 1)

    src = "none"
    want = hint.get("source", "auto")
    fg = vision_mask(photo, "foreground", work / "_fg.png", full.shape) if want in ("auto", "foreground") else None
    person = vision_mask(photo, "person", work / "_person.png", full.shape) if want in ("auto", "person") else None
    fg_c, person_c = to_card(fg), to_card(person)
    subj = None
    has_person = person_c is not None and (person_c > 0.5).mean() > 0.004
    if hint.get("mask"):
        mp = Path(hint["mask"]).expanduser()
        m = np.asarray(Image.open(mp).convert("L")).astype(F32) / 255.0
        subj, src = (to_card(m) if m.shape[:2] == full.shape[:2] else cv2.resize(m, (CW, CH))), "user-mask"
    elif hint.get("box"):
        box = hint["box"]
        cands = []
        if hint.get("polarity"):
            cands.append((contrast_mask(card, hint["polarity"], box), "contrast-box"))
        cands.append((grabcut_mask(card, box), "grabcut-box"))
        for m, s in cands:
            if m is not None:
                subj, src = m, s
                break
    elif want != "none":
        if fg_c is not None and 0.002 < (fg_c > 0.5).mean() < 0.85:
            subj, src = fg_c, "vision-foreground"
        if subj is None and has_person:
            subj, src = person_c, "vision-person"
        if subj is None and want in ("auto", "contrast"):
            cm = contrast_mask(card, hint.get("polarity"))
            if cm is not None:
                subj, src = cm, "contrast-blob"
    sky = sky_mask(card, subj)
    pal = palette_of(card)
    if subj is not None:
        cv2.imwrite(str(work / "subject_mask.png"), np.uint8(subj * 255))
    cv2.imwrite(str(work / "sky_mask.png"), np.uint8(sky * 255))

    sky_frac = float((sky > 0.5).mean())
    subj_frac = float((subj > 0.5).mean()) if subj is not None else 0.0
    Lc = lum(card)
    sky_contrast = float(Lc[sky > 0.5].mean() - Lc[sky < 0.5].mean()) if 0.02 < sky_frac < 0.98 else 0.0
    rec = []
    # Pure artistic living-growth mediums first (v3.0 default preference)
    rec.append(("flat_graphic", "纯艺术水粉/矢量插画：现场钢笔勾线→冷/金/暖三遍水粉分色晕染→活水波纹与压克力扫光"))
    rec.append(("risograph", "三色孔版印刷：从消失点爆破射出透视线框→三道实体油墨滚筒逐版套印 + 6fps 错位抖动"))
    rec.append(("crayon_pastel", "油画棒/蜡笔手绘：真实轮廓逐笔炭笔速写→暖/冷双遍斜向蜡笔涂色→6fps 手绘沸腾"))
    rec.append(("stipple_glow", "弥散点阵光绘：同心水波涟漪荡开→荧光星尘与轮廓波浪凝聚→活水波纹倒影"))
    if subj is not None and 0.02 < subj_frac < 0.65:
        rec.append(("inner_glow", f"磨砂内发光图形（主体占比 {subj_frac:.0%}）：枝干生长→手绘花瓣勾线→磨砂绽放→飘落微粒"))
    if sky_frac > 0.30 and sky_contrast > 0.25:
        rec.append(("silhouette", f"室外天际线剪影（天空占比 {sky_frac:.0%}）：落日晴空→天际线/桥桁切入→星夜万家灯火→升月流星"))
    rec.append(("lineart", "雾蓝发光建筑线稿 + 雨刮扫描显现"))
    if has_person and subj_frac < 0.20:
        rec.append(("glow", "孤立人物主体适合深蓝光柱 + 发光人形漂浮"))
    if subj is not None and 0.04 < subj_frac < 0.45:
        rec.append(("burn", "仅适合炙热/警示/情绪爆裂主题，慎套用于普通日常照"))
    # Photo-preserving editorial styles (only when user explicitly wants raw photographic fidelity)
    rec.append(("selective_depth", "【保真照片派】主体/高光区域留色聚光 + 景深大字穿插"))
    rec.append(("editorial_loupe", "【保真照片派】电影调色 + 局部细节放大窗 + 路线/时间轴"))
    rec.append(("masthead_film", "【保真照片派】画廊留白杂志头版 + 建筑感画窗推镜"))
    rec.append(("sticker_cinema", "【保真照片派】暗调电影实拍 + 阶梯色块贴纸标签"))
    if subj is not None and 0.02 < subj_frac < 0.6:
        rec.append(("cutout", "【保真抠图派】实拍主体抠图 + 纯色底 + 轻摆"))
    seen, recs = set(), []
    for n, why in rec:
        if n not in seen:
            seen.add(n)
            recs.append(dict(treatment=n, why=why))
    meta = dict(key=key, photo=str(photo), focus=list(focus), subject_source=src, has_person=bool(has_person),
                subject_frac=round(subj_frac, 4), sky_frac=round(sky_frac, 4), sky_contrast=round(sky_contrast, 3),
                subject_bbox=bbox(subj) if subj is not None else None, palette=pal,
                swatches=distinct_swatches(pal), recommend=recs)
    meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    return meta


def load_work(work: Path):
    card = cv2.cvtColor(cv2.imread(str(work / "card.png")), cv2.COLOR_BGR2RGB).astype(F32) / 255.0
    sp = work / "subject_mask.png"
    subj = cv2.imread(str(sp), cv2.IMREAD_GRAYSCALE).astype(F32) / 255.0 if sp.exists() else None
    sky = cv2.imread(str(work / "sky_mask.png"), cv2.IMREAD_GRAYSCALE).astype(F32) / 255.0
    return card, subj, sky


# ------------------------------------------------------------------ timeline
def make_timeline(dur: float, overrides: dict | None = None) -> dict:
    # Active 4-stage live-growth timeline:
    # Clean card + typography appear early; artwork physically draws/grows continuously from 0.85s -> dur-0.4s.
    sc = dur / 9.0
    tl = dict(
        card=round(0.45 * sc, 2),
        visual=round(0.85 * sc, 2),
        g1=round(0.75 * sc, 2),
        g2=round(1.35 * sc, 2),
        g3=round(1.95 * sc, 2),
        m0=round(0.85 * sc, 2),
        m1=max(round(0.85 * sc + 1.0, 2), round(dur - 0.40 * sc, 2)),
        dur=dur,
    )
    tl.update(overrides or {})
    return tl


class Ctx:
    def __init__(self, img, subj, sky, pal, meta, tl, seed=7, params=None, texture=None, bg_word=None):
        self.img, self.subj, self.sky, self.pal, self.meta = img, subj, sky, pal, meta
        self.tl, self.seed, self.params, self.texture, self.bg_word = tl, seed, params or {}, texture, bg_word
        self.rng = np.random.default_rng(seed)
        self.grain = (np.random.default_rng(seed + 99).standard_normal((CH, CW)).astype(F32) * 0.012)[..., None]
        self.yy, self.xx = np.mgrid[0:CH, 0:CW].astype(F32)


# ------------------------------------------------------------------ treatments
class Treatment:
    name = ""

    def __init__(self, c: Ctx):
        self.c = c
        self.P = c.pal
        self.setup()

    def col(self, k, d="#ffffff"):
        return hex2rgb(self.P.get(k, d))

    def tex(self, rgb, opacity=1.0):
        return over_prem(rgb, self.c.texture, opacity) if self.c.texture is not None else rgb

    def amp(self, t):  # motion fade-in
        return float(smoothstep(self.c.tl["visual"], self.c.tl["m0"] + 0.4, t))

    def setup(self):
        pass

    def base(self, t):
        raise NotImplementedError

    def frame(self, t, p, show):
        raise NotImplementedError

    hero_p = 1.0


def _subject_or_fallback(c: Ctx):
    if c.subj is not None and (c.subj > 0.5).mean() > 0.002:
        return c.subj
    cm = contrast_mask(c.img)
    if cm is not None:
        return cm
    m = np.zeros((CH, CW), F32)
    cv2.ellipse(m, (CW // 2, int(CH * 0.48)), (int(CW * 0.2), int(CH * 0.2)), 0, 0, 360, 1.0, -1)
    return blur(m, 4)


class Silhouette(Treatment):
    """Bridge / skyline twilight posters: dramatic multi-stage growth — open sunset sky ->
    skyline rises & overhead frame sweeps in -> sunset melts into indigo starlight while real
    city window lights twinkle awake -> crescent moon ascends & shooting star streaks across."""
    name = "silhouette"
    hero_p = 0.92

    def setup(self):
        c = self.c
        sky = c.sky
        if sky is None or (sky > 0.5).mean() < 0.08:
            sky = 1 - _subject_or_fallback(c)
        self.sky = sky.astype(F32)[..., None]
        self.shadow = self.col("shadow", "#02040b")
        hard = (self.sky[..., 0] > 0.5).astype(np.uint8)
        # Split black silhouette into top-attached overhead frame (e.g. bridge girder) & bottom skyline
        dark = (1 - hard).astype(np.uint8)
        nd, dlab, dstats, _ = cv2.connectedComponentsWithStats(dark, connectivity=4)
        top_sil = np.zeros_like(dark)
        bot_sil = np.zeros_like(dark)
        for i in range(1, nd):
            top_y = dstats[i, cv2.CC_STAT_TOP]
            bot_y = top_y + dstats[i, cv2.CC_STAT_HEIGHT]
            if top_y <= 2 and bot_y < CH * 0.72:
                top_sil[dlab == i] = 1
            else:
                bot_sil[dlab == i] = 1
        self.top_sil = blur(top_sil.astype(F32), 0.7)
        self.bot_sil = blur(bot_sil.astype(F32), 0.7)
        self.has_top_sil = float(top_sil.mean()) > 0.008

        # Extract REAL tiny warm city window lights & water glints inside the dark silhouette!
        L = lum(c.img)
        loc_bg = blur(L, 12.0)
        hsv = cv2.cvtColor(np.uint8(np.clip(c.img * 255, 0, 255)), cv2.COLOR_RGB2HSV)
        warm_h = ((hsv[..., 0] < 32) | (hsv[..., 0] > 165)).astype(F32)
        specks = np.clip((L - loc_bg - 0.06) * 5.0, 0, 1) * (0.45 + 0.55 * warm_h) * self.bot_sil
        # Restrict city windows to middle skyline band (avoid bright bottom bokeh artifacts)
        band = smoothstep(0.38, 0.46, c.yy / CH) * smoothstep(0.82, 0.72, c.yy / CH)
        self.city_lights = np.clip(specks * band, 0, 1)
        rng_l = np.random.default_rng(c.seed + 91)
        self.light_order = fbm(CH, CW, c.seed + 92, cell=28, octaves=2)
        self.light_twinkle = rng_l.uniform(0, 6.28, (CH // 4, CW // 4)).astype(F32)
        self.light_twinkle = cv2.resize(self.light_twinkle, (CW, CH), interpolation=cv2.INTER_NEAREST)

        # Measure skyline from top-connected sky components
        nc, clab, cstats, _ = cv2.connectedComponentsWithStats(hard, connectivity=4)
        top_sky = np.zeros_like(hard)
        for i in range(1, nc):
            if cstats[i, cv2.CC_STAT_TOP] <= 2 and cstats[i, cv2.CC_STAT_AREA] > 0.004 * hard.size:
                top_sky[clab == i] = 1
        horizon_mask = top_sky > 0 if top_sky.any() else (hard > 0)
        rows = np.where(horizon_mask.any(0), CH - 1 - np.argmax(horizon_mask[::-1], 0), 0).astype(F32)
        rows = cv2.GaussianBlur(rows[None], (0, 0), 25)[0]
        lo, hi = int(CW * 0.22), int(CW * 0.78)
        sx = c.params.get("sun_x")
        sx = int(sx * CW) if sx is not None else lo + int(np.argmax(rows[lo:hi]))
        sy = float(min(rows[sx], CH * 0.9))
        if sy < CH * 0.3:
            sy = CH * 0.62
        self.sx, self.sy = sx, sy
        h = sy / CH
        P = self.P
        # Stage 0 warm golden-rose sunset sky -> Stage 1 twilight -> Stage 2 starry indigo night
        self.gSunset = vgrad(CH, CW, [(0, "#1c2564"), (max(0.22, h * 0.52), "#c26c7c"),
                                      (min(0.95, h * 0.98), "#ffb770"), (1, "#ffcb82")])
        self.gA = vgrad(CH, CW, [(0, P["top"]), (0.45, P["mid"]), (1, P["bottom"])])
        self.gB = vgrad(CH, CW, [(0, P["dawn_top"]), (max(0.2, h * 0.62), P["dawn_mid"]),
                                 (h, P["dawn_bottom"]), (1, P["dawn_bottom"])])
        self.gN = vgrad(CH, CW, [(0, "#040826"), (max(0.25, h * 0.65), "#1d2769"),
                                 (h, "#3d468c"), (1, "#2a2f66")])
        rng = c.rng
        n = 115
        pts = np.stack([rng.uniform(0, CW, n), rng.uniform(0, max(80, sy * 0.85), n)], 1)
        ok = self.sky[pts[:, 1].astype(int).clip(0, CH - 1), pts[:, 0].astype(int).clip(0, CW - 1), 0] > 0.9
        self.stars = pts[ok]
        self.star_r = rng.uniform(0.6, 2.0, len(self.stars))
        self.star_w = rng.uniform(1.8, 4.6, len(self.stars))
        self.star_ph = rng.uniform(0, 6.28, len(self.stars))
        self.star_t0 = rng.uniform(0.32, 0.72, len(self.stars))
        self.motion = c.params.get("motion", "sunrise")

    def base(self, t):
        return (self.gSunset if self.motion == "night" else self.gA) + self.c.grain * 0.4

    def frame(self, t, p, show):
        if not show:
            return self.base(t), None
        c = self.c
        k = ease(p)
        if self.motion == "night":
            # Dramatic 3-phase sky metamorphosis: warm amber sunset (p=0) -> twilight (p=0.35) -> deep indigo night (p=0.8)
            k_dusk = ease(min(1.0, p / 0.42))
            k_night = ease(min(1.0, max(0.0, (p - 0.25) / 0.58)))
            sky = self.gSunset * (1 - k_dusk) + self.gA * k_dusk
            sky = sky * (1 - k_night) + self.gN * k_night
            # Warm horizon afterglow fading softly as night settles
            glow_y = np.exp(-((c.yy - self.sy) / (CH * 0.10)) ** 2) * (1.0 - 0.75 * k_night)
            sky = screen(sky, hex2rgb("#ff9f5c")[None, None] * (glow_y * 0.45)[..., None])
        else:
            sky = self.gA * (1 - k) + self.gB * k
            r0 = CW * (0.07 + 0.05 * k)
            sy = self.sy + (1 - k) * CH * 0.07
            d = np.sqrt((c.xx - self.sx) ** 2 + (c.yy - sy) ** 2)
            on = float(smoothstep(0.0, 0.2, p))
            disk = smoothstep(r0, r0 * 0.82, d)
            glow = np.exp(-(d / (r0 * 3.2)) ** 2) * 0.9 + np.exp(-(d / (r0 * 8)) ** 2) * 0.35
            haze = np.exp(-((c.yy - self.sy) / (CH * 0.05)) ** 2) * 0.35
            sun = self.col("sun")
            sky = screen(sky, (sun * disk[..., None] + sun * (glow + haze)[..., None] * 0.85) * on)

        # Progressive stars awakening one by one
        layer = np.zeros((CH, CW), F32)
        if len(self.stars):
            if self.motion == "night":
                birth = np.clip((p - self.star_t0) / 0.14, 0, 1)
                vals = (0.55 + 0.45 * np.sin(t * self.star_w + self.star_ph)) * birth
            else:
                vals = (0.55 + 0.45 * np.sin(t * self.star_w + self.star_ph)) * (0.6 * (1 - k))
            draw_dots(layer, self.stars, self.star_r, vals)
            sky = screen(sky, blur(layer, 0.7)[..., None] * 1.25)

        # Crescent moon physically RISING along an arc into its resting spot + shooting star!
        if self.motion == "night" and p > 0.24:
            mk = ease_out(min(1.0, (p - 0.24) / 0.46))
            mx0, my0 = c.params.get("moon", [0.74, 0.40])
            mx = CW * (mx0 - 0.06 * (1 - mk))
            my = CH * (my0 + 0.18 * (1 - mk))
            r = CW * (0.042 + 0.010 * mk)
            d1 = np.sqrt((c.xx - mx) ** 2 + (c.yy - my) ** 2)
            d2 = np.sqrt((c.xx - mx - r * 0.45) ** 2 + (c.yy - my + r * 0.2) ** 2)
            moon = smoothstep(r, r * 0.94, d1) * smoothstep(r * 0.90, r * 0.98, d2)
            mg = np.exp(-(d1 / (r * 3.2)) ** 2) * 0.42
            sky = screen(sky, hex2rgb("#ffeca8") * (moon + mg)[..., None] * mk)

            # Delicate shooting star streaking diagonally across the indigo sky (p: 0.62 -> 0.80)
            if 0.62 < p < 0.82:
                sp = (p - 0.62) / 0.20
                fade_s = math.sin(sp * math.pi)
                x_head = CW * (0.14 + 0.48 * sp)
                y_head = CH * (0.20 + 0.16 * sp)
                x_tail = x_head - CW * 0.12
                y_tail = y_head - CH * 0.04
                st_l = np.zeros((CH, CW), F32)
                cv2.line(st_l, (int(x_tail), int(y_tail)), (int(x_head), int(y_head)), 1.0, 2, cv2.LINE_AA)
                cv2.circle(st_l, (int(x_head), int(y_head)), 3, 1.0, -1, cv2.LINE_AA)
                sky = screen(sky, hex2rgb("#fff8df")[None, None] * (blur(st_l, 1.0) * 0.95 * fade_s)[..., None])

        # Stage 1 silhouette physical entrance: bottom skyline rises smoothly + top girder sweeps down!
        ent = ease_out(min(1.0, p / 0.24))
        dy_bot = int(round((1.0 - ent) * CH * 0.22))
        M_bot = np.float32([[1, 0, 0], [0, 1, dy_bot]])
        sil_bot = cv2.warpAffine(self.bot_sil, M_bot, (CW, CH), flags=cv2.INTER_LINEAR, borderValue=0)
        sil = sil_bot
        if self.has_top_sil:
            ent_t = ease_out(min(1.0, max(0.0, (p - 0.05) / 0.24)))
            dx_top = int(round((1.0 - ent_t) * CW * 0.26))
            dy_top = int(round(-(1.0 - ent_t) * CH * 0.18))
            M_top = np.float32([[1, 0, dx_top], [0, 1, dy_top]])
            sil_top = cv2.warpAffine(self.top_sil, M_top, (CW, CH), flags=cv2.INTER_LINEAR, borderValue=0)
            sil = np.clip(np.maximum(sil, sil_top), 0, 1)

        rgb = sky * (1.0 - sil[..., None]) + self.shadow[None, None] * sil[..., None]

        # Real London city window lights twinkling ON inside the dark skyline as dusk deepens!
        if self.motion == "night" and p > 0.26:
            lk = ease(min(1.0, (p - 0.26) / 0.50))
            lit = smoothstep(lk * 1.15 - 0.15, lk * 1.15, 1.0 - self.light_order)
            tw = 0.72 + 0.28 * np.sin(t * 3.8 + self.light_twinkle)
            win = cv2.warpAffine(self.city_lights * lit * tw, M_bot, (CW, CH), flags=cv2.INTER_LINEAR, borderValue=0)
            win_glow = blur(win, 5.0) * 0.90 + win * 1.45
            rgb = screen(rgb, hex2rgb("#ffd27d")[None, None] * np.clip(win_glow * lk * 1.05, 0, 1)[..., None])

        return np.clip(rgb + c.grain * 0.4, 0, 1), None


class Glow(Treatment):
    """Falling poster: subject becomes a glowing white figure on deep blue, a light beam from
    above, floating particles; it drifts / rotates and can dissolve into smoke at the end."""
    name = "glow"
    hero_p = 0.5

    def setup(self):
        c = self.c
        m = _subject_or_fallback(c)
        b = bbox(m)
        x0, y0, x1, y1 = b
        pad = 8
        x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(CW, x1 + pad), min(CH, y1 + pad)
        A = m[y0:y1, x0:x1]
        Ls = lum(c.img)[y0:y1, x0:x1]
        size = float(c.params.get("subject_size", 0.34))
        sc = min(size * CH / max(1, y1 - y0), 0.62 * CW / max(1, x1 - x0))
        self.A = cv2.resize(A, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC)
        self.Ls = cv2.resize(Ls, (self.A.shape[1], self.A.shape[0]))
        self.pos = (CW * float(c.params.get("subject_x", 0.5)), CH * float(c.params.get("subject_y", 0.44)))
        P = self.P
        g = vgrad(CH, CW, [(0, P["top"]), (0.45, P["mid"]), (1, P["bottom"])])
        d = np.sqrt(((c.xx - CW / 2) / CW) ** 2 + ((c.yy - CH * 0.42) / CH) ** 2)
        g *= (1.08 - 0.45 * np.clip(d, 0, 1))[..., None]
        border = np.zeros((CH, CW), F32)
        cv2.rectangle(border, (1, 1), (CW - 2, CH - 2), 1.0, 2)
        self.border = (blur(border, 5) * 1.6 + border)[..., None] * self.col("border")
        self.bg = np.clip(g, 0, 1)
        cx, cy = self.pos
        ytop = cy - self.A.shape[0] * 0.5
        y = c.yy
        wy = CW * (0.035 + 0.11 * np.clip(y / max(1, ytop), 0, 1.4))
        u = (c.xx - cx) / wy
        fall = np.clip(1 - y / (ytop * 1.35 + 1), 0, 1) ** 1.1
        self.beam_u, self.beam_core = u, np.exp(-u ** 2) * fall
        rng = c.rng
        self.parts = dict(x=rng.uniform(0, CW, 70), y0=rng.uniform(0, CH, 70), v=rng.uniform(12, 40, 70),
                          r=rng.uniform(0.8, 2.4, 70), ph=rng.uniform(0, 6.28, 70), a=rng.uniform(0.15, 0.55, 70))
        self.noise = fbm(CH, CW, c.seed + 5, cell=40, octaves=3)
        self.outro = c.params.get("outro", "hold")

    def base(self, t):
        return self.tex(np.clip(self.bg + self.border, 0, 1), 0.10) + self.c.grain * 0.5

    def frame(self, t, p, show):
        rgb = self.base(t)
        if not show:
            return rgb, None
        c = self.c
        a = self.amp(t)
        flick = 0.88 + 0.08 * math.sin(t * 2.3) + 0.04 * math.sin(t * 7.1)
        rays = 0.72 + 0.28 * np.sin(self.beam_u * 5 + t * 0.7) * np.sin(self.beam_u * 11 - t * 1.1)
        beam = self.beam_core * rays * flick
        rgb = screen(rgb, self.col("glow")[None, None] * beam[..., None] * 0.85)
        ang = 7.0 * math.sin(t * 2 * math.pi / 6.5) * a
        dy = 12.0 * math.sin(t * 2 * math.pi / 4.7) * a
        dx = 6.0 * math.sin(t * 2 * math.pi / 8.3) * a
        sh, sw = self.A.shape
        M = cv2.getRotationMatrix2D((sw / 2, sh / 2), ang, 1.0)
        M[0, 2] += self.pos[0] - sw / 2 + dx
        M[1, 2] += self.pos[1] - sh / 2 + dy
        A = cv2.warpAffine(self.A, M, (CW, CH), flags=cv2.INTER_LINEAR)
        S = cv2.warpAffine(self.Ls, M, (CW, CH), flags=cv2.INTER_LINEAR)
        smoke = None
        tl = c.tl
        if self.outro == "dissolve":
            q = (t - (tl["dur"] - 1.8)) / 1.4
            if q > 0:
                keep = smoothstep(q - 0.12, q, self.noise)
                gone = A * (1 - keep)
                A = A * keep
                sm = np.roll(blur(gone, 7), -int(40 * min(1, q)), axis=0)
                smoke = sm * (1 - min(1, q) * 0.6)
        halo = blur(A, 6) * 0.9 + blur(A, 24) * 0.6
        rgb = screen(rgb, self.col("glow")[None, None] * halo[..., None])
        core = A * (0.86 + 0.14 * S)
        rgb = over(rgb, np.ones(3, F32), core * 0.97)
        if smoke is not None:
            rgb = screen(rgb, self.col("glow")[None, None] * smoke[..., None] * 0.9)
        pr = self.parts
        ys = (pr["y0"] - pr["v"] * t) % CH
        xs = pr["x"] + 8 * np.sin(t * 0.8 + pr["ph"])
        layer = draw_dots(np.zeros((CH, CW), F32), np.stack([xs, ys], 1), pr["r"], pr["a"] * a)
        rgb = screen(rgb, blur(layer, 0.8)[..., None] * self.col("glow"))
        return rgb, None


class Cutout(Treatment):
    """Plum-blossom-blue / iced americano / lantern posters: the real subject cut out and placed
    on a flat colour field; it sways gently with soft drifting particles."""
    name = "cutout"
    hero_p = 0.6

    def setup(self):
        c = self.c
        m = _subject_or_fallback(c)
        self.A = blur(np.clip(m, 0, 1), 0.7)
        img = np.clip((c.img - 0.5) * 1.08 + 0.5, 0, 1)
        g = lum(img)[..., None]
        self.S = np.clip(g + (img - g) * 1.12, 0, 1)
        if "base" in self.P:
            base = self.col("base")
        else:
            bgpix = c.img[m < 0.2]
            mean = bgpix.mean(0) if len(bgpix) > 100 else c.img.reshape(-1, 3).mean(0)
            hsv = cv2.cvtColor(mean[None, None].astype(F32), cv2.COLOR_RGB2HSV)[0, 0]
            hsv[1] = float(np.clip(max(hsv[1] * 1.8, 0.62), 0, 0.92))
            hsv[2] = float(np.clip(hsv[2] * 1.2, 0.72, 0.95))
            base = cv2.cvtColor(hsv[None, None], cv2.COLOR_HSV2RGB)[0, 0]
            self.P["base"] = rgb2hex(base)
        self.base_col = base
        d = np.sqrt(((c.xx - CW * 0.5) / CW) ** 2 + ((c.yy - CH * 0.3) / CH) ** 2)
        self.bg = base[None, None] * (1.06 - 0.12 * np.clip(d, 0, 1))[..., None]
        b = bbox(self.A) or (0, 0, CW, CH)
        self.pivot = ((b[0] + b[2]) / 2, float(b[3] if b[3] < CH - 4 else CH))
        sub = self.S[self.A > 0.6]
        bright = sub[np.argsort(lum(sub[None])[0])[-max(1, len(sub) // 10):]].mean(0) if len(sub) > 50 else np.ones(3)
        self.pcol = bright.astype(F32)
        rng = c.rng
        n = 26
        self.parts = dict(x=rng.uniform(0, CW, n), y0=rng.uniform(0, CH, n), v=rng.uniform(10, 26, n),
                          r=rng.uniform(2.0, 5.0, n), ph=rng.uniform(0, 6.28, n))
        self.behind = bool(c.params.get("type_behind_subject", False))

    def base(self, t):
        return self.tex(self.bg, 0.06) + self.c.grain * 0.6

    def frame(self, t, p, show):
        rgb = self.base(t)
        if not show:
            return rgb, None
        a = self.amp(t)
        ang = 1.4 * math.sin(t * 2 * math.pi / 5.5) * a
        sc = 1 + 0.012 * math.sin(t * 2 * math.pi / 7.0) * a
        M = cv2.getRotationMatrix2D(self.pivot, ang, sc)
        A = cv2.warpAffine(self.A, M, (CW, CH), flags=cv2.INTER_LINEAR)
        S = cv2.warpAffine(self.S, M, (CW, CH), flags=cv2.INTER_LINEAR)
        shadow = np.roll(blur(A, 14), 12, axis=0) * 0.28
        rgb = over(rgb, rgb * 0.45, shadow)
        pr = self.parts
        ys = (pr["y0"] + pr["v"] * t) % CH
        xs = pr["x"] + 14 * np.sin(t * 0.6 + pr["ph"])
        layer = draw_dots(np.zeros((CH, CW), F32), np.stack([xs, ys], 1), pr["r"], np.full(len(xs), 0.85 * a))
        rgb = over(rgb, self.pcol[None, None], blur(layer, 1.2))
        if self.behind:
            prem = np.concatenate([S * A[..., None], A[..., None]], 2)
            return rgb, prem
        return over(rgb, S, A), None


class Burn(Treatment):
    """Scorching poster: a hole shaped like the subject burns through dark paper, bright light
    behind, glowing ember rim, flame tongues and rising sparks."""
    name = "burn"
    hero_p = 1.0

    def setup(self):
        c = self.c
        m = _subject_or_fallback(c)
        R = (blur(m, 3) > 0.5).astype(np.uint8)
        if R.mean() < 0.01:
            R[:] = 0
            cv2.ellipse(R, (CW // 2, int(CH * 0.5)), (int(CW * 0.22), int(CH * 0.26)), 0, 0, 360, 1, -1)
        R = cv2.morphologyEx(R, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
        R = (blur(R.astype(F32), 8) > 0.5).astype(np.uint8)
        s = float(c.params.get("burn_scale", 1.1))
        mo = cv2.moments(R)
        cx, cy = (mo["m10"] / max(1, mo["m00"]), mo["m01"] / max(1, mo["m00"]))
        M = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]])
        R = cv2.warpAffine(R, M, (CW, CH), flags=cv2.INTER_NEAREST)
        din = cv2.distanceTransform(R, cv2.DIST_L2, 5)
        dout = cv2.distanceTransform(1 - R, cv2.DIST_L2, 5)
        T = np.where(R > 0, 1 - din / (din.max() + 1e-6), 1 + dout / (0.08 * CW)).astype(F32)
        T += 0.22 * (fbm(CH, CW, c.seed + 1, cell=90) - 0.5) + 0.07 * (fbm(CH, CW, c.seed + 2, cell=18, octaves=2) - 0.5)
        self.T = T
        P = self.P
        paper = self.col("paper")
        mott = fbm(CH, CW, c.seed + 3, cell=200, octaves=3)
        self.paper = paper[None, None] * (0.8 + 0.4 * mott)[..., None]
        self.fn = fbm(CH, CW, c.seed + 4, cell=26, octaves=3)
        tl = c.tl
        rng = c.rng
        n = 110
        births = np.sort(rng.uniform(tl["visual"], tl["dur"], n))
        T4 = T[::4, ::4]
        pts = []
        for tb in births:
            th = self.th(tl, tb)
            ys, xs = np.where(np.abs(T4 - th) < 0.012)
            if len(xs) == 0:
                pts.append((np.nan, np.nan))
                continue
            i = rng.integers(len(xs))
            pts.append((xs[i] * 4.0, ys[i] * 4.0))
        self.sparks = dict(tb=births, p=np.array(pts, F32), v=rng.uniform(50, 150, n),
                           life=rng.uniform(0.8, 1.8, n), ph=rng.uniform(0, 6.28, n), r=rng.uniform(0.8, 2.0, n))

    @staticmethod
    def prog(tl, t):
        return min(1.0, max(0.0, (t - tl["m0"]) / max(0.1, tl["m1"] - tl["m0"])))

    def th(self, tl, t):
        if t < tl["visual"]:
            return -1.0
        return 0.035 + 0.975 * ease_out(self.prog(tl, t)) ** 0.9

    def base(self, t):
        return self.tex(self.paper, 0.07) + self.c.grain * 0.8

    def frame(self, t, p, show):
        rgb = self.base(t)
        if not show:
            return rgb, None
        c = self.c
        th = self.th(c.tl, t)
        flick = 1 + 0.06 * math.sin(t * 13) + 0.04 * math.sin(t * 23 + 1)
        d = th - self.T
        hole = smoothstep(0.0, 0.007, d)
        char = smoothstep(-0.07, 0.0, d) * (1 - hole)
        rgb = rgb * (1 - 0.8 * char[..., None]) + hex2rgb("#3a1a0a") * (0.35 * char * (1 - char))[..., None]
        glowp = blur(hole, 30)
        fire = self.col("fire")
        rgb = screen(rgb, fire[None, None] * (glowp * 0.55 * flick)[..., None])
        inner = smoothstep(0.0, 0.2, d)[..., None]
        hot = self.col("hot2") * (1 - inner) + self.col("hot") * inner
        rgb = over(rgb, hot, hole)
        rim = np.exp(-((d + 0.004) / 0.011) ** 2)
        rgb = screen(rgb, fire[None, None] * (rim * 1.25 * flick)[..., None])
        src = (rim > 0.3).astype(F32) * (d < 0.006)
        F = np.zeros_like(src)
        for k in range(1, 10):
            s = k * 7
            F[:-s] += src[s:] * (1 - k / 10)
        tongues = smoothstep(0.42, 0.78, np.roll(self.fn, -int(t * 170), axis=0))
        F = blur(F * tongues, 2.5)
        fcol = hex2rgb("#ff3c08") * (1 - np.clip(F, 0, 1)[..., None]) + hex2rgb("#ffd25a") * np.clip(F, 0, 1)[..., None]
        rgb = screen(rgb, fcol * np.clip(F * 1.3 * flick, 0, 1)[..., None])
        sp = self.sparks
        age = t - sp["tb"]
        alive = (age >= 0) & (age < sp["life"]) & ~np.isnan(sp["p"][:, 0])
        if alive.any():
            pts = sp["p"][alive].copy()
            ag = age[alive]
            pts[:, 1] -= sp["v"][alive] * ag
            pts[:, 0] += 10 * np.sin(ag * 4 + sp["ph"][alive])
            vals = (1 - ag / sp["life"][alive]) * 0.95
            layer = draw_dots(np.zeros((CH, CW), F32), pts, sp["r"][alive], vals)
            rgb = screen(rgb, hex2rgb("#ffb347")[None, None] * blur(layer, 1.0)[..., None] * 1.4)
        return np.clip(rgb, 0, 1), None


class Lineart(Treatment):
    """Wiper poster: the photo becomes thin glowing blue lines on a misty pale field, revealed by
    a wiper-like sweep; the subject area is a white glowing shape."""
    name = "lineart"
    hero_p = 1.0

    def setup(self):
        c = self.c
        g8 = np.uint8(lum(c.img) * 255)
        bil = cv2.bilateralFilter(g8, 9, 40, 9)
        e = cv2.Canny(bil, int(c.params.get("canny_lo", 40)), int(c.params.get("canny_hi", 120)))
        n, lab_, stats, _ = cv2.connectedComponentsWithStats((e > 0).astype(np.uint8), connectivity=8)
        small = np.where(stats[:, cv2.CC_STAT_AREA] < 40)[0]
        e[np.isin(lab_, small)] = 0
        lines = (e > 0).astype(F32)
        self.fill = None
        if c.subj is not None and (c.subj > 0.5).mean() > 0.01:
            hard = (c.subj > 0.5).astype(np.uint8)
            cont = cv2.morphologyEx(hard, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(F32)
            lines = np.maximum(lines * (1 - blur(c.subj, 2) * 0.85), cont)
            self.fill = blur(c.subj, 1.0)
        self.lines = blur(cv2.dilate(lines, np.ones((2, 2), np.uint8)), 0.6)
        self.glow = blur(self.lines, 3.0)
        px, py = c.params.get("pivot", [0.06, 0.95])
        self.pv = (px * CW, py * CH)
        ang = np.arctan2(self.pv[1] - c.yy, c.xx - self.pv[0])
        self.R = np.clip(ang / (math.pi / 2), -0.2, 1.2) + 0.02 * (fbm(CH, CW, c.seed + 6, cell=60) - 0.5)
        P = self.P
        g = vgrad(CH, CW, [(0, P["top"]), (1, P["bottom"])])
        cloud = blur(fbm(CH, CW, c.seed + 7, cell=260, octaves=3), 6)[..., None]
        self.bg = g * (1 - 0.35 * cloud) + 0.35 * cloud
        self.halo = blur(self.fill, 16) if self.fill is not None else None

    def base(self, t):
        return self.tex(self.bg, 0.08) + self.c.grain * 0.3

    def sweep(self, p):
        if p <= 0:
            return 0.2, 0.0
        a = ease(min(1, p / 0.6))
        th = 0.2 + 0.85 * a
        blade = th if p < 0.6 else (1.0 - ease((p - 0.6) / 0.3)) * 1.0
        return th, max(0.0, min(1.0, blade))

    def frame(self, t, p, show):
        rgb = self.base(t)
        if not show:
            return rgb, None
        th, blade = self.sweep(p)
        vis = smoothstep(th, th - 0.03, self.R)[..., None]
        if self.fill is not None:
            rgb = over(rgb, self.col("glow"), np.clip(self.halo * 1.5, 0, 1)[..., None] * 0.75 * vis)
            rgb = over(rgb, np.ones(3, F32), self.fill[..., None] * vis)
        shim = 0.9 + 0.1 * math.sin(t * 3)
        rgb = over(rgb, self.col("glow"), np.clip(self.glow * 1.4, 0, 1)[..., None] * 0.55 * vis * shim)
        rgb = over(rgb, self.col("line"), self.lines[..., None] * vis)
        if 0 < p and blade > 0.001:
            ang = blade * math.pi / 2
            L = math.hypot(CW, CH) * 0.95
            x0, y0 = self.pv
            dx, dy = math.cos(ang), -math.sin(ang)
            nx, ny = -dy, dx
            x1, y1 = x0 + dx * L, y0 + dy * L
            poly = np.array([[x0 + nx * 6, y0 + ny * 6], [x1 + nx * 2, y1 + ny * 2],
                             [x1 - nx * 2, y1 - ny * 2], [x0 - nx * 6, y0 - ny * 6]]) * 4
            lay = np.zeros((CH, CW), F32)
            cv2.fillPoly(lay, [poly.astype(np.int32)], 1.0, cv2.LINE_AA, 2)
            rgb = over(rgb, self.col("blade"), lay)
        return rgb, None


# ------------------------------------------------------------------ photo-preserving & v2 treatments
def _grade_film(img: np.ndarray, tint_rgb: np.ndarray, sat: float = 0.45,
                contrast: float = 1.15, exposure: float = 0.88, tint_amt: float = 0.28) -> np.ndarray:
    """Cinematic editorial film grading that preserves the real photograph's clarity & tone."""
    g = lum(img)[..., None]
    out = g + (img - g) * sat
    out = np.clip((out - 0.5) * contrast + 0.5, 0, 1) * exposure
    # Shadow-weighted color tint (cool teal / slate / warm sepia)
    shad = np.clip(1.0 - lum(out), 0, 1)[..., None] ** 1.15
    out = out * (1.0 - tint_amt * shad) + tint_rgb[None, None] * (tint_amt * shad * 1.45)
    return np.clip(out, 0, 1).astype(F32)


def _rect_mask(box, feather: float = 6.0) -> np.ndarray:
    x0, y0, x1, y1 = [float(v) for v in box]
    m = np.zeros((CH, CW), F32)
    cv2.rectangle(m, (int(x0 * CW), int(y0 * CH)), (int(x1 * CW), int(y1 * CH)), 1.0, -1)
    return blur(m, feather) if feather > 0 else m


def _readability_vignette(rgb: np.ndarray, top_h: float = 0.30, bot_h: float = 0.24,
                          strength: float = 0.52, tint: np.ndarray | None = None) -> np.ndarray:
    y = np.linspace(0, 1, CH, dtype=F32)[:, None]
    vt = smoothstep(top_h, 0.0, y) if top_h > 0 else 0.0
    vb = smoothstep(1.0 - bot_h, 1.0, y) if bot_h > 0 else 0.0
    v = np.clip(vt + vb, 0, 1)[..., None] * strength
    col = (tint if tint is not None else np.zeros(3, F32))[None, None]
    return rgb * (1.0 - v) + col * v


class SelectiveDepth(Treatment):
    """Photo-preserving selective color spotlight + giant depth-occluded background typography.
    Keeps the REAL photo graded into crisp architectural cinema monochrome/slate while a chosen
    hero region (e.g. crimson banner, podium, warm lamp) illuminates in rich true color; optional
    giant background word sits BEHIND foreground people/subject with subtle parallax."""
    name = "selective_depth"
    hero_p = 0.85

    def setup(self):
        c = self.c
        self.tint = self.col("tint", "#141923")
        self.shad = self.col("shadow", "#0b0d12")
        self.glow_c = self.col("glow", "#ff8b6b")
        sat = float(c.params.get("base_sat", 0.18))
        con = float(c.params.get("contrast", 1.18))
        exp = float(c.params.get("exposure", 0.86))
        self.graded = _grade_film(c.img, self.tint, sat=sat, contrast=con, exposure=exp, tint_amt=0.34)
        self.graded = _readability_vignette(self.graded,
                                            top_h=float(c.params.get("top_vig", 0.28)),
                                            bot_h=float(c.params.get("bot_vig", 0.22)),
                                            strength=float(c.params.get("vig_strength", 0.48)),
                                            tint=self.shad)
        # Hero selective-color mask (boxes, subject mask, and/or vivid warm hue preservation)
        spot = np.zeros((CH, CW), F32)
        boxes = c.params.get("spotlight_boxes") or ([c.params["spotlight_box"]] if c.params.get("spotlight_box") else [])
        for bx in boxes:
            spot = np.maximum(spot, _rect_mask(bx, feather=float(c.params.get("spot_feather", 8.0))))
        if not boxes and c.subj is not None and (c.subj > 0.5).mean() > 0.004:
            spot = blur(np.clip(c.subj, 0, 1), 3.0)
        if c.params.get("keep_warm", False):
            hsv = cv2.cvtColor(np.uint8(np.clip(c.img * 255, 0, 255)), cv2.COLOR_RGB2HSV)
            h_deg = hsv[..., 0].astype(F32) * 2.0
            s_v = hsv[..., 1].astype(F32) / 255.0
            v_v = hsv[..., 2].astype(F32) / 255.0
            warm = (((h_deg < 44) | (h_deg > 330)) & (s_v > 0.26) & (v_v > 0.18)).astype(F32)
            spot = np.maximum(spot, blur(warm, 4.0))
        if spot.max() < 0.05:
            spot = _rect_mask([0.2, 0.25, 0.8, 0.72], feather=40.0)
        self.spot = np.clip(spot, 0, 1)
        # Rich vivid hero version of the photo
        vivid = np.clip((c.img - 0.5) * 1.14 + 0.5, 0, 1)
        g = lum(vivid)[..., None]
        self.vivid = np.clip(g + (vivid - g) * 1.28, 0, 1).astype(F32)
        self.spot_halo = blur(self.spot, 28.0)

        # Foreground occluder mask (stands IN FRONT OF giant bg_word)
        occ = np.zeros((CH, CW), F32)
        occ_mode = c.params.get("occluder", "subject")
        if occ_mode == "lower_dark":
            # Foreground dark figures in lower half (great for seated classroom / crowd shots)
            lower = smoothstep(0.42, 0.56, c.yy / CH)
            occ = blur((lum(c.img) < 0.34).astype(F32) * lower, 2.0)
        elif occ_mode == "subject" and c.subj is not None:
            occ = blur(np.clip(c.subj, 0, 1), 1.2)
        if c.params.get("occluder_box"):
            occ = np.maximum(occ, _rect_mask(c.params["occluder_box"], feather=2.5))
        self.occ = np.clip(occ, 0, 1)
        self.bg_word = c.bg_word
        self.sweep_box = boxes[0] if boxes else None

    def base(self, t):
        return np.broadcast_to(self.shad[None, None], (CH, CW, 3)).copy() + self.c.grain * 0.6

    def frame(self, t, p, show):
        if not show:
            return self.base(t), None
        c = self.c
        k = ease(p)
        # Transition smoothly from cool muted real photo -> spotlighted selective-color cinema
        base_img = c.img * (1.0 - k * 0.85) + self.graded * (k * 0.85)
        rgb = base_img * (1.0 - self.spot[..., None] * k) + self.vivid * (self.spot[..., None] * k)
        # Depth-occluded giant background typography (drifts gently behind foreground!)
        if self.bg_word is not None:
            dx = int(round((k - 0.5) * 26.0))
            M = np.float32([[1, 0, dx], [0, 1, 0]])
            w_shift = cv2.warpAffine(self.bg_word, M, (CW, CH), flags=cv2.INTER_LINEAR)
            a_w = w_shift[..., 3:4] * (1.0 - self.occ[..., None]) * float(smoothstep(0.0, 0.28, p))
            rgb = rgb * (1.0 - a_w) + w_shift[..., :3] * (1.0 - self.occ[..., None]) * float(smoothstep(0.0, 0.28, p))
        # Subtle luminous warmth & diagonal gallery light sheen on the hero spotlight region
        pulse = 0.88 + 0.12 * math.sin(t * 2.2)
        rgb = screen(rgb, self.glow_c[None, None] * (self.spot_halo * 0.22 * k * pulse)[..., None])
        if k > 0.05:
            diag = (c.xx / CW + c.yy / CH * 0.55) - (0.3 + 1.35 * k)
            sheen = np.exp(-(diag / 0.065) ** 2) * self.spot * 0.34
            rgb = screen(rgb, np.ones(3, F32)[None, None] * sheen[..., None])
        # Subtle crisp 1px framing hairline around spotlight box if requested
        if c.params.get("frame_spotlight", False) and self.sweep_box and k > 0.15:
            x0, y0, x1, y1 = [int(v * s) for v, s in zip(self.sweep_box, (CW, CH, CW, CH))]
            line = np.zeros((CH, CW), F32)
            cv2.rectangle(line, (x0, y0), (x1, y1), 1.0, 2, cv2.LINE_AA)
            rgb = over(rgb, self.col("accent", "#ffffff"), line * 0.65 * ease(min(1.0, (k - 0.15) / 0.35)))
        return np.clip(rgb + c.grain * 0.6, 0, 1), None


class EditorialLoupe(Treatment):
    """Documentary cinema grade + animated floating detail loupe windows + HUD timeline bar.
    Preserves the REAL photograph and highlights its real micro-stories via crisp magnifying
    callout frames, target reticles, animated hairline leaders, and a gliding schedule bar."""
    name = "editorial_loupe"
    hero_p = 0.90

    def setup(self):
        c = self.c
        self.tint = self.col("tint", "#0e222c")
        self.shad = self.col("shadow", "#081319")
        self.accent = self.col("accent", "#5ce1e6")
        self.ink = self.col("ink", "#f2f7f8")
        self.graded = _grade_film(
            c.img, self.tint,
            sat=float(c.params.get("base_sat", 0.55)),
            contrast=float(c.params.get("contrast", 1.14)),
            exposure=float(c.params.get("exposure", 0.84)),
            tint_amt=float(c.params.get("tint_amt", 0.38)),
        )
        self.graded = _readability_vignette(
            self.graded,
            top_h=float(c.params.get("top_vig", 0.32)),
            bot_h=float(c.params.get("bot_vig", 0.26)),
            strength=float(c.params.get("vig_strength", 0.68)),
            tint=self.shad,
        )
        self.sharp_src = np.clip((c.img - 0.5) * 1.12 + 0.5, 0, 1).astype(F32)
        # Default loupes if none specified: zoom on subject bbox (or center detail)
        loupes = c.params.get("loupes")
        if not loupes:
            b = bbox(c.subj) if c.subj is not None else None
            if b is not None:
                sx0, sy0, sx1, sy1 = b[0] / CW, b[1] / CH, b[2] / CW, b[3] / CH
                cx, cy = (sx0 + sx1) / 2, (sy0 + sy1) / 2
                rw, rh = max(0.14, min(0.28, sx1 - sx0)), max(0.12, min(0.24, sy1 - sy0))
                src_b = [max(0.02, cx - rw / 2), max(0.02, cy - rh / 2), min(0.98, cx + rw / 2), min(0.98, cy + rh / 2)]
            else:
                src_b = [0.36, 0.42, 0.64, 0.62]
            loupes = [dict(src=src_b, dst=[0.56, 0.25, 0.94, 0.47], label="DETAIL · 01", zoom=1.15)]
        self.loupes = loupes
        self.hud_bar = c.params.get("hud_bar")  # e.g. {"y": 0.24, "x0": 0.05, "x1": 0.95}

    def base(self, t):
        return np.broadcast_to(self.shad[None, None], (CH, CW, 3)).copy() + self.c.grain * 0.5

    def _draw_brackets(self, layer, x0, y0, x1, y1, arm=14, thick=2):
        for (px, py, dx, dy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
            cv2.line(layer, (px, py), (px + dx * arm, py), 1.0, thick, cv2.LINE_AA)
            cv2.line(layer, (px, py), (px, py + dy * arm), 1.0, thick, cv2.LINE_AA)

    def frame(self, t, p, show):
        if not show:
            return self.base(t), None
        c = self.c
        k = ease(p)
        # Subtle rack-in from raw photo to crisp cinema grade
        rgb = c.img * (1.0 - min(1.0, k * 2.2) * 0.92) + self.graded * (min(1.0, k * 2.2) * 0.92)

        # Optional animated HUD route / schedule progress bar
        if self.hud_bar:
            by = int(float(self.hud_bar.get("y", 0.24)) * CH)
            bx0 = int(float(self.hud_bar.get("x0", 0.05)) * CW)
            bx1 = int(float(self.hud_bar.get("x1", 0.95)) * CW)
            bar_a = float(smoothstep(0.0, 0.22, p))
            if bar_a > 0.01:
                track = np.zeros((CH, CW), F32)
                cv2.line(track, (bx0, by), (bx1, by), 0.35, 2, cv2.LINE_AA)
                prog_x = int(bx0 + (bx1 - bx0) * ease(min(1.0, max(0.0, (p - 0.05) / 0.85))))
                cv2.line(track, (bx0, by), (prog_x, by), 1.0, 3, cv2.LINE_AA)
                # Tick marks
                for f in (0.0, 0.25, 0.5, 0.75, 1.0):
                    tx = int(bx0 + (bx1 - bx0) * f)
                    cv2.line(track, (tx, by - 5), (tx, by + 5), 0.65, 2, cv2.LINE_AA)
                rgb = over(rgb, self.accent, track * bar_a)
                dot = np.zeros((CH, CW), F32)
                cv2.circle(dot, (prog_x, by), 7, 1.0, -1, cv2.LINE_AA)
                rgb = screen(rgb, self.accent[None, None] * (blur(dot, 6) * 1.1 * bar_a)[..., None])
                rgb = over(rgb, np.ones(3, F32), dot * bar_a)

        # Floating detail magnification loupe windows (staggered animation)
        n_l = len(self.loupes)
        for idx, lp in enumerate(self.loupes):
            t_start = 0.08 + idx * (0.42 / max(1, n_l))
            lp_k = ease(min(1.0, max(0.0, (p - t_start) / 0.32)))
            if lp_k <= 0.005:
                continue
            sx0, sy0, sx1, sy1 = [int(v * s) for v, s in zip(lp["src"], (CW, CH, CW, CH))]
            dx0, dy0, dx1, dy1 = [int(v * s) for v, s in zip(lp["dst"], (CW, CH, CW, CH))]
            sx0, sy0 = max(0, sx0), max(0, sy0)
            sx1, sy1 = min(CW, max(sx0 + 4, sx1)), min(CH, max(sy0 + 4, sy1))
            dx0, dy0 = max(4, dx0), max(4, dy0)
            dx1, dy1 = min(CW - 4, max(dx0 + 20, dx1)), min(CH - 4, max(dy0 + 20, dy1))

            # 1) Corner brackets on source region in photo
            br = np.zeros((CH, CW), F32)
            self._draw_brackets(br, sx0, sy0, sx1, sy1, arm=12, thick=2)
            rgb = over(rgb, self.accent, br * (0.9 * lp_k))

            # 2) Animated hairline leader connecting source box center to destination window edge
            scx, scy = (sx0 + sx1) // 2, (sy0 + sy1) // 2
            dcx = dx0 if scx < dx0 else (dx1 if scx > dx1 else scx)
            dcy = dy1 if scy > dy1 else (dy0 if scy < dy0 else scy)
            ex = int(scx + (dcx - scx) * lp_k)
            ey = int(scy + (dcy - scy) * lp_k)
            lead = np.zeros((CH, CW), F32)
            cv2.line(lead, (scx, scy), (ex, ey), 1.0, 2, cv2.LINE_AA)
            cv2.circle(lead, (scx, scy), 4, 1.0, -1, cv2.LINE_AA)
            rgb = over(rgb, self.accent, lead * 0.85)

            # 3) Magnified detail card popping gently into place
            win_k = ease_out(min(1.0, max(0.0, (p - (t_start + 0.08)) / 0.28)))
            if win_k <= 0.01:
                continue
            dw, dh = dx1 - dx0, dy1 - dy0
            # Subtle living zoom inside the loupe
            z = float(lp.get("zoom", 1.12)) * (1.0 + 0.04 * math.sin(t * 1.4 + idx))
            patch = self.sharp_src[sy0:sy1, sx0:sx1]
            # Preserve patch aspect with cover crop into (dw, dh)
            ph, pw = patch.shape[:2]
            sc = max(dw / max(1, pw), dh / max(1, ph)) * z
            nw, nh = max(dw, int(math.ceil(pw * sc))), max(dh, int(math.ceil(ph * sc)))
            zoomed = cv2.resize(patch, (nw, nh), interpolation=cv2.INTER_CUBIC)
            ox, oy = (nw - dw) // 2, (nh - dh) // 2
            crop = zoomed[oy:oy + dh, ox:ox + dw]
            # Animate card height wipe-open from center
            cy_mid = (dy0 + dy1) // 2
            cur_h = max(2, int(dh * win_k))
            y_a = max(0, cy_mid - cur_h // 2)
            y_b = min(CH, y_a + cur_h)
            crop_sl = crop[(y_a - dy0):(y_b - dy0), :]
            # Soft shadow behind loupe card
            sh_m = np.zeros((CH, CW), F32)
            cv2.rectangle(sh_m, (dx0 + 4, y_a + 6), (dx1 + 4, y_b + 6), 1.0, -1)
            rgb = over(rgb, np.zeros(3, F32), blur(sh_m, 14) * 0.55 * win_k)
            # Composite crisp magnified detail
            rgb[y_a:y_b, dx0:dx1] = rgb[y_a:y_b, dx0:dx1] * (1 - win_k) + crop_sl * win_k
            # Crisp thin accent frame + subtle label bar
            frm = np.zeros((CH, CW), F32)
            cv2.rectangle(frm, (dx0, y_a), (dx1, y_b), 1.0, 2, cv2.LINE_AA)
            rgb = over(rgb, self.accent, frm * 0.92 * win_k)
            label = lp.get("label")
            if label and win_k > 0.6:
                la = float(smoothstep(0.6, 1.0, win_k))
                safe_lbl = str(label).replace("·", "/").replace("—", "-").encode("ascii", "ignore").decode("ascii").strip()
                tag_h = 24
                ty0 = max(0, y_a - tag_h)
                tw_box = min(CW - dx0, max(120, len(safe_lbl) * 10 + 18))
                rgb[ty0:y_a, dx0:dx0 + tw_box] *= (1.0 - 0.80 * la)
                tag_u8 = np.uint8(np.clip(rgb[ty0:y_a, dx0:dx0 + tw_box] * 255, 0, 255))
                cv2.putText(tag_u8, safe_lbl, (8, tag_h - 7), cv2.FONT_HERSHEY_SIMPLEX, 0.46,
                            tuple(int(v * 255) for v in self.ink), 1, cv2.LINE_AA)
                rgb[ty0:y_a, dx0:dx0 + tw_box] = tag_u8.astype(F32) / 255.0

        return np.clip(rgb + c.grain * 0.5, 0, 1), None


class InnerGlow(Treatment):
    """Frosted-glass diffused inner-glow aesthetic ('内发光磨砂玻璃 / 弥散内发光')
    with a 4-stage organic bloom choreography:
    Stage 1: botanical twigs/core grow inward from outer edges ->
    Stage 2: hand-drawn glowing petal contours pop cluster-by-cluster ->
    Stage 3: translucent frosted-glass inner-glow blooms full ->
    Stage 4: breeze sway + drifting falling petals across the open sky."""
    name = "inner_glow"
    hero_p = 0.92

    def setup(self):
        c = self.c
        m = _subject_or_fallback(c)
        hard = (blur(m, 1.5) > 0.5).astype(np.uint8)
        self.A = blur(hard.astype(F32), 1.4)
        din = cv2.distanceTransform(hard, cv2.DIST_L2, 5).astype(F32)
        dmax = max(12.0, float(din.max()))
        self.din_norm = np.clip(din / (dmax * float(c.params.get("core_ratio", 0.58))), 0, 1)
        self.outer_aura = blur(self.A, 22.0)
        self.bg = vgrad(CH, CW, [(0, self.P.get("top", "#f7fcff")), (1, self.P.get("bottom", "#d4f4ff"))])
        self.glow_c = self.col("glow", "#39d5f4")
        self.rim_c = self.col("rim", "#0ea5d9")
        self.twig_c = np.clip(self.rim_c * 0.48, 0, 1)
        self.frost = (np.random.default_rng(c.seed + 31).standard_normal((CH, CW)).astype(F32) * 0.022)[..., None]

        # Organic growth wave from outer borders inward (+ organic cluster noise for natural branching)
        border_dist = np.minimum(np.minimum(c.xx / CW, 1.0 - c.xx / CW),
                                 np.minimum(c.yy / CH, 1.0 - c.yy / CH))
        # Normalize border_dist across the actual mask pixels
        m_vals = border_dist[hard > 0]
        b_hi = float(np.percentile(m_vals, 96)) if len(m_vals) > 50 else 0.35
        b_norm = np.clip(border_dist / max(0.08, b_hi), 0, 1)
        org = fbm(CH, CW, c.seed + 33, cell=68, octaves=3)
        self.grow_map = np.clip(b_norm * 0.72 + org * 0.34, 0, 1)

        # Stage 1 botanical dark twigs/veins extracted from dark linear details inside mask
        u8 = np.uint8(np.clip(c.img * 255, 0, 255))
        L = lum(c.img)
        dark_twig = np.clip((0.56 - L) * 3.2, 0, 1) * self.A
        inner_edges = _clean_ink_edges(u8, lo=28, hi=85, min_area=18, dilate_px=2) * self.A
        self.twigs = np.clip(np.maximum(dark_twig * 1.15, inner_edges * 0.55), 0, 1)

        # Stage 2 hand-drawn petal outlines (mask silhouette boundary + inner floral contours)
        grad = cv2.morphologyEx(hard, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8)).astype(F32)
        self.petal_lines = np.clip(np.maximum(blur(grad, 0.8), inner_edges * 0.85), 0, 1)
        self.cluster_map = np.clip(b_norm * 0.52 + fbm(CH, CW, c.seed + 35, cell=54, octaves=3) * 0.55, 0, 1)

        # Stage 4 tumbling drifting petals across the sky window
        rng = np.random.default_rng(c.seed + 37)
        np_ = 28
        self.petals = dict(
            x0=rng.uniform(-40, CW + 40, np_),
            y0=rng.uniform(-40, CH + 40, np_),
            vx=rng.uniform(22, 58, np_),
            vy=rng.uniform(35, 82, np_),
            rx=rng.uniform(5.0, 10.5, np_),
            ry=rng.uniform(2.8, 5.8, np_),
            ang0=rng.uniform(0, 180, np_),
            spin=rng.uniform(-55, 55, np_),
            ph=rng.uniform(0, 6.28, np_),
            a=rng.uniform(0.45, 0.88, np_),
        )

    def base(self, t):
        return self.tex(self.bg, 0.06) + self.c.grain * 0.35

    def frame(self, t, p, show):
        rgb = self.base(t)
        if not show:
            return rgb, None
        # Living spring breeze gentle sway & breathing
        sway = ease(min(1.0, max(0.0, (p - 0.55) / 0.35)))
        breath = 0.88 + 0.12 * math.sin(t * 2.2) * sway
        dx = 5.5 * math.sin(t * 1.15) * sway
        dy = -6.5 * math.sin(t * 1.45) * sway
        M = np.float32([[1, 0, dx], [0, 1, dy]])

        # Stage 1 (p: 0.00 -> 0.34): Botanical twigs & branches grow inward from the borders!
        k1 = ease(min(1.0, p / 0.34))
        twig_vis = smoothstep(k1 * 1.12, k1 * 1.12 - 0.14, self.grow_map)
        # Twigs softly recede under the glowing petals once Stage 3 blooms
        twig_fade = 1.0 - 0.72 * ease(min(1.0, max(0.0, (p - 0.48) / 0.32)))
        tw_a = cv2.warpAffine(self.twigs * twig_vis * twig_fade, M, (CW, CH), flags=cv2.INTER_LINEAR)
        rgb = over(rgb, self.twig_c[None, None], np.clip(tw_a * 0.85, 0, 1))

        # Stage 2 (p: 0.20 -> 0.58): Crisp hand-sketched white/rose petal outlines bloom cluster-by-cluster!
        if p > 0.18:
            k2 = ease(min(1.0, (p - 0.18) / 0.38))
            sk_vis = smoothstep(k2 * 1.15, k2 * 1.15 - 0.16, self.cluster_map)
            # Sketched lines stay crisp during stage 2, then melt seamlessly into the glowing frosted petals!
            sk_fade = 1.0 - 0.78 * ease(min(1.0, max(0.0, (p - 0.56) / 0.28)))
            sk = cv2.warpAffine(self.petal_lines * sk_vis * sk_fade, M, (CW, CH), flags=cv2.INTER_LINEAR)
            rgb = over(rgb, np.ones(3, F32)[None, None], np.clip(blur(sk, 2.2) * 0.75, 0, 1))
            rgb = over(rgb, self.rim_c[None, None], np.clip(sk * 0.92, 0, 1))

        # Stage 3 (p: 0.42 -> 0.84): Luminous frosted-glass inner-glow blooms full outward from clusters!
        if p > 0.40:
            k3 = ease(min(1.0, (p - 0.40) / 0.42))
            bloom_m = smoothstep(k3 * 1.18, k3 * 1.18 - 0.20, self.cluster_map)
            A = cv2.warpAffine(self.A * bloom_m, M, (CW, CH), flags=cv2.INTER_LINEAR)
            dn = cv2.warpAffine(self.din_norm, M, (CW, CH), flags=cv2.INTER_LINEAR)
            aura = cv2.warpAffine(self.outer_aura * bloom_m, M, (CW, CH), flags=cv2.INTER_LINEAR)

            rgb = over(rgb, self.glow_c[None, None], np.clip(aura * 0.44 * breath, 0, 1))
            core_w = smoothstep(0.05, 0.88 * breath, dn)[..., None]
            rim_w = smoothstep(0.22, 0.0, dn)[..., None]
            fill = self.glow_c[None, None] * (1.0 - core_w) + np.ones(3, F32)[None, None] * core_w
            fill = fill * (1.0 - 0.38 * rim_w) + self.rim_c[None, None] * (0.38 * rim_w)
            fill = np.clip(fill + self.frost * A[..., None], 0, 1)
            rgb = over(rgb, fill, A * 0.96)

        # Stage 4 (p > 0.55): Drifting pink sakura petals tumbling diagonally across the cerulean sky!
        if p > 0.52:
            pa = ease(min(1.0, (p - 0.52) / 0.22))
            pt = self.petals
            p_lay = np.zeros((CH, CW), F32)
            p_core = np.zeros((CH, CW), F32)
            for i in range(len(pt["x0"])):
                px = (pt["x0"][i] + pt["vx"][i] * t + 18 * math.sin(t * 1.3 + pt["ph"][i])) % (CW + 80) - 40
                py = (pt["y0"][i] + pt["vy"][i] * t + 10 * math.cos(t * 1.1 + pt["ph"][i])) % (CH + 80) - 40
                ang = pt["ang0"][i] + pt["spin"][i] * t
                rx, ry = int(round(pt["rx"][i])), int(round(pt["ry"][i]))
                cv2.ellipse(p_lay, (int(px), int(py)), (rx, ry), ang, 0, 360, float(pt["a"][i] * pa), -1, cv2.LINE_AA)
                cv2.ellipse(p_core, (int(px), int(py)), (max(1, rx - 3), max(1, ry - 2)), ang, 0, 360,
                            float(pt["a"][i] * pa * 0.85), -1, cv2.LINE_AA)
            rgb = over(rgb, self.glow_c[None, None], np.clip(blur(p_lay, 0.8), 0, 1))
            rgb = over(rgb, np.ones(3, F32)[None, None], np.clip(p_core * 0.72, 0, 1))

        return np.clip(rgb, 0, 1), None


class MastheadFilm(Treatment):
    """Gallery magazine masthead layout:
    Clean gallery paper (or dark museum backdrop) with the REAL color-graded photo framed inside
    an architectural window below a spacious editorial masthead, animated with a crisp shutter reveal
    and slow museum push-in."""
    name = "masthead_film"
    hero_p = 0.85

    def setup(self):
        c = self.c
        self.paper = self.col("paper", "#f3f1eb")
        self.tint = self.col("tint", "#1c2228")
        self.rect = c.params.get("photo_rect", [0.044, 0.215, 0.956, 0.915])
        sat = float(c.params.get("photo_sat", 0.88))
        con = float(c.params.get("photo_contrast", 1.08))
        exp = float(c.params.get("photo_exposure", 0.98))
        self.graded = _grade_film(c.img, self.tint, sat=sat, contrast=con, exposure=exp,
                                  tint_amt=float(c.params.get("tint_amt", 0.12)))
        if c.params.get("selective_warm", False):
            hsv = cv2.cvtColor(np.uint8(np.clip(c.img * 255, 0, 255)), cv2.COLOR_RGB2HSV)
            h_deg = hsv[..., 0].astype(F32) * 2.0
            warm = (((h_deg < 44) | (h_deg > 330)) & (hsv[..., 1] > 60)).astype(F32)
            warm = blur(warm, 3.0)[..., None]
            vivid = np.clip((c.img - 0.5) * 1.12 + 0.5, 0, 1)
            self.graded = self.graded * (1.0 - warm) + vivid * warm
        self.photo_focus = c.params.get("photo_focus", [0.5, 0.52])

    def base(self, t):
        return np.broadcast_to(self.paper[None, None], (CH, CW, 3)).copy() + self.c.grain * 0.45

    def frame(self, t, p, show):
        rgb = self.base(t)
        if not show:
            return rgb, None
        x0, y0, x1, y1 = [int(v * s) for v, s in zip(self.rect, (CW, CH, CW, CH))]
        rw, rh = x1 - x0, y1 - y0
        # Smooth Ken-Burns push-in inside the clean gallery window
        k = ease(p)
        zoom = 1.0 + 0.065 * k
        nw, nh = int(round(rw * zoom)), int(round(rh * zoom))
        fx, fy = self.photo_focus
        win = cover(self.graded, nw, nh, fx, fy)
        ox, oy = int(round((nw - rw) * fx)), int(round((nh - rh) * fy))
        win = win[oy:oy + rh, ox:ox + rw]
        # Crisp architectural curtain reveal on entry
        rev = ease_out(min(1.0, max(0.0, (t - self.c.tl["visual"]) / 0.45)))
        vis_h = max(1, int(round(rh * rev)))
        rgb[y0:y0 + vis_h, x0:x1] = win[:vis_h, :]
        # Subtle editorial light-sweep sheen across the framed photo during hero motion
        if k > 0.05:
            yy, xx = np.mgrid[0:vis_h, 0:rw].astype(F32)
            diag = (xx / rw + yy / rh * 0.4) - (0.1 + 1.3 * k)
            sheen = np.exp(-(diag / 0.08) ** 2) * 0.14
            rgb[y0:y0 + vis_h, x0:x1] = screen(rgb[y0:y0 + vis_h, x0:x1], np.ones(3, F32)[None, None] * sheen[..., None])
        return np.clip(rgb, 0, 1), None


class StickerCinema(Treatment):
    """Moody cinema photograph + depth-occluded giant typography + subtle vignette.
    Designed to pair with `stepped` highlight blocks or `transit` labels so graphic badges feel
    physically anchored on a rich, atmospheric real photo."""
    name = "sticker_cinema"
    hero_p = 0.80

    def setup(self):
        c = self.c
        self.tint = self.col("tint", "#162132")
        self.shad = self.col("shadow", "#0b111c")
        self.graded = _grade_film(
            c.img, self.tint,
            sat=float(c.params.get("base_sat", 0.55)),
            contrast=float(c.params.get("contrast", 1.18)),
            exposure=float(c.params.get("exposure", 0.80)),
            tint_amt=float(c.params.get("tint_amt", 0.30)),
        )
        self.graded = _readability_vignette(self.graded, top_h=0.28, bot_h=0.22, strength=0.55, tint=self.shad)
        self.bg_word = c.bg_word
        self.occ = blur(np.clip(c.subj, 0, 1), 1.5) if c.subj is not None else np.zeros((CH, CW), F32)

    def base(self, t):
        return np.broadcast_to(self.shad[None, None], (CH, CW, 3)).copy() + self.c.grain * 0.5

    def frame(self, t, p, show):
        if not show:
            return self.base(t), None
        k = ease(p)
        zoom = 1.0 + 0.055 * k
        nw, nh = int(round(CW * zoom)), int(round(CH * zoom))
        zoomed = cv2.resize(self.graded, (nw, nh), interpolation=cv2.INTER_CUBIC)
        ox, oy = (nw - CW) // 2, (nh - CH) // 2
        rgb = zoomed[oy:oy + CH, ox:ox + CW]
        if self.bg_word is not None:
            dx = int(round((k - 0.5) * 20.0))
            M = np.float32([[1, 0, dx], [0, 1, 0]])
            w_shift = cv2.warpAffine(self.bg_word, M, (CW, CH), flags=cv2.INTER_LINEAR)
            a_w = w_shift[..., 3:4] * (1.0 - self.occ[..., None]) * float(smoothstep(0.0, 0.25, p))
            rgb = rgb * (1.0 - a_w) + w_shift[..., :3] * (1.0 - self.occ[..., None]) * float(smoothstep(0.0, 0.25, p))
        return np.clip(rgb + self.c.grain * 0.5, 0, 1), None


# ------------------------------------------------------------------ pure artistic engines (v2.5)
def _clean_ink_edges(img_u8: np.ndarray, lo: int = 45, hi: int = 125,
                     min_area: int = 35, dilate_px: int = 2) -> np.ndarray:
    """Extract crisp architectural/illustrative ink lines without noisy micro-specks."""
    gray = cv2.cvtColor(img_u8, cv2.COLOR_RGB2GRAY)
    sm = cv2.bilateralFilter(gray, 9, 45, 9)
    e = cv2.Canny(sm, lo, hi)
    n, lab_, stats, _ = cv2.connectedComponentsWithStats((e > 0).astype(np.uint8), connectivity=8)
    small = np.where(stats[:, cv2.CC_STAT_AREA] < min_area)[0]
    e[np.isin(lab_, small)] = 0
    lines = (e > 0).astype(F32)
    if dilate_px > 1:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dilate_px, dilate_px))
        lines = cv2.dilate(lines, k)
    return blur(lines, 0.55)


class FlatGraphic(Treatment):
    """Bold-outline flat graphic gouache illustration with live 4-stage creation choreography:
    Stage 1: Architectural ink outlines draw outward from the focal landmark on blank cream paper ->
    Stage 2: Cool navy/slate gouache shadows wash across ->
    Stage 3: Golden-ochre sunlit walls flood in ->
    Stage 4: Terracotta warm accents pop in ->
    Stage 5: Optional living water-shimmer ripples + sweeping diagonal acrylic sunlight sheen."""
    name = "flat_graphic"
    hero_p = 0.92

    def setup(self):
        c = self.c
        u8 = np.uint8(np.clip(c.img * 255, 0, 255))
        small = cv2.resize(u8, (450, 600), interpolation=cv2.INTER_AREA)
        flat = cv2.pyrMeanShiftFiltering(small, sp=14, sr=26)
        flat = cv2.bilateralFilter(flat, 9, 40, 9)
        flat = cv2.resize(flat, (CW, CH), interpolation=cv2.INTER_CUBIC).astype(F32) / 255.0

        L = lum(flat)
        hsv = cv2.cvtColor(np.uint8(np.clip(flat * 255, 0, 255)), cv2.COLOR_RGB2HSV)
        h_deg = hsv[..., 0].astype(F32) * 2.0
        sat = hsv[..., 1].astype(F32) / 255.0

        c_shad = self.col("shadow", "#1d2534")
        c_mid = self.col("mid", "#6d7c91")
        c_light = self.col("light", "#efe7d4")
        c_warm = self.col("warm", "#c7352d")
        c_gold = self.col("gold", "#e2a63b")
        self.c_out = self.col("outline", "#141820")
        self.paper = self.col("paper", "#f3ebd8")

        # Separate gouache tone & pigment washes so they paint in layer-by-layer!
        t1 = smoothstep(0.24, 0.34, L)[..., None]
        t2 = smoothstep(0.56, 0.66, L)[..., None]
        cool_art = c_shad[None, None] * (1 - t1) + c_mid[None, None] * t1
        cool_art = cool_art * (1 - t2) + c_light[None, None] * t2

        is_red = blur((((h_deg < 24) | (h_deg > 332)) & (sat > 0.25)).astype(F32), 2.0)[..., None]
        is_gold = blur(((h_deg >= 24) & (h_deg < 55) & (sat > 0.28)).astype(F32), 2.0)[..., None]
        hi_text = smoothstep(0.36, 0.56, L)[..., None]
        red_fill = c_warm[None, None] * (1 - 0.65 * hi_text) + c_gold[None, None] * (0.65 * hi_text)
        gold_fill = c_gold[None, None] * (0.85 + 0.25 * hi_text)

        # Progressive gouache wash layers: paper -> cool_art -> gold_art -> full_art (with warm terracotta!)
        gold_art = cool_art * (1 - is_gold * (1 - is_red)) + gold_fill * (is_gold * (1 - is_red))
        full_art = gold_art * (1 - is_red) + red_fill * is_red

        self.hero_box = c.params.get("hero_box")
        if self.hero_box:
            hm = _rect_mask(self.hero_box, feather=2.0)[..., None]
            h_u8 = np.uint8(np.clip(c.img * 255, 0, 255))
            h_bil = cv2.bilateralFilter(h_u8, 7, 30, 7).astype(F32) / 255.0
            Lh = lum(h_bil)[..., None]
            txt_w = smoothstep(0.32, 0.52, Lh)
            banner_art = c_warm[None, None] * (1 - 0.82 * txt_w) + hex2rgb("#f3d286")[None, None] * (0.82 * txt_w)
            full_art = full_art * (1 - hm) + banner_art * hm

        # Crisp ink outlines + organic paper tooth
        lines = _clean_ink_edges(
            np.uint8(np.clip(flat * 255, 0, 255)),
            lo=int(c.params.get("edge_lo", 32)),
            hi=int(c.params.get("edge_hi", 95)),
            min_area=int(c.params.get("min_area", 40)),
            dilate_px=int(c.params.get("line_px", 2)),
        )
        if self.hero_box:
            lines *= (1.0 - _rect_mask(self.hero_box, feather=1.0) * 0.85)
        self.outline_alpha = float(c.params.get("outline_alpha", 0.82))

        paper_tex = (fbm(CH, CW, c.seed + 19, cell=48, octaves=3) - 0.5)[..., None] * 0.045
        self.paper_bg = np.clip(self.paper[None, None] + paper_tex, 0, 1).astype(F32)
        self.cool_art = np.clip(cool_art + paper_tex, 0, 1).astype(F32)
        self.gold_art = np.clip(gold_art + paper_tex, 0, 1).astype(F32)
        self.full_art = np.clip(full_art + paper_tex, 0, 1).astype(F32)

        if c.params.get("top_vig", 0.24) > 0:
            tv, bv, vs = float(c.params.get("top_vig", 0.24)), float(c.params.get("bot_vig", 0.22)), float(c.params.get("vig_strength", 0.52))
            self.cool_art = _readability_vignette(self.cool_art, top_h=tv, bot_h=bv, strength=vs, tint=self.c_out)
            self.gold_art = _readability_vignette(self.gold_art, top_h=tv, bot_h=bv, strength=vs, tint=self.c_out)
            self.full_art = _readability_vignette(self.full_art, top_h=tv, bot_h=bv, strength=vs, tint=self.c_out)

        self.flat_lines = lines
        # Radial drafting map from focal landmark outward (e.g. campanile bell tower) + brush stroke tooth
        ox, oy = c.params.get("draw_origin", [0.52, 0.48])
        dist = np.sqrt(((c.xx / CW - ox) * 1.0) ** 2 + ((c.yy / CH - oy) * 1.15) ** 2)
        dist = dist / max(0.01, float(dist.max()))
        brush = fbm(CH, CW, c.seed + 23, cell=64, octaves=3)
        self.draw_map = np.clip(dist * 0.78 + brush * 0.28, 0, 1)
        self.wash_lr = np.clip(c.xx / CW * 0.78 + brush * 0.28, 0, 1)
        self.wash_rl = np.clip((1.0 - c.xx / CW) * 0.78 + brush * 0.28, 0, 1)
        self.wash_tb = np.clip(c.yy / CH * 0.75 + brush * 0.30, 0, 1)
        self.water_y = float(c.params.get("water_y", 0.0))

        self.bg_word = c.bg_word
        lower = smoothstep(0.45, 0.58, c.yy / CH)
        self.occ = blur((L < 0.30).astype(F32) * lower, 2.0)

    def base(self, t):
        return self.paper_bg.copy() + self.c.grain * 0.45

    def frame(self, t, p, show):
        if not show:
            return self.base(t), None
        c = self.c
        # Stage 1 (p: 0.00 -> 0.32): Crisp architectural ink outlines draft outward from landmark on blank paper!
        k_ink = ease(min(1.0, p / 0.32))
        ink_vis = smoothstep(k_ink * 1.12, k_ink * 1.12 - 0.14, self.draw_map)
        rgb = self.paper_bg.copy()

        # Stage 2 (p: 0.26 -> 0.54): Gouache Wash 1 — Navy & Slate shadows sweep left-to-right!
        if p > 0.24:
            k_c = ease(min(1.0, (p - 0.24) / 0.30))
            m_c = smoothstep(k_c * 1.15, k_c * 1.15 - 0.16, self.wash_lr)[..., None]
            rgb = rgb * (1 - m_c) + self.cool_art * m_c

        # Stage 3 (p: 0.46 -> 0.70): Gouache Wash 2 — Sunlit Golden-Ochre floods right-to-left!
        if p > 0.44:
            k_g = ease(min(1.0, (p - 0.44) / 0.26))
            m_g = smoothstep(k_g * 1.15, k_g * 1.15 - 0.16, self.wash_rl)[..., None]
            rgb = rgb * (1 - m_g) + self.gold_art * m_g

        # Stage 4 (p: 0.62 -> 0.82): Gouache Wash 3 — Terracotta Red Roofs & Warm Accents pop top-to-bottom!
        if p > 0.60:
            k_w = ease(min(1.0, (p - 0.60) / 0.22))
            m_w = smoothstep(k_w * 1.15, k_w * 1.15 - 0.15, self.wash_tb)[..., None]
            rgb = rgb * (1 - m_w) + self.full_art * m_w

        # Overlay progressively drawn crisp ink outlines on top of washes
        rgb = over(rgb, self.c_out[None, None], self.flat_lines * ink_vis * self.outline_alpha)

        # Stage 5 (p > 0.55): Living shimmering water ripples below water_y (if coastal/harbor scene!)
        if self.water_y > 0.05 and p > 0.45:
            wa = ease(min(1.0, (p - 0.45) / 0.28))
            w_mask = smoothstep(self.water_y - 0.015, self.water_y + 0.03, c.yy / CH)
            dx = (5.8 * np.sin(c.yy * 0.085 - t * 3.6) + 2.4 * np.sin(c.yy * 0.19 + t * 2.1)) * w_mask * wa
            mx = np.clip(c.xx + dx, 0, CW - 1).astype(F32)
            rgb = cv2.remap(rgb, mx, c.yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

        if self.bg_word is not None:
            k = ease(p)
            dx_w = int(round((k - 0.5) * 24.0))
            M = np.float32([[1, 0, dx_w], [0, 1, 0]])
            ws = cv2.warpAffine(self.bg_word, M, (CW, CH), flags=cv2.INTER_LINEAR)
            aw = ws[..., 3:4] * (1.0 - self.occ[..., None]) * float(smoothstep(0.0, 0.25, p))
            rgb = rgb * (1.0 - aw) + ws[..., :3] * (1.0 - self.occ[..., None]) * float(smoothstep(0.0, 0.25, p))

        # Sweeping Mediterranean sunlight / acrylic glass highlight band in final stage (p > 0.70)
        if p > 0.68:
            ks = (p - 0.68) / 0.32
            diag = (c.xx / CW + c.yy / CH * 0.55) - (0.05 + 1.55 * ease(ks))
            sheen = np.exp(-(diag / 0.075) ** 2) * 0.24 + np.exp(-((diag - 0.14) / 0.022) ** 2) * 0.16
            rgb = screen(rgb, np.ones(3, F32)[None, None] * sheen[..., None])
            if self.hero_box:
                hm = _rect_mask(self.hero_box, feather=18.0)
                pulse = 0.7 + 0.3 * math.sin(t * 2.4)
                rgb = screen(rgb, self.col("gold", "#e2a63b")[None, None] * (hm * 0.16 * ks * pulse)[..., None])
        return np.clip(rgb + c.grain * 0.45, 0, 1), None


class Risograph(Treatment):
    """Authentic 3-plate Risograph screenprint poster with physical printmaking choreography:
    Stage 1: Cobalt architectural perspective wireframe shoots outward from vanishing point ->
    Stage 2: Physical Ink Roller 1 (Key Indigo) sweeps top-to-bottom with roller bar ->
    Stage 3: Physical Ink Roller 2 (Fluorescent Coral) rolls bottom-to-top ->
    Stage 4: Physical Ink Roller 3 (Sun Gold) rolls right-to-left + 6fps analog misregistration boil!"""
    name = "risograph"
    hero_p = 0.92

    def setup(self):
        c = self.c
        self.paper_c = self.col("paper", "#f4efe2")
        self.ink1 = self.col("ink1", "#1836b2")
        self.ink2 = self.col("ink2", "#ef4b3c")
        self.ink3 = self.col("ink3", "#f2bd32")

        u8 = np.uint8(np.clip(c.img * 255, 0, 255))
        sm = cv2.bilateralFilter(u8, 7, 35, 7).astype(F32) / 255.0
        L = lum(sm)
        clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
        Lc = clahe.apply(np.uint8(np.clip(L * 255, 0, 255))).astype(F32) / 255.0
        L = 0.55 * L + 0.45 * Lc

        rng = np.random.default_rng(c.seed + 71)
        ang = math.radians(38)
        rx = c.xx * math.cos(ang) - c.yy * math.sin(ang)
        ry = c.xx * math.sin(ang) + c.yy * math.cos(ang)
        pitch = float(c.params.get("dot_pitch", 5.5))
        dots = 0.5 + 0.25 * (np.sin(rx * 2 * math.pi / pitch) + np.sin(ry * 2 * math.pi / pitch))
        grain_s = rng.random((CH, CW)).astype(F32)
        self.screen_pat = (0.52 * dots + 0.48 * grain_s).astype(F32)

        fib = fbm(CH, CW, c.seed + 72, cell=34, octaves=3)
        self.paper = np.clip(self.paper_c[None, None] * (0.95 + 0.09 * fib)[..., None], 0, 1).astype(F32)

        d1 = np.clip((0.78 - L) / 0.68, 0, 1) ** 1.05
        edges = _clean_ink_edges(u8, lo=42, hi=120, min_area=30, dilate_px=2)
        self.edges = edges
        self.plate1 = np.clip(np.maximum(smoothstep(0.15, 0.88, d1 + (self.screen_pat - 0.5) * 0.42), edges * 0.92), 0, 1)

        hsv = cv2.cvtColor(u8, cv2.COLOR_RGB2HSV)
        sat = hsv[..., 1].astype(F32) / 255.0
        mid_band = np.exp(-((L - 0.44) / 0.24) ** 2) * 0.58 + np.clip((sat - 0.20) * 1.8, 0, 0.85)
        self.plate2 = np.clip(smoothstep(0.22, 0.92, mid_band + (self.screen_pat - 0.5) * 0.38), 0, 1) * 0.74

        hi_band = np.exp(-((L - 0.70) / 0.18) ** 2) * 0.52
        self.plate3 = np.clip(smoothstep(0.26, 0.92, hi_band + (self.screen_pat - 0.5) * 0.35), 0, 1) * 0.68

        top_clean = float(c.params.get("top_clean", 0.24))
        if top_clean > 0:
            fade = smoothstep(top_clean * 0.45, top_clean * 1.15, c.yy / CH)
            self.edges *= (0.12 + 0.88 * fade)
            self.plate1 *= (0.12 + 0.88 * fade)
            self.plate2 *= (0.05 + 0.95 * fade)
            self.plate3 *= (0.10 + 0.90 * fade)
        bot_clean = float(c.params.get("bot_clean", 0.0))
        if bot_clean > 0:
            fade_b = smoothstep(1.0 - bot_clean * 0.65, 1.0 - bot_clean * 1.35, c.yy / CH)
            self.edges *= (0.06 + 0.94 * fade_b)
            self.plate1 *= (0.06 + 0.94 * fade_b)
            self.plate2 *= (0.04 + 0.96 * fade_b)
            self.plate3 *= (0.06 + 0.94 * fade_b)

        for bx in (c.params.get("accent_boxes") or []):
            self.plate2 = np.maximum(self.plate2, _rect_mask(bx, feather=4.0) * 0.78)
        for bx in (c.params.get("gold_boxes") or []):
            self.plate3 = np.maximum(self.plate3, _rect_mask(bx, feather=4.0) * 0.82)

        # Vanishing point radial distance map for Stage 1 architectural wireframe explosion!
        vx, vy = c.params.get("vanishing_point", [0.50, 0.52])
        self.r_vp = np.sqrt(((c.xx / CW - vx) * 1.1) ** 2 + ((c.yy / CH - vy) * 1.25) ** 2)
        self.r_vp = self.r_vp / max(0.01, float(self.r_vp.max()))

    @staticmethod
    def _overprint(dst: np.ndarray, ink_col: np.ndarray, alpha: np.ndarray) -> np.ndarray:
        a = np.clip(alpha, 0, 1)[..., None]
        ink_layer = 1.0 - (1.0 - ink_col[None, None]) * a
        return dst * ink_layer

    def base(self, t):
        return self.paper.copy()

    def frame(self, t, p, show):
        rgb = self.paper.copy()
        if not show:
            return rgb, None
        step = int(t * 6.0)
        rng = np.random.default_rng(self.c.seed + step * 17)
        ox1, oy1 = int(rng.integers(-1, 2)), int(rng.integers(-1, 2))
        ox2, oy2 = int(rng.integers(2, 6)), int(rng.integers(-4, -1))
        ox3, oy3 = int(rng.integers(-5, -1)), int(rng.integers(1, 4))

        # Stage 1 (p: 0.00 -> 0.28): Crisp cobalt wireframe shoots OUTWARD from vanishing point!
        k_wire = ease(min(1.0, p / 0.28))
        wire_m = smoothstep(k_wire * 1.12, k_wire * 1.12 - 0.14, self.r_vp)
        rgb = self._overprint(rgb, self.ink1, self.edges * wire_m * 0.92)

        # Stage 2 (p: 0.24 -> 0.52): Physical Ink Roller 1 (Klein Cobalt halftone) sweeps top -> bottom!
        if p > 0.22:
            k1 = ease(min(1.0, (p - 0.22) / 0.30))
            pos1 = k1 * 1.10
            wipe1 = smoothstep(pos1, pos1 - 0.10, self.c.yy / CH)
            p1 = np.roll(np.roll(self.plate1, oy1, axis=0), ox1, axis=1) * wipe1
            rgb = self._overprint(rgb, self.ink1, p1)
            # Crisp dark registration squeegee line moving across the paper during printing
            if 0.02 < k1 < 0.98:
                bar = np.exp(-((self.c.yy / CH - (pos1 - 0.04)) / 0.006) ** 2) * 0.55
                rgb = self._overprint(rgb, self.ink1, bar)

        # Stage 3 (p: 0.46 -> 0.72): Physical Ink Roller 2 (Fluorescent Coral) rolls bottom -> top!
        if p > 0.44:
            k2 = ease(min(1.0, (p - 0.44) / 0.28))
            pos2 = 1.0 - k2 * 1.10
            wipe2 = smoothstep(pos2, pos2 + 0.10, self.c.yy / CH)
            p2 = np.roll(np.roll(self.plate2, oy2, axis=0), ox2, axis=1) * wipe2
            rgb = self._overprint(rgb, self.ink2, p2)
            if 0.02 < k2 < 0.98:
                bar = np.exp(-((self.c.yy / CH - (pos2 + 0.04)) / 0.006) ** 2) * 0.50
                rgb = self._overprint(rgb, self.ink2, bar)

        # Stage 4 (p: 0.66 -> 0.88): Physical Ink Roller 3 (Sun Gold) rolls right -> left!
        if p > 0.64:
            k3 = ease(min(1.0, (p - 0.64) / 0.24))
            pos3 = 1.0 - k3 * 1.10
            wipe3 = smoothstep(pos3, pos3 + 0.10, self.c.xx / CW)
            p3 = np.roll(np.roll(self.plate3, oy3, axis=0), ox3, axis=1) * wipe3
            rgb = self._overprint(rgb, self.ink3, p3)

        # Stage 5 (p > 0.80): Subtle golden perspective pulse emanating from vanishing point
        if p > 0.78:
            kp = ease(min(1.0, (p - 0.78) / 0.22))
            ring_r = ((t * 0.38) % 1.0)
            ring = np.exp(-((self.r_vp - ring_r) / 0.045) ** 2) * (1.0 - ring_r) * 0.18 * kp
            rgb = screen(rgb, self.ink3[None, None] * ring[..., None])

        return np.clip(rgb, 0, 1), None


class CrayonPastel(Treatment):
    """Tactile oil-pastel / wax crayon hand-drawn illustration with TRUE live drawing choreography:
    Stage 1: Real OpenCV contour-by-contour charcoal pencil speed-drawing on blank watercolor paper ->
    Stage 2: Pass 1 warm/crimson diagonal wax-crayon scribble coloring ->
    Stage 3: Pass 2 secondary/green diagonal wax-crayon scribble coloring ->
    Stage 4: Living 6fps indie hand-drawn animation 'line boil' + floating pastel dust."""
    name = "crayon_pastel"
    hero_p = 0.92

    def setup(self):
        c = self.c
        self.paper_c = self.col("paper", "#faf5e8")
        self.out_c = self.col("outline", "#1d2228")
        rng = np.random.default_rng(c.seed + 51)
        n_fine = rng.random((CH, CW)).astype(F32)
        n_med = fbm(CH, CW, c.seed + 52, cell=28, octaves=3)
        k_sz = 11
        kern = np.zeros((k_sz, k_sz), F32)
        for i in range(k_sz):
            kern[k_sz - 1 - i, i] = 1.0
        kern /= kern.sum()
        self.tooth = np.clip(cv2.filter2D(n_fine, -1, kern) * 0.65 + n_med * 0.35, 0, 1)
        self.paper = np.clip(self.paper_c[None, None] * (0.94 + 0.09 * self.tooth)[..., None], 0, 1).astype(F32)

        u8 = np.uint8(np.clip(c.img * 255, 0, 255))
        detail = bool(c.params.get("preserve_small_text", False))
        work_sz = (675, 900) if detail else (450, 600)
        small = cv2.resize(u8, work_sz, interpolation=cv2.INTER_AREA)
        painted = cv2.stylization(small, sigma_s=22 if detail else 36, sigma_r=0.34 if detail else 0.42)
        painted = cv2.pyrMeanShiftFiltering(painted, sp=5 if detail else 8, sr=14 if detail else 20)
        painted = cv2.resize(painted, (CW, CH), interpolation=cv2.INTER_CUBIC).astype(F32) / 255.0
        g = lum(painted)[..., None]
        painted = np.clip(g + (painted - g) * float(c.params.get("pigment_sat", 1.55)), 0, 1)
        painted = np.clip((painted - 0.5) * 1.12 + 0.52, 0, 1)

        self.isolate = bool(c.params.get("isolate_subject", True))
        if self.isolate and c.subj is not None and (c.subj > 0.5).mean() > 0.02:
            wob = (fbm(CH, CW, c.seed + 53, cell=36, octaves=2) - 0.5) * 0.25
            self.mask = smoothstep(0.42, 0.58, blur(c.subj, 2.0) + wob)
        else:
            self.mask = np.ones((CH, CW), F32)

        L_p = lum(painted)
        pigment_cov = np.clip(1.0 - (1.0 - self.tooth) * (0.28 + 0.32 * L_p), 0.35, 1.0)
        self.crayon_rgb = self.paper * (1.0 - pigment_cov[..., None]) + painted * pigment_cov[..., None]

        edge_px = int(c.params.get("edge_px", 1 if detail else 2))
        edges = _clean_ink_edges(
            u8,
            lo=int(c.params.get("edge_lo", 52 if detail else 38)),
            hi=int(c.params.get("edge_hi", 145 if detail else 115)),
            min_area=int(c.params.get("min_area", 45 if detail else 30)),
            dilate_px=edge_px,
        )
        if self.isolate and c.subj is not None:
            hard = (self.mask > 0.5).astype(np.uint8)
            border = cv2.morphologyEx(hard, cv2.MORPH_GRADIENT, np.ones((4, 4), np.uint8)).astype(F32)
            edges = np.maximum(edges * self.mask * (0.55 if detail else 1.0), blur(border, 0.8))
        self.edges = np.clip(edges * (0.55 + 0.65 * self.tooth), 0, 1)

        # TRUE Contour-by-Contour Charcoal Speed-Drawing Map!
        edge_bin = (self.edges > 0.22).astype(np.uint8)
        cnts, _ = cv2.findContours(edge_bin, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        # Sort contours left-to-right & top-to-bottom by centroid so artist draws naturally across canvas
        cnts = [ct for ct in cnts if len(ct) >= 12]
        cnts.sort(key=lambda ct: (float(ct[:, 0, 0].mean()) * 0.6 + float(ct[:, 0, 1].mean()) * 0.4))
        total_pts = max(1, sum(len(ct) for ct in cnts))
        draw_t = np.full((CH, CW), 1.0, F32)
        acc = 0
        for ct in cnts:
            pts = ct[:, 0, :]
            n_pt = len(pts)
            # Draw contour segments in small batches with sequential normalized timestamp 0..1
            step_n = max(1, n_pt // 24)
            for s in range(0, n_pt - 1, step_n):
                e = min(n_pt, s + step_n + 1)
                ts = float(acc + s) / float(total_pts)
                cv2.polylines(draw_t, [pts[s:e].reshape(-1, 1, 2)], False, ts, 5, cv2.LINE_AA)
            acc += n_pt
        self.stroke_t = draw_t

        # Two-pass warm vs cool/green crayon scribble masks (so red apples & bowl color first, then green apples!)
        hsv_p = cv2.cvtColor(np.uint8(np.clip(painted * 255, 0, 255)), cv2.COLOR_RGB2HSV)
        hp = hsv_p[..., 0].astype(F32) * 2.0
        warm_m = (((hp < 46) | (hp > 315)) & (hsv_p[..., 1] > 35)).astype(F32)
        warm_frac = float((warm_m * self.mask).sum() / max(1.0, self.mask.sum()))
        if 0.12 < warm_frac < 0.88:
            self.pass1_m = blur(warm_m, 4.0)
            self.pass2_m = np.clip(1.0 - self.pass1_m, 0, 1)
        else:
            # Fallback spatial split if single-hue subject
            self.pass1_m = smoothstep(0.55, 0.45, c.xx / CW)
            self.pass2_m = 1.0 - self.pass1_m

        # Zig-zag diagonal back-and-forth crayon scribble map (simulates real hand hatching!)
        u = (c.xx / CW * 0.62 + c.yy / CH * 0.52)
        v = (c.xx / CW * 0.52 - c.yy / CH * 0.62 + 0.65)
        band = np.floor(u * 9.0)
        zig = np.where((band.astype(np.int32) % 2) == 0, v, 1.0 - v)
        self.scribble_map = np.clip((u * 0.86 + zig * 0.14) + (self.tooth - 0.5) * 0.14, 0, 1)

        # Precompute 4 boil frames for authentic 6fps hand-drawn animation!
        self.boils = []
        for b_i in range(4):
            dx = (fbm(CH, CW, c.seed + 60 + b_i * 2, cell=52, octaves=2) - 0.5) * 4.4
            dy = (fbm(CH, CW, c.seed + 61 + b_i * 2, cell=52, octaves=2) - 0.5) * 4.4
            mx = (c.xx + dx).astype(F32)
            my = (c.yy + dy).astype(F32)
            b_rgb = cv2.remap(self.crayon_rgb, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            b_msk = cv2.remap(self.mask, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            b_edg = cv2.remap(self.edges, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            frame_art = over(self.paper, b_rgb, b_msk)
            frame_art = over(frame_art, self.out_c[None, None], b_edg * 0.80)
            self.boils.append(np.clip(frame_art, 0, 1).astype(F32))

    def base(self, t):
        return self.paper.copy()

    def frame(self, t, p, show):
        if not show:
            return self.paper.copy(), None
        bi = int(t * 6.0) % len(self.boils)
        if p >= 0.84:
            return self.boils[bi], None

        # Stage 1 (p: 0.00 -> 0.36): Real charcoal pencil draws contours stroke-by-stroke on blank paper!
        k_draw = ease(min(1.0, p / 0.36))
        drawn_e = self.edges * smoothstep(k_draw + 0.03, k_draw - 0.02, self.stroke_t)
        # Subtle living boil already on completed strokes
        rgb = self.paper.copy()

        # Stage 2 (p: 0.32 -> 0.62): Pass 1 Warm Crayon Scribbles fill red apples & wooden bowl!
        cov = np.zeros((CH, CW), F32)
        if p > 0.30:
            k1 = ease(min(1.0, (p - 0.30) / 0.30))
            c1 = smoothstep(k1 * 1.18, k1 * 1.18 - 0.14, self.scribble_map)
            cov = np.maximum(cov, c1 * self.pass1_m)

        # Stage 3 (p: 0.56 -> 0.84): Pass 2 Secondary/Green Crayon Scribbles fill green apples!
        if p > 0.54:
            k2 = ease(min(1.0, (p - 0.54) / 0.30))
            c2 = smoothstep(k2 * 1.18, k2 * 1.18 - 0.14, 1.0 - self.scribble_map)
            cov = np.maximum(cov, c2 * self.pass2_m)

        if cov.max() > 0.005:
            # Use boiled crayon art masked by scribble progress so strokes feel hand-colored alive!
            rgb = rgb * (1.0 - (cov * self.mask)[..., None]) + self.boils[bi] * (cov * self.mask)[..., None]

        # Charcoal outline always crisp on top of crayon strokes
        rgb = over(rgb, self.out_c[None, None], drawn_e * 0.82)
        return np.clip(rgb, 0, 1), None


class StippleGlow(Treatment):
    """Dreamy luminous stipple & bioluminescent halo artwork with 4-stage living wake growth:
    Stage 1: Expanding concentric luminous water ripples awaken the dark velvet surface ->
    Stage 2: Sparkling stardust & glowing contours condense sequentially across subjects ->
    Stage 3: Bioluminescent halos & ivory cores bloom full ->
    Stage 4: Live undulating water-wave reflections + sweeping light pulse + rising fireflies."""
    name = "stipple_glow"
    hero_p = 0.90

    def setup(self):
        c = self.c
        self.bg_c = self.col("bg", "#06122b")
        self.glow_c = self.col("glow", "#4ec5ff")
        self.core_c = self.col("core", "#e8f9ff")
        L = lum(c.img)
        self.edges = _clean_ink_edges(np.uint8(np.clip(c.img * 255, 0, 255)), lo=35, hi=110, min_area=20, dilate_px=2)
        self.field = np.clip(smoothstep(0.28, 0.88, L) * 0.82 + self.edges * 0.75, 0, 1)
        if c.subj is not None and (c.subj > 0.5).mean() > 0.01:
            self.field = np.maximum(self.field, blur(c.subj, 2.0) * 0.92)
        self.halo = blur(self.field, 24.0) * 0.75 + blur(self.field, 8.0) * 0.65
        rng = np.random.default_rng(c.seed + 83)
        self.stip = rng.random((CH, CW)).astype(F32)
        self.bg = np.broadcast_to(self.bg_c[None, None], (CH, CW, 3)).copy()
        self.parts = dict(x=rng.uniform(0, CW, 110), y0=rng.uniform(0, CH, 110), v=rng.uniform(14, 42, 110),
                          r=rng.uniform(0.9, 2.6, 110), ph=rng.uniform(0, 6.28, 110), a=rng.uniform(0.25, 0.78, 110))
        # Radial wake wave from lead foreground anchor outward (e.g. front swan -> sentinel -> cygnets -> reflections!)
        ax, ay = c.params.get("anchor", [0.60, 0.64])
        self.ax, self.ay = ax, ay
        r_anc = np.sqrt(((c.xx / CW - ax) * 1.0) ** 2 + ((c.yy / CH - ay) * 1.1) ** 2)
        r_anc = r_anc / max(0.01, float(r_anc.max()))
        swirl = fbm(CH, CW, c.seed + 85, cell=56, octaves=3)
        self.wake_map = np.clip(r_anc * 0.76 + swirl * 0.28, 0, 1)
        self.water_y = float(c.params.get("water_y", 0.68))

    def base(self, t):
        return self.bg + self.c.grain * 0.5

    def frame(self, t, p, show):
        rgb = self.base(t)
        if not show:
            return rgb, None
        c = self.c
        pulse = 0.85 + 0.15 * math.sin(t * 2.2)

        # Stage 1 (p: 0.00 -> 0.42): Expanding concentric bioluminescent water ripple rings!
        r_ell = np.sqrt(((c.xx / CW - self.ax) * 1.0) ** 2 + ((c.yy / CH - self.ay) * 2.4) ** 2)
        rip = np.zeros((CH, CW), F32)
        for ri in range(3):
            rp = (p * 1.8 - ri * 0.22)
            if 0.0 < rp < 1.15:
                fade_r = max(0.0, 1.0 - rp / 1.15) * min(1.0, rp / 0.10)
                rip += np.exp(-((r_ell - rp * 0.95) / 0.028) ** 2) * fade_r * 0.55
        if rip.max() > 0.005:
            rgb = screen(rgb, self.glow_c[None, None] * np.clip(rip, 0, 1)[..., None])

        # Stage 2 (p: 0.12 -> 0.58): Glowing contours & stipple stardust condense outward in formation!
        k_edge = ease(min(1.0, max(0.0, (p - 0.08) / 0.46)))
        vis_edge = smoothstep(k_edge * 1.18, k_edge * 1.18 - 0.18, self.wake_map)
        # Stage 3 (p: 0.34 -> 0.78): Bioluminescent velvet halo & luminous ivory cores bloom full!
        k_bloom = ease(min(1.0, max(0.0, (p - 0.30) / 0.46)))
        vis_bloom = smoothstep(k_bloom * 1.18, k_bloom * 1.18 - 0.22, self.wake_map)

        sh = (self.stip + 0.22 * np.sin(t * 2.8 + c.yy * 0.018)) % 1.0
        dots = blur((sh < (self.field * vis_edge) * 0.74).astype(F32), 0.8)
        edge_glow = self.edges * vis_edge * (1.0 - 0.45 * k_bloom)

        rgb = screen(rgb, self.glow_c[None, None] * (self.halo * vis_bloom * 0.88 * pulse)[..., None])
        rgb = screen(rgb, self.core_c[None, None] * np.clip(dots * 0.84 + edge_glow * 0.65, 0, 1)[..., None])

        # Stage 4 (p > 0.42): Living sinusoidal water-wave ripple distortion on reflections below water_y!
        if self.water_y > 0.05 and p > 0.38:
            wa = ease(min(1.0, (p - 0.38) / 0.28))
            w_mask = smoothstep(self.water_y - 0.03, self.water_y + 0.05, c.yy / CH)
            dx = (7.2 * np.sin(c.yy * 0.085 - t * 4.2) + 2.8 * np.cos(c.yy * 0.17 + t * 2.6)) * w_mask * wa
            mx = np.clip(c.xx + dx, 0, CW - 1).astype(F32)
            rgb = cv2.remap(rgb, mx, c.yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

        # Rising luminescent firefly stardust motes
        pr = self.parts
        ma = ease(min(1.0, p / 0.30))
        ys = (pr["y0"] - pr["v"] * t) % CH
        xs = pr["x"] + 11 * np.sin(t * 1.0 + pr["ph"])
        lay = draw_dots(np.zeros((CH, CW), F32), np.stack([xs, ys], 1), pr["r"], pr["a"] * ma)
        rgb = screen(rgb, blur(lay, 0.9)[..., None] * self.core_c)
        return np.clip(rgb, 0, 1), None


TREATMENTS = dict(
    flat_graphic=FlatGraphic,
    risograph=Risograph,
    crayon_pastel=CrayonPastel,
    stipple_glow=StippleGlow,
    inner_glow=InnerGlow,
    lineart=Lineart,
    cutout=Cutout,
    silhouette=Silhouette,
    glow=Glow,
    burn=Burn,
    selective_depth=SelectiveDepth,
    editorial_loupe=EditorialLoupe,
    masthead_film=MastheadFilm,
    sticker_cinema=StickerCinema,
)
TREATMENTS.update(avant_treatments.make_avant_treatments(Treatment))


# ------------------------------------------------------------------ palette resolution
def resolve_palette(treatment: str, palette, meta: dict) -> dict:
    tdef = TREATMENT_DEFAULTS[treatment]["palette"]
    base = dict(PRESETS.get(tdef, {})) if tdef != "auto" else {}
    if isinstance(palette, str) and palette not in ("", "auto"):
        if palette not in PRESETS:
            raise ValueError(f"unknown palette {palette!r}; choose from {', '.join(PRESETS)} or auto")
        base.update(PRESETS[palette])
    elif isinstance(palette, dict):
        name = palette.get("preset")
        if name:
            base.update(PRESETS[name])
        base.update({k: v for k, v in palette.items() if k != "preset"})
    return base


def ink_for(treatment, pal):
    if pal.get("ink"):
        return pal["ink"]
    if treatment == "cutout" and "base" in pal:
        return "#ffffff" if lum(hex2rgb(pal["base"])[None, None])[0, 0] < 0.62 else "#141414"
    return "#ffffff"


# ------------------------------------------------------------------ preview sheet
def previews(work: Path, meta: dict):
    img, subj, sky = load_work(work)
    tl = make_timeline(9.0)
    tiles = []
    for name, cls in TREATMENTS.items():
        pal = resolve_palette(name, "auto", meta)
        ctx = Ctx(img, subj, sky, pal, meta, tl, seed=7)
        try:
            tr = cls(ctx)
            if name == "cutout" and "base" not in pal:
                pass
            p = tr.hero_p
            t = tl["m0"] + p * (tl["m1"] - tl["m0"])
            rgb, front = tr.frame(t, p, True)
            if front is not None:
                rgb = over_prem(rgb, front)
        except Exception as exc:  # keep sheet even if one treatment fails
            rgb = np.zeros((CH, CW, 3), F32)
            print(f"[preview] {name} failed: {exc}", file=sys.stderr)
        tile = cv2.resize(np.uint8(np.clip(rgb, 0, 1) * 255), (300, 400), interpolation=cv2.INTER_AREA)
        tile = cv2.cvtColor(tile, cv2.COLOR_RGB2BGR)
        cv2.rectangle(tile, (0, 0), (300, 30), (0, 0, 0), -1)
        cv2.putText(tile, name, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        tiles.append(tile)
    orig = cv2.resize(cv2.cvtColor(np.uint8(img * 255), cv2.COLOR_RGB2BGR), (300, 400))
    cv2.rectangle(orig, (0, 0), (300, 30), (0, 0, 0), -1)
    cv2.putText(orig, "photo", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    mk = img * 0.45
    mk = over(mk, np.array([0.2, 0.55, 1.0], F32), sky[..., None] * 0.45)
    if subj is not None:
        mk = over(mk, np.array([1.0, 0.25, 0.2], F32), subj[..., None] * 0.75)
    mk = cv2.resize(cv2.cvtColor(np.uint8(np.clip(mk, 0, 1) * 255), cv2.COLOR_RGB2BGR), (300, 400))
    for gx in range(1, 10):
        x = gx * 30
        cv2.line(mk, (x, 30), (x, 400), (90, 90, 90), 1)
        cv2.line(mk, (0, gx * 40), (300, gx * 40), (90, 90, 90), 1)
    cv2.rectangle(mk, (0, 0), (300, 30), (0, 0, 0), -1)
    cv2.putText(mk, "red=subject blue=sky", (8, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
    all_tiles = [orig, mk] + tiles
    # Pack cleanly into a 4-column grid (16 tiles: photo, mask, + 14 treatments -> 4x4)
    cols = 4
    while len(all_tiles) % cols != 0:
        all_tiles.append(np.zeros_like(orig))
    rows = [np.concatenate(all_tiles[i:i + cols], 1) for i in range(0, len(all_tiles), cols)]
    sheet = np.concatenate(rows, 0)
    out = work / "previews.jpg"
    cv2.imwrite(str(out), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return out


# ------------------------------------------------------------------ render
def subject_icon(subj, ink_hex):
    if subj is None:
        return None
    b = bbox(subj)
    if b is None:
        return None
    x0, y0, x1, y1 = b
    a = subj[y0:y1, x0:x1]
    s = 200 / max(a.shape)
    a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    rgba = np.zeros(a.shape + (4,), np.uint8)
    rgba[..., :3] = np.uint8(hex2rgb(ink_hex) * 255)
    rgba[..., 3] = np.uint8(np.clip(a, 0, 1) * 255)
    return typeset.png_data_uri(rgba)


def render(spec_path: Path, out: Path | None = None, fast=False, still_only=False) -> dict:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    base_dir = spec_path.parent
    photo = (base_dir / spec["photo"]).expanduser().resolve()
    treatment = spec.get("treatment", "geo_slice" if spec.get("mode") == "mask" else "silhouette")
    is_mask = (spec.get("mode") == "mask") or (treatment in mask_cinema.MASK_TREATMENTS)
    if is_mask:
        if treatment not in mask_cinema.MASK_TREATMENTS:
            raise ValueError(f"unknown mask treatment {treatment!r}; choose from {', '.join(mask_cinema.MASK_TREATMENTS)}")
        out = (out or base_dir / spec.get("out", f"{photo.stem}_mask.mp4")).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        work = out.parent / f"{out.stem}_work"
        focus = tuple(spec.get("focus", [0.5, 0.5]))
        meta = analyze(photo, work, focus, spec.get("subject"))
        img, subj, sky = load_work(work)
        res = mask_cinema.render_mask_spec(
            spec, base_dir, img, subj, sky, out, fast=fast, still_only=still_only,
            subject_source=meta["subject_source"], work_dir=work,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return res
    if treatment not in TREATMENTS:
        raise ValueError(f"unknown treatment {treatment!r}; choose from {', '.join(TREATMENTS)} (or mask mode: {', '.join(mask_cinema.MASK_TREATMENTS)})")
    layout = spec.get("layout") or TREATMENT_DEFAULTS[treatment]["layout"]
    out = (out or base_dir / spec.get("out", f"{photo.stem}_poster.mp4")).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    work = out.parent / f"{out.stem}_work"
    focus = tuple(spec.get("focus", [0.5, 0.5]))
    t0 = time.time()
    meta = analyze(photo, work, focus, spec.get("subject"))
    img, subj, sky = load_work(work)
    dur = float(spec.get("duration", 9.0))
    fps = int(spec.get("fps", 30 if not fast else 15))
    tl = make_timeline(dur, spec.get("timeline"))
    pal = resolve_palette(treatment, spec.get("palette", "auto"), meta)
    params = spec.get("params", {})
    seed = int(spec.get("seed", 7))

    # treatment first pass without texture to resolve auto colours (cutout base)
    probe = TREATMENTS[treatment](Ctx(img, subj, sky, pal, meta, tl, seed, params))
    ink = spec.get("ink") or ink_for(treatment, probe.P)
    text = typeset.merge_text(spec.get("text"))
    extras = dict(icon=subject_icon(subj, ink) if layout == "corners" else None,
                  swatches=spec.get("swatches") or meta.get("swatches"),
                  accent=pal.get("accent", "#0a1cf0"))
    doc = typeset.build_html(layout, text, ink, extras)
    (work / "type.html").write_text(doc, encoding="utf-8")
    layers = typeset.render_layers(doc, scale=1 if fast else 2)
    bg_word_layer = None
    bw_spec = params.get("bg_word")
    if bw_spec:
        if isinstance(bw_spec, str):
            bg_word_layer = typeset.render_bg_word(bw_spec, color=ink, scale=1 if fast else 2)
        elif isinstance(bw_spec, dict):
            bg_word_layer = typeset.render_bg_word(
                bw_spec.get("text", ""),
                color=bw_spec.get("color", ink),
                opacity=float(bw_spec.get("opacity", 0.22)),
                y_norm=float(bw_spec.get("y", 0.34)),
                repeat=int(bw_spec.get("repeat", 1)),
                scale=1 if fast else 2,
            )
    ctx = Ctx(img, subj, sky, probe.P, meta, tl, seed, params, texture=layers.get("tex"), bg_word=bg_word_layer)
    tr = TREATMENTS[treatment](ctx)

    full = load_rgb(photo)
    bgz = float(spec.get("bg_zoom", 1.08))
    bg = cover(full, int(W * bgz), int(H * bgz), *focus)
    del full
    reveal = spec.get("type_reveal", "cut")

    def type_alpha(t, key):
        t0_ = tl[key]
        if reveal == "fade":
            return float(smoothstep(t0_, t0_ + 0.25, t))
        return 1.0 if t >= t0_ else 0.0

    def frame_at(t):
        ox = (bg.shape[1] - W) / 2 + 13 * math.sin(t * 0.63) + 4 * math.sin(t * 1.7 + 1)
        oy = (bg.shape[0] - H) / 2 + 9 * math.cos(t * 0.51) + 3 * math.sin(t * 2.1)
        M = np.float32([[1, 0, -ox], [0, 1, -oy]])
        fr = cv2.warpAffine(bg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if t >= tl["card"]:
            p = min(1.0, max(0.0, (t - tl["m0"]) / max(0.1, tl["m1"] - tl["m0"])))
            card, front = tr.frame(t, p, t >= tl["visual"])
            for g in ("g1", "g2", "g3"):
                a = type_alpha(t, g)
                if a > 0:
                    card = over_prem(card, layers.get(g), a)
            if front is not None:
                card = over_prem(card, front)
            fr[CY:CY + CH, CX:CX + CW] = np.clip(card, 0, 1)
        return fr

    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(fps), "-i", "-"]
    hero_t = tl["m0"] + tr.hero_p * (tl["m1"] - tl["m0"])
    still = out.with_suffix(".still.jpg")
    cardp = out.with_suffix(".card.png")
    if still_only:
        hero = np.uint8(frame_at(hero_t) * 255 + 0.5)
        cv2.imwrite(str(still), cv2.cvtColor(hero, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 94])
        cv2.imwrite(str(cardp), cv2.cvtColor(hero[CY:CY + CH, CX:CX + CW], cv2.COLOR_RGB2BGR))
        res = dict(still=str(still), card=str(cardp), treatment=treatment, layout=layout, palette=probe.P,
                   ink=ink, seconds=round(time.time() - t0, 1), subject_source=meta["subject_source"])
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return res
    audio = spec.get("audio")
    if audio:
        cmd += ["-i", str((base_dir / audio).expanduser()), "-shortest", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast" if fast else "medium", "-crf", "17",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(round(dur * fps))
    dm = max(0.1, tl["m1"] - tl["m0"])
    sheet_ts = [min(0.25, tl["card"] * 0.5), tl["card"] + 0.12,
                tl["m0"] + 0.14 * dm, tl["m0"] + 0.30 * dm, tl["m0"] + 0.46 * dm,
                tl["m0"] + 0.64 * dm, tl["m0"] + 0.82 * dm, dur - 1 / fps]
    sheet_idx = {min(n - 1, int(round(s * fps))) for s in sheet_ts}
    thumbs = []
    hero_i = min(n - 1, int(round(hero_t * fps)))
    hero = None
    try:
        for i in range(n):
            fr = frame_at(i / fps)
            u8 = np.uint8(fr * 255 + 0.5)
            proc.stdin.write(u8.tobytes())
            if i in sheet_idx:
                thumbs.append(cv2.resize(u8, (270, 360), interpolation=cv2.INTER_AREA))
            if i == hero_i:
                hero = u8
    finally:
        proc.stdin.close()
        rc = proc.wait()
    if rc != 0:
        raise RuntimeError("ffmpeg failed")
    cv2.imwrite(str(still), cv2.cvtColor(hero, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 94])
    cv2.imwrite(str(cardp), cv2.cvtColor(hero[CY:CY + CH, CX:CX + CW], cv2.COLOR_RGB2BGR))
    sheet = out.with_suffix(".frames.jpg")
    cv2.imwrite(str(sheet), cv2.cvtColor(np.concatenate(thumbs, 1), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    res = dict(video=str(out), still=str(still), card=str(cardp), frames=str(sheet), treatment=treatment,
               layout=layout, palette=probe.P, ink=ink, duration=dur, fps=fps, seconds=round(time.time() - t0, 1),
               subject_source=meta["subject_source"])
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return res


def concat(inputs, out: Path):
    args = ["ffmpeg", "-v", "error", "-y"]
    for p in inputs:
        args += ["-i", str(p)]
    norms = [f"[{i}:v]fps=30,scale=1080:1440:force_original_aspect_ratio=decrease,pad=1080:1440:(ow-iw)/2:(oh-ih)/2,setsar=1[v{i}]"
             for i in range(len(inputs))]
    fl = ";".join(norms) + ";" + "".join(f"[v{i}]" for i in range(len(inputs))) + f"concat=n={len(inputs)}:v=1:a=0[v]"
    args += ["-filter_complex", fl, "-map", "[v]", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", str(out)]
    subprocess.run(args, check=True)
    print(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze")
    a.add_argument("photo")
    a.add_argument("--work")
    a.add_argument("--focus", nargs=2, type=float, default=[0.5, 0.5])
    a.add_argument("--box", nargs=4, type=float, help="subject box x0 y0 x1 y1 (0-1, card coords)")
    a.add_argument("--polarity", choices=["dark", "bright"])
    a.add_argument("--source", default="auto", choices=["auto", "foreground", "person", "contrast", "none"])
    a.add_argument("--mode", default="art", choices=["art", "mask"], help="art=艺术动态海报(默认) | mask=蒙版视界海报")
    r = sub.add_parser("render")
    r.add_argument("spec")
    r.add_argument("--out")
    r.add_argument("--fast", action="store_true", help="15fps / 1x type for quick drafts")
    r.add_argument("--still", action="store_true", help="only render the hero still + card png (seconds)")
    c = sub.add_parser("concat")
    c.add_argument("inputs", nargs="+")
    c.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.cmd == "analyze":
        photo = Path(args.photo).expanduser().resolve()
        work = Path(args.work).expanduser().resolve() if args.work else photo.parent / f"{photo.stem}_work"
        hint = {"source": args.source}
        if args.box:
            hint["box"] = args.box
        if args.polarity:
            hint["polarity"] = args.polarity
        meta = analyze(photo, work, tuple(args.focus), hint if (args.box or args.polarity or args.source != "auto") else None)
        if args.mode == "mask":
            img_c, subj_c, sky_c = load_work(work)
            img_f = cv2.resize(img_c, (W, H), interpolation=cv2.INTER_CUBIC)
            subj_f = cv2.resize(subj_c, (W, H), interpolation=cv2.INTER_LINEAR) if subj_c is not None else None
            sky_f = cv2.resize(sky_c, (W, H), interpolation=cv2.INTER_LINEAR) if sky_c is not None else None
            pv = mask_cinema.preview_sheet(img_f, subj_f, sky_f, work / "previews_mask.jpg")
        else:
            pv = previews(work, meta)
        meta["previews"] = str(pv)
        meta["work"] = str(work)
        print(json.dumps({k: meta[k] for k in ("work", "previews", "subject_source", "has_person", "subject_frac",
                                               "sky_frac", "sky_contrast", "swatches", "recommend")},
                         ensure_ascii=False, indent=2))
    elif args.cmd == "render":
        render(Path(args.spec).expanduser().resolve(), Path(args.out).expanduser().resolve() if args.out else None,
               args.fast, args.still)
    else:
        concat([Path(p) for p in args.inputs], Path(args.out))


if __name__ == "__main__":
    main()
