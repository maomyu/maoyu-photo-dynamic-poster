"""蒙版视界海报引擎 (Mask Vision Cinema Engine · Full-Bleed Hybrid I2V + Editorial Typography).

与默认「艺术动态海报」（3:4 浮框 + 绘画生长）完全区隔的独立视觉流派：
- 画布：1080x1440 全屏满画幅（无外围相框）
- 核心基因：
  1) AI 图生视频 / 首尾帧驱动画面主体与环境真实活起来（默认调用本机 vidmuse CLI / Seedance 2.5，
     输出与原生帧率 1:1 对齐的丝滑动态，彻底杜绝生硬卡顿与画面抽搐）；
  2) 几何蒙版时空切片、负片 PS 取景窗、3D 立体线框视窗、红月→金日昼夜跃迁、3D 流彩光环景深；
  3) 无字底图进 AI，后置 Playwright 2x 超清矢量杂志排版（Didot / DIN Condensed / Snell Roundhand /
     Songti SC + 比例微数据栏 + L 型角标），确保每一个中英文字母 100% 锐利不变形！

6 种独立视觉动态语言（treatment）：
  geo_slice      — 几何时空切片（圆环+垂直+斜切多气候平行时空，live_bg 实时同步驱动）
  eclipse_cut    — 红月棱角·昼夜跃迁（背后血红圆月→金日首尾帧/单帧流变+暖灯）
  neg_frame      — 负片取景窗·高清透视（外部红外残影+中央PS锚点高清活体视窗）
  wire_portal    — 立体线框·双态视窗（冷灰实拍中展开3D线框，框内点亮超现实活体彩界）
  beat_assemble  — 律动拼装·双光舞台（暗场平滑滑入分块视窗+双聚光锥+暖霓虹点亮）
  prism_halo     — 炫彩光环·雕塑景深（暗调雕塑/人物+3D流彩光环真实活体动效+动态景深压字）
"""
from __future__ import annotations

import html
import math
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

import vidmuse_i2v

W, H = 1080, 1440
F32 = np.float32

MASK_LAYOUTS = ("editorial_depth", "portal_skew", "frame_noir", "dominion_split")

MASK_PRESETS = {
    "season_cut": dict(accent="#ff4b3a", script="#ff5244", ink="#ffffff", secondary="#6de8ff"),
    "crimson_eclipse": dict(sun1="#c4141c", sun2="#ffe61a", wire="#e8ff1a", accent="#e8ff1a", script="#ff3842", ink="#ffffff"),
    "crimson_noir": dict(tint="#9c0c1c", accent="#ff2e44", script="#ff3d52", ink="#ffffff", frame="#ffffff"),
    "cyber_emerald": dict(portal="#18e89a", portal2="#ff3ea5", wire="#ffffff", accent="#42ff9e", script="#54ffb0", ink="#ffffff"),
    "neon_arcade": dict(accent="#1ef2ff", accent2="#ffe119", warm="#ff7a29", script="#ffe119", ink="#ffffff"),
    "iridescent_noir": dict(bg="#090b10", accent="#3cf0ff", script="#ff4db8", ink="#ffffff", ring_shift=0.0),
    "dominion_red": dict(bg="#092942", accent="#e61e2a", script="#f5c842", ink="#ffffff"),
}

MASK_DEFAULTS = {
    "geo_slice": dict(layout="editorial_depth", palette="season_cut", i2v_pipeline="live_bg"),
    "eclipse_cut": dict(layout="editorial_depth", palette="crimson_eclipse", i2v_pipeline="styled_plate"),
    "neg_frame": dict(layout="frame_noir", palette="crimson_noir", i2v_pipeline="live_bg"),
    "wire_portal": dict(layout="portal_skew", palette="cyber_emerald", i2v_pipeline="live_bg"),
    "beat_assemble": dict(layout="portal_skew", palette="neon_arcade", i2v_pipeline="live_bg"),
    "prism_halo": dict(layout="dominion_split", palette="iridescent_noir", i2v_pipeline="styled_plate"),
}

MASK_FONTS = dict(
    serif="'Didot','Bodoni 72','Bodoni 72 Oldstyle','Iowan Old Style',serif",
    script="'Snell Roundhand','Savoye LET','Brush Script MT','Apple Chancery',cursive",
    cond="'DIN Condensed','Impact','Avenir Next Condensed','Helvetica Neue',sans-serif",
    impact="'Impact','DIN Condensed','Avenir Next',sans-serif",
    sans="'Helvetica Neue','Avenir Next','PingFang SC',sans-serif",
    cn="'Songti SC','STSong','Hiragino Mincho ProN',serif",
    cns="'PingFang SC','Hiragino Sans GB','Helvetica Neue',sans-serif",
)


# ------------------------------------------------------------------ math & image utils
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


def over_prem(dst: np.ndarray, prem: np.ndarray | None, opacity: float = 1.0) -> np.ndarray:
    if prem is None or opacity <= 0.001:
        return dst
    a = prem[..., 3:4] * opacity
    return dst * (1.0 - a) + prem[..., :3] * opacity


def screen(dst: np.ndarray, add: np.ndarray) -> np.ndarray:
    return 1.0 - (1.0 - dst) * (1.0 - np.clip(add, 0.0, 1.0))


def color_grade(img: np.ndarray, sat: float = 1.0, contrast: float = 1.0, exp: float = 1.0,
                shadow_tint: str | None = None, hi_tint: str | None = None, tint_amt: float = 0.35) -> np.ndarray:
    g = lum(img)[..., None]
    out = g + (img - g) * sat
    out = np.clip((np.clip((out - 0.5) * contrast + 0.5, 0.0, 1.0)) * exp, 0.0, 1.0)
    L = np.clip(lum(out), 0.0, 1.0)[..., None]
    if shadow_tint:
        sc = hex2rgb(shadow_tint)[None, None]
        w_s = (np.clip(1.0 - L, 0.0, 1.0) ** 1.3) * tint_amt
        out = out * (1.0 - w_s) + sc * (w_s * 1.45)
    if hi_tint:
        hc = hex2rgb(hi_tint)[None, None]
        w_h = (L ** 1.2) * tint_amt
        out = out * (1.0 - w_h) + hc * (w_h * 1.25)
    return clamp01(out)


def duotone(img: np.ndarray, dark_hex: str, light_hex: str, contrast: float = 1.25) -> np.ndarray:
    L = np.clip((lum(img) - 0.5) * contrast + 0.5, 0.0, 1.0)[..., None]
    return clamp01(hex2rgb(dark_hex)[None, None] * (1.0 - L) + hex2rgb(light_hex)[None, None] * L)


def clean_edges(img: np.ndarray, lo: int = 45, hi: int = 125, dilate: int = 2) -> np.ndarray:
    u8 = np.uint8(np.clip(img * 255, 0, 255))
    gray = cv2.cvtColor(u8, cv2.COLOR_RGB2GRAY)
    sm = cv2.bilateralFilter(gray, 7, 35, 7)
    e = cv2.Canny(sm, lo, hi)
    lines = (e > 0).astype(F32)
    if dilate > 1:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dilate, dilate))
        lines = cv2.dilate(lines, k)
    return blur(lines, 0.5)


def extract_window_lights(img: np.ndarray) -> np.ndarray:
    L = lum(img)
    bg = blur(L, 14.0)
    specks = np.clip((L - bg - 0.05) * 4.5, 0.0, 1.0)
    return clamp01(specks)


def draw_anchor_box(rgb: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: np.ndarray,
                    thick: int = 2, handle: int = 7, alpha: float = 0.92) -> np.ndarray:
    lay = np.zeros((H, W), F32)
    cv2.rectangle(lay, (x0, y0), (x1, y1), 1.0, thick, cv2.LINE_AA)
    for (px, py) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1),
                     ((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1), (x0, (y0 + y1) // 2), (x1, (y0 + y1) // 2)):
        cv2.rectangle(lay, (px - handle, py - handle), (px + handle, py + handle), 1.0, -1)
    return over(rgb, col[None, None], lay * alpha)


def readability_vignette(rgb: np.ndarray, top_amt: float = 0.36, bot_amt: float = 0.46) -> np.ndarray:
    vy = np.linspace(0, 1, H, dtype=F32)[:, None]
    vig = (smoothstep(0.24, 0.0, vy) * top_amt + smoothstep(0.76, 1.0, vy) * bot_amt)[..., None]
    return rgb * (1.0 - vig)


def draw_kinetic_astrolabe(rgb: np.ndarray, cx: float, cy: float, r: float, t: float,
                           accent: np.ndarray, alpha: float = 0.85) -> np.ndarray:
    """Live rotating concentric editorial portal arcs, radial ticks & orbiting comet glint."""
    if alpha <= 0.01:
        return rgb
    lay = np.zeros((H, W), F32)
    glow = np.zeros((H, W), F32)
    icx, icy = int(round(cx)), int(round(cy))
    r1 = max(24, int(round(r * 1.06)))
    r2 = max(18, int(round(r * 0.94)))

    # Counter-rotating segmented outer & inner arcs
    ang1 = t * 22.0
    for off in (0.0, 115.0, 235.0):
        cv2.ellipse(lay, (icx, icy), (r1, r1), ang1 + off, 0, 74, 0.85, 2, cv2.LINE_AA)
    ang2 = -t * 30.0
    for off in (25.0, 155.0, 285.0):
        cv2.ellipse(lay, (icx, icy), (r2, r2), ang2 + off, 0, 52, 0.58, 1, cv2.LINE_AA)

    # 12 fine architectural degree ticks rotating slowly
    for k in range(12):
        th = math.radians(k * 30.0 + t * 8.0)
        p0 = (int(round(cx + math.cos(th) * (r1 + 4))), int(round(cy + math.sin(th) * (r1 + 4))))
        p1 = (int(round(cx + math.cos(th) * (r1 + 14))), int(round(cy + math.sin(th) * (r1 + 14))))
        cv2.line(lay, p0, p1, 0.65, 1, cv2.LINE_AA)

    # Smooth orbiting specular comet bead + trail
    for s in range(10):
        th_c = math.radians(t * 58.0 - s * 2.8)
        px = int(round(cx + math.cos(th_c) * r1))
        py = int(round(cy + math.sin(th_c) * r1))
        val = (1.0 - s / 10.0) ** 1.6
        cv2.circle(glow, (px, py), max(2, 6 - s // 2), val, -1, cv2.LINE_AA)

    out = screen(rgb, accent[None, None] * (blur(glow, 9.0) * 0.98 + lay * 0.22)[..., None] * alpha)
    out = over(out, np.ones(3, F32)[None, None], np.clip(lay * 0.74 + glow * 0.92, 0.0, 1.0) * alpha)
    return out


# ------------------------------------------------------------------ full-bleed mask typography (1080x1440)
def _e(s) -> str:
    return html.escape(str(s if s is not None else "")).replace("\n", "<br>")


def _vert(s: str) -> str:
    return "<br>".join(_e(c) for c in str(s) if c.strip())


def _mask_text_defaults(text: dict | None) -> dict:
    d = dict(
        title_en="SEASON CUT",
        script_en="Circle of Light",
        title_cn="时空*切片",
        sub_en="PARALLEL DIMENSIONS · VISUAL MONTAGE",
        sub_cn="同一空间内的多重时空切片",
        kicker="MASK VISION",
        code="NO.01",
        tag_l="45%\n30%\n20%\n5%",
        tag_r="DEPTH\nLAYER",
        vert_l="光影",
        vert_r="重构",
        foot_en="DESIGNED BY MASK VISION · LIVING EDITORIAL SERIES",
        foot_cn="空间层次 · 蒙版视界",
    )
    for k, v in (text or {}).items():
        if v is not None:
            d[k] = v
    return d


MASK_PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;background:transparent}}
#stage{{position:relative;width:1080px;height:1440px;overflow:hidden;color:{ink};
-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision}}
.g{{position:absolute;left:0;top:0;width:1080px;height:1440px}}
.g>*{{position:absolute;margin:0}}
.fit{{white-space:nowrap;display:inline-block}}
.row{{display:flex;justify-content:space-between;align-items:center}}
</style></head><body><div id="stage">
<div class="g" id="back">{back}</div>
<div class="g" id="g1">{g1}</div>
<div class="g" id="g2">{g2}</div>
<div class="g" id="g3">{g3}</div>
</div><script>
function fit(){{document.querySelectorAll('.fit').forEach(el=>{{
 const w=+el.dataset.w; let fs=parseFloat(getComputedStyle(el).fontSize); let g=0;
 if(el.dataset.grow==='1'){{while(el.getBoundingClientRect().width<w&&g++<500){{fs+=1;el.style.fontSize=fs+'px'}}}}
 g=0; while(el.getBoundingClientRect().width>w&&fs>8&&g++<800){{fs-=.5;el.style.fontSize=fs+'px'}}
}});return true}}
</script></body></html>"""


def build_mask_html(layout: str, t: dict, pal: dict) -> str:
    f = MASK_FONTS
    ink = pal.get("ink", "#ffffff")
    accent = pal.get("accent", "#e8ff1a")
    script_c = pal.get("script", "#ff4252")
    M = 48

    top_bar = (
        f'<div class="row" style="left:{M}px;top:30px;width:{W - 2*M}px;font:600 13px/1 {f["sans"]};'
        f'letter-spacing:2.4px;text-transform:uppercase;opacity:.84">'
        f'<span>■ {_e(t["kicker"])}</span><span>{_e(t["sub_en"])}</span><span>{_e(t["code"])}</span></div>'
        f'<div style="left:{M}px;top:56px;width:{W - 2*M}px;height:1px;background:currentColor;opacity:.26"></div>'
    )
    pct_lines = [ln.strip() for ln in str(t.get("tag_l", "")).splitlines() if ln.strip()]
    pct_html = "".join(
        f'<div style="margin-bottom:10px;text-shadow:0 3px 12px rgba(0,0,0,.85)">'
        f'<div style="font:700 22px/1 {f["cond"]};letter-spacing:.5px">{_e(ln)}</div>'
        f'<div style="width:44px;height:2px;background:{accent};opacity:.85;margin-top:3px"></div></div>'
        for ln in pct_lines[:4]
    )

    if layout == "editorial_depth":
        back = (
            f'<div class="fit" data-w="980" data-grow="1" style="left:{M}px;top:82px;'
            f'font:400 136px/.90 {f["serif"]};letter-spacing:-3px;color:{ink};'
            f'text-shadow:0 8px 32px rgba(0,0,0,.42)">{_e(t["title_en"])}</div>'
        )
        g1 = top_bar
        g2 = (
            f'<div class="fit" data-w="640" style="right:{M}px;top:154px;'
            f'font:400 96px/1 {f["script"]};color:{script_c};transform:rotate(-5deg);'
            f'text-shadow:0 6px 24px rgba(0,0,0,.48)">{_e(t["script_en"])}</div>'
            f'<div style="left:{M}px;top:248px;font:600 32px/1.15 {f["cn"]};letter-spacing:4px;'
            f'text-shadow:0 4px 16px rgba(0,0,0,.58)">{_e(t["title_cn"])}</div>'
            f'<div style="left:{M}px;top:294px;font:400 15px/1.4 {f["cns"]};opacity:.88;'
            f'text-shadow:0 2px 10px rgba(0,0,0,.65)">{_e(t["sub_cn"])}</div>'
        )
        g3 = (
            f'<div style="left:{M}px;bottom:148px">{pct_html}</div>'
            f'<div style="right:{M}px;bottom:148px;text-align:right;font:400 58px/1 {f["script"]};'
            f'color:{accent};transform:rotate(-6deg);text-shadow:0 4px 18px rgba(0,0,0,.55)">{_e(t["script_en"])}</div>'
            f'<div style="left:{M}px;bottom:86px;width:{W - 2*M}px;height:1px;background:currentColor;opacity:.28"></div>'
            f'<div class="row" style="left:{M}px;bottom:42px;width:{W - 2*M}px;font:500 14px/1 {f["sans"]};'
            f'letter-spacing:1.8px;text-transform:uppercase;opacity:.86">'
            f'<span>{_e(t["foot_cn"])}</span><span>{_e(t["foot_en"])}</span></div>'
        )
    elif layout == "portal_skew":
        back = (
            f'<div class="fit" data-w="940" data-grow="1" style="left:{M + 10}px;top:172px;'
            f'font:800 132px/.86 {f["cond"]};letter-spacing:2px;text-transform:uppercase;color:{accent};'
            f'transform:skewY(-7deg);transform-origin:left top;'
            f'text-shadow:0 10px 30px rgba(0,0,0,.55)">{_e(t["title_en"])}</div>'
        )
        g1 = top_bar
        g2 = (
            f'<div style="left:{M + 14}px;top:314px;padding:6px 18px;background:{accent};color:#0b0d10;'
            f'font:700 28px/1.1 {f["cns"]};letter-spacing:2px;transform:skewY(-7deg);transform-origin:left top">'
            f'{_e(t["title_cn"])}</div>'
            f'<div style="right:{M}px;top:210px;text-align:right;font:400 66px/1 {f["script"]};'
            f'color:{ink};transform:rotate(-7deg);text-shadow:0 4px 18px rgba(0,0,0,.6)">{_e(t["script_en"])}</div>'
        )
        g3 = (
            f'<div style="left:{M}px;bottom:140px">{pct_html}</div>'
            f'<div style="right:{M}px;bottom:138px;max-width:440px;text-align:right;font:500 18px/1.45 {f["cns"]};'
            f'text-shadow:0 3px 12px rgba(0,0,0,.75)">{_e(t["sub_cn"])}</div>'
            f'<div style="left:{M}px;bottom:84px;width:{W - 2*M}px;height:1px;background:{accent};opacity:.45"></div>'
            f'<div class="row" style="left:{M}px;bottom:40px;width:{W - 2*M}px;font:600 13px/1 {f["sans"]};'
            f'letter-spacing:2px;text-transform:uppercase;opacity:.88">'
            f'<span>{_e(t["foot_cn"])}</span><span style="color:{accent}">{_e(t["foot_en"])}</span></div>'
        )
    elif layout == "frame_noir":
        back = (
            f'<div class="fit" data-w="980" data-grow="1" style="left:{M}px;top:76px;'
            f'font:800 154px/.88 {f["cond"]};letter-spacing:2px;text-transform:uppercase;color:{ink};opacity:.92;'
            f'text-shadow:0 8px 30px rgba(0,0,0,.55)">{_e(t["title_en"])}</div>'
        )
        g1 = top_bar
        g2 = (
            f'<div style="left:{M}px;top:290px;font:600 72px/1.15 {f["cn"]};color:{ink};'
            f'text-shadow:0 6px 24px rgba(0,0,0,.72)">{_vert(t["vert_l"])}</div>'
            f'<div style="right:{M}px;bottom:290px;font:600 72px/1.15 {f["cn"]};color:{ink};'
            f'text-shadow:0 6px 24px rgba(0,0,0,.72)">{_vert(t["vert_r"])}</div>'
            f'<div style="right:{M}px;top:310px;text-align:right">{pct_html}</div>'
        )
        g3 = (
            f'<div class="fit" data-w="980" style="left:{M}px;bottom:108px;'
            f'font:400 116px/.95 {f["script"]};color:{ink};text-shadow:0 8px 28px rgba(0,0,0,.68)">'
            f'{_e(t["script_en"])}</div>'
            f'<div style="right:{M}px;bottom:118px;font:700 44px/1 {f["cond"]};letter-spacing:2px;'
            f'color:{accent};text-transform:uppercase;text-shadow:0 4px 16px rgba(0,0,0,.8)">'
            f'{_e(t["title_cn"])}</div>'
            f'<div style="left:{M}px;bottom:84px;width:{W - 2*M}px;height:1px;background:currentColor;opacity:.32"></div>'
            f'<div class="row" style="left:{M}px;bottom:40px;width:{W - 2*M}px;font:500 13px/1 {f["sans"]};'
            f'letter-spacing:1.8px;text-transform:uppercase;opacity:.84">'
            f'<span>{_e(t["sub_cn"])}</span><span>{_e(t["foot_en"])}</span></div>'
        )
    else:
        # dominion_split: monolithic condensed headline BEHIND moving subject + slanted neon script + L-bracket!
        back = (
            f'<div class="fit" data-w="984" data-grow="1" style="left:{M}px;top:68px;'
            f'font:800 212px/.82 {f["cond"]};letter-spacing:-2px;text-transform:uppercase;color:{accent};'
            f'text-shadow:0 12px 36px rgba(0,0,0,.48)">{_e(t["title_en"])}</div>'
        )
        g1 = top_bar
        g2 = (
            f'<div class="fit" data-w="520" style="right:{M}px;top:370px;text-align:right;'
            f'font:400 84px/.95 {f["script"]};color:{script_c};transform:rotate(-7deg);'
            f'text-shadow:0 4px 18px rgba(0,0,0,.92),0 0 26px rgba(0,0,0,.68)">{_e(t["script_en"])}</div>'
            f'<div style="right:{M}px;top:476px;text-align:right;font:600 30px/1.2 {f["cn"]};'
            f'letter-spacing:4px;text-shadow:0 4px 16px rgba(0,0,0,.92)">{_e(t["title_cn"])}</div>'
        )
        g3 = (
            f'<div style="left:{M}px;bottom:76px;width:440px;padding:0 0 14px 18px;'
            f'border-left:2.5px solid {ink};border-bottom:2.5px solid {ink}">'
            f'<div style="font:400 32px/1.1 {f["serif"]};font-style:italic;margin-bottom:8px">{_e(t["sub_en"])}</div>'
            f'<div style="font:400 15px/1.45 {f["cns"]};opacity:.88">{_e(t["sub_cn"])}</div></div>'
            f'<div style="right:{M}px;bottom:84px;text-align:right">{pct_html}</div>'
            f'<div class="row" style="left:{M}px;bottom:32px;width:{W - 2*M}px;font:500 12px/1 {f["sans"]};'
            f'letter-spacing:2px;text-transform:uppercase;opacity:.78">'
            f'<span>{_e(t["foot_cn"])}</span><span>{_e(t["foot_en"])}</span></div>'
        )

    return MASK_PAGE.format(ink=ink, back=back, g1=g1, g2=g2, g3=g3)


def render_mask_type(layout: str, text: dict | None, pal: dict, scale: int = 2) -> dict:
    from playwright.sync_api import sync_playwright
    doc = build_mask_html(layout, _mask_text_defaults(text), pal)
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=scale)
        page.set_content(doc, wait_until="load")
        page.evaluate("document.fonts.ready.then(()=>true)")
        page.evaluate("fit()")
        for gid in ("back", "g1", "g2", "g3"):
            page.evaluate(
                "gid=>document.querySelectorAll('.g').forEach(g=>g.style.visibility=(g.id===gid?'visible':'hidden'))",
                gid,
            )
            png = page.locator("#stage").screenshot(omit_background=True)
            arr = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)
            if arr is None or arr.ndim != 3 or arr.shape[2] != 4:
                out[gid] = None
                continue
            rgba = cv2.cvtColor(arr, cv2.COLOR_BGRA2RGBA).astype(F32) / 255.0
            rgba[..., :3] *= rgba[..., 3:4]
            if rgba.shape[1] != W or rgba.shape[0] != H:
                rgba = cv2.resize(rgba, (W, H), interpolation=cv2.INTER_AREA)
            out[gid] = rgba if rgba[..., 3].max() > 0.01 else None
        browser.close()
    return out


# ------------------------------------------------------------------ 6 Mask Vision Engines
class MaskTreatment:
    name = ""
    hero_t = 5.4

    def __init__(self, img: np.ndarray, subj: np.ndarray | None, sky: np.ndarray | None,
                 pal: dict, params: dict, seed: int = 7, dur: float = 8.0):
        self.img = img
        self.subj = subj
        self.sky = sky
        self.P = pal
        self.params = params or {}
        self.seed = seed
        self.dur = dur
        self.yy, self.xx = np.mgrid[0:H, 0:W].astype(F32)
        self.grain = (np.random.default_rng(seed + 404).standard_normal((H, W)).astype(F32) * 0.012)[..., None]
        self.setup()

    def col(self, k: str, fb: str = "#ffffff") -> np.ndarray:
        return hex2rgb(self.P.get(k, fb))

    def occluder(self) -> np.ndarray:
        if self.subj is not None and (self.subj > 0.5).mean() > 0.025:
            return blur(np.clip(self.subj, 0.0, 1.0), 1.0)
        if self.sky is not None and 0.08 < (self.sky > 0.5).mean() < 0.85:
            return blur(np.clip(1.0 - self.sky, 0.0, 1.0), 1.0)
        return np.zeros((H, W), F32)

    def setup(self):
        pass

    def render_frame(self, t: float, layers: dict) -> np.ndarray:
        """Pure-offline smooth renderer (zero stutter fallback)."""
        raise NotImplementedError

    def render_live_frame(self, t: float, live_rgb: np.ndarray, layers: dict) -> np.ndarray:
        """Apply razor-sharp mask cinema styling live on each living AI video frame."""
        return self.composite_styled_video(t, live_rgb, layers)

    def render_plate(self, stage: str = "start") -> np.ndarray:
        """Export clean text-free 1080x1440 visual plate for VidMuse I2V / First-Last-Frame."""
        empty = dict(back=None, g1=None, g2=None, g3=None)
        return self.render_frame(self.hero_t, empty)

    def composite_styled_video(self, t: float, live_rgb: np.ndarray, layers: dict) -> np.ndarray:
        """Composite razor-sharp Playwright vector typography smoothly over VidMuse styled-plate video."""
        rgb = readability_vignette(live_rgb, top_amt=0.32, bot_amt=0.44)
        if t >= 0.35:
            a1 = ease_out((t - 0.35) / 0.55)
            if layers.get("back") is not None:
                rgb = over_prem(rgb, layers["back"], a1 * 0.94)
            rgb = over_prem(rgb, layers.get("g1"), a1)
        if t >= 0.75:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - 0.75) / 0.55))
        if t >= 1.15:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - 1.15) / 0.55))
        return clamp01(rgb)

    def render_intro_frame(self, t: float, intro_dur: float, first_live_rgb: np.ndarray,
                           layers: dict, i2v_pipeline: str) -> np.ndarray:
        """Fallback offline Act 1+2 intro when only a single I2V segment is provided."""
        t_hold = intro_dur * 0.28
        t_morph = intro_dur * 0.76
        if t <= t_hold:
            return self.img.copy()
        k_build = ease_out((t - t_hold) / max(0.2, t_morph - t_hold))
        built = self.render_frame(0.55 + k_build * 2.85, layers)
        if t <= t_morph:
            return built
        target = (
            self.render_live_frame(t, first_live_rgb, layers)
            if i2v_pipeline == "live_bg"
            else self.composite_styled_video(t, first_live_rgb, layers)
        )
        km = ease_in_out((t - t_morph) / max(0.15, intro_dur - t_morph))
        return clamp01(built * (1.0 - km) + target * km)

    def render_act1_live_frame(self, t: float, act1_dur: float, live_rgb: np.ndarray,
                               layers: dict, i2v_pipeline: str) -> np.ndarray:
        """Chained Multi-Act Segment 1 ([K0->K1]): living original photo -> graphic layer build -> exact K1 handoff!"""
        t_hold = act1_dur * 0.20
        if t <= t_hold:
            return live_rgb.copy()
        target = (
            self.render_live_frame(t, live_rgb, layers)
            if i2v_pipeline == "live_bg"
            else self.composite_styled_video(t, live_rgb, layers)
        )
        k = ease_out((t - t_hold) / max(0.35, act1_dur * 0.55))
        return clamp01(live_rgb * (1.0 - k) + target * k)

    def render_step1_build_frame(self, t: float, step1_dur: float, layers: dict,
                                 first_seg1_rgb: np.ndarray) -> np.ndarray:
        """Step 1 (when act1_from=='styled'): Pure original photo -> 100% pixel-aligned original-photo poster -> exact match to Seg 1 Frame 0!"""
        t_hold = step1_dur * 0.24
        if t <= t_hold:
            return self.img.copy()
        k = ease_out((t - t_hold) / max(0.35, step1_dur * 0.58))
        built = self.render_frame(0.65 + k * 2.40, layers)
        t_m = step1_dur - 0.30
        if t > t_m:
            target = self.composite_styled_video(t, first_seg1_rgb, layers)
            km = ease_in_out((t - t_m) / 0.30)
            built = built * (1.0 - km) + target * km
        return clamp01(built)


class GeoSlice(MaskTreatment):
    """几何蒙太奇时空切片：同一空间的圆形+垂直+斜切多重气候时空，支持 live_bg 实时活体同步切片！"""
    name = "geo_slice"
    hero_t = 5.2

    def setup(self):
        img = self.img
        rng = np.random.default_rng(self.seed + 11)
        st = np.zeros((H, W), F32)
        for _ in range(90):
            cv2.circle(st, (int(rng.integers(0, W)), int(rng.integers(0, int(H * 0.55)))), int(rng.integers(1, 3)), 0.9, -1)
        self.stars = blur(st, 0.8)[..., None] * np.ones(3, F32)

        # Precomputed offline states
        self.s_base, self.climates = self._build_climates(img)

        cx = W * float(self.params.get("cx", 0.54))
        cy = H * float(self.params.get("cy", 0.45))
        cr = W * float(self.params.get("cr", 0.34))
        self.cx, self.cy, self.cr = cx, cy, cr
        d_c = np.sqrt((self.xx - cx) ** 2 + (self.yy - cy) ** 2)
        self.m_circle = smoothstep(cr + 2.0, cr - 2.0, d_c)
        self.l_circle = np.exp(-((d_c - cr) / 1.6) ** 2)

        x_v = W * 0.28
        self.m_left = smoothstep(x_v + 2.0, x_v - 2.0, self.xx)
        self.l_left = np.exp(-((self.xx - x_v) / 1.5) ** 2)

        diag_val = (self.xx / W) + (self.yy / H) * 0.72 - 0.86
        self.m_diag = smoothstep(-0.003, 0.003, diag_val)
        self.l_diag = np.exp(-(diag_val / 0.0022) ** 2)

        x_mid = W * 0.50
        self.l_mid = np.exp(-((self.xx - x_mid) / 1.3) ** 2)
        self.occ = self.occluder()

    def _build_climates(self, src: np.ndarray):
        s_base = color_grade(src, sat=0.35, contrast=1.08, exp=0.92, shadow_tint="#1a2634", hi_tint="#cad8e6", tint_amt=0.24)
        s_summer = color_grade(src, sat=1.45, contrast=1.15, exp=1.04, shadow_tint="#0c3a2c", hi_tint="#fff4c4", tint_amt=0.22)
        s_sunset = color_grade(src, sat=1.52, contrast=1.20, exp=0.96, shadow_tint="#4a0f18", hi_tint="#ff8236", tint_amt=0.50)
        s_winter = color_grade(src, sat=0.22, contrast=1.22, exp=0.98, shadow_tint="#10294a", hi_tint="#d8eeff", tint_amt=0.34)
        s_night = screen(
            color_grade(src, sat=0.82, contrast=1.28, exp=0.68, shadow_tint="#061038", hi_tint="#4888ff", tint_amt=0.56),
            self.stars,
        )
        return s_base, [s_sunset, s_summer, s_winter, s_night]

    def _blend_from(self, climates: list[np.ndarray], phase: float) -> np.ndarray:
        n = len(climates)
        p = phase % n
        i0 = int(math.floor(p)) % n
        i1 = (i0 + 1) % n
        f = smoothstep(0.15, 0.85, p - math.floor(p))
        return climates[i0] * (1.0 - f) + climates[i1] * f

    def _render_common(self, t: float, s_base: np.ndarray, climates: list[np.ndarray],
                       layers: dict, live: bool = False) -> np.ndarray:
        rgb = s_base.copy()
        # Slightly earlier silky-smooth reveal when live video is already moving from t=0!
        t0_c = 0.25 if live else 0.55
        t0_l = 0.60 if live else 1.05
        t0_d = 0.95 if live else 1.55
        t0_n = 1.30 if live else 2.05
        cycle = max(0.0, t - (1.8 if live else 2.8)) * 0.42

        if t >= t0_c:
            k1 = ease_out((t - t0_c) / 0.55)
            r_cur = self.cr * (0.35 + 0.65 * k1)
            d_c = np.sqrt((self.xx - self.cx) ** 2 + (self.yy - self.cy) ** 2)
            mc = smoothstep(r_cur + 2.0, r_cur - 2.0, d_c)
            lc = np.exp(-((d_c - r_cur) / 1.8) ** 2)
            rgb = over(rgb, self._blend_from(climates, 1.0 + cycle * 0.75), mc)
            rgb = over(rgb, np.ones(3, F32)[None, None], lc * 0.86)

        if t >= t0_l:
            k2 = ease_out((t - t0_l) / 0.50)
            wipe = smoothstep(k2 * 1.08, k2 * 1.08 - 0.08, self.yy / H)
            rgb = over(rgb, self._blend_from(climates, 0.0 + cycle * 1.05),
                       self.m_left * wipe * (1.0 - self.m_circle * 0.65))
            rgb = over(rgb, np.ones(3, F32)[None, None], self.l_left * wipe * 0.88)

        if t >= t0_d:
            k3 = ease_out((t - t0_d) / 0.55)
            wipe = smoothstep(k3 * 1.08, k3 * 1.08 - 0.08, (self.xx / W + self.yy / H) * 0.55)
            rgb = over(rgb, self._blend_from(climates, 2.0 + cycle * 1.20),
                       self.m_diag * wipe * (1.0 - self.m_circle))
            rgb = over(rgb, np.ones(3, F32)[None, None], self.l_diag * wipe * 0.85)
            rgb = over(rgb, np.ones(3, F32)[None, None], self.l_mid * wipe * 0.45)

        if t >= t0_n:
            k4 = ease_out((t - t0_n) / 0.55)
            m_tr = (1.0 - self.m_left) * (1.0 - self.m_diag) * (1.0 - self.m_circle)
            rgb = over(rgb, self._blend_from(climates, 3.0 + cycle * 0.90), m_tr * k4)

        rgb = readability_vignette(rgb, top_amt=0.40, bot_amt=0.50)

        t_ty = 1.15 if live else 2.25
        if t >= t_ty:
            a_b = ease_out((t - t_ty) / 0.48)
            if layers.get("back") is not None:
                if not live and (self.occ > 0.4).mean() > 0.04:
                    occ_m = 1.0 - self.occ[..., None] * 0.72
                    b_lay = layers["back"].copy()
                    b_lay[..., :3] *= occ_m
                    b_lay[..., 3:4] *= occ_m
                    rgb = over_prem(rgb, b_lay, a_b)
                else:
                    rgb = over_prem(rgb, layers["back"], a_b)
            rgb = over_prem(rgb, layers.get("g1"), a_b)
        if t >= t_ty + 0.35:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - (t_ty + 0.35)) / 0.48))
        if t >= t_ty + 0.70:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - (t_ty + 0.70)) / 0.48))

        return clamp01(rgb if live else (rgb + self.grain))

    def render_frame(self, t: float, layers: dict) -> np.ndarray:
        return self._render_common(t, self.s_base, self.climates, layers, live=False)

    def render_live_frame(self, t: float, live_rgb: np.ndarray, layers: dict) -> np.ndarray:
        s_base, climates = self._build_climates(live_rgb)
        rgb = self._render_common(t, s_base, climates, layers, live=True)
        if self.params.get("kinetic_ring", True) and t >= 0.45:
            kr = ease_out((t - 0.45) / 0.70)
            rgb = draw_kinetic_astrolabe(rgb, self.cx, self.cy, self.cr, t, self.col("secondary", "#6de8ff"), alpha=0.82 * kr)
        return clamp01(rgb)

    def composite_styled_video(self, t: float, live_rgb: np.ndarray, layers: dict) -> np.ndarray:
        """Bold surreal First-Last-Frame composite: preserves 100% of AI surreal world + optical portal lens + rotating astrolabe!"""
        rgb = live_rgb.copy()
        # Subtle tonal contrast outside the circular/diagonal portal so the surreal scene pops with magazine geometry!
        k_geo = ease_out(max(0.0, (t - 0.25) / 0.80))
        if k_geo > 0.01:
            cool_ext = color_grade(live_rgb, sat=0.72, contrast=1.14, exp=0.88, shadow_tint="#091628", hi_tint="#9ad4ff", tint_amt=0.22)
            warm_in = color_grade(live_rgb, sat=1.18, contrast=1.08, exp=1.04)
            r_cur = self.cr * (0.45 + 0.55 * k_geo)
            d_c = np.sqrt((self.xx - self.cx) ** 2 + (self.yy - self.cy) ** 2)
            mc = smoothstep(r_cur + 2.0, r_cur - 2.0, d_c)
            lc = np.exp(-((d_c - r_cur) / 1.8) ** 2)
            # Outer left & diagonal strips get sleek subtle contrast shift without hiding surreal objects
            ext_m = np.clip((1.0 - mc) * (self.m_left * 0.55 + (1.0 - self.m_diag) * 0.35), 0.0, 1.0) * k_geo
            rgb = over(rgb, cool_ext, ext_m)
            rgb = over(rgb, warm_in, mc * 0.45 * k_geo)
            # Crisp animated architectural hairlines
            wipe_l = smoothstep(k_geo * 1.12, k_geo * 1.12 - 0.10, self.yy / H)
            wipe_d = smoothstep(k_geo * 1.12, k_geo * 1.12 - 0.10, (self.xx / W + self.yy / H) * 0.55)
            lines = np.clip(lc * 0.85 + self.l_left * wipe_l * 0.65 + self.l_diag * wipe_d * 0.65, 0.0, 1.0)
            rgb = over(rgb, np.ones(3, F32)[None, None], lines * 0.82)
            if self.params.get("kinetic_ring", True):
                rgb = draw_kinetic_astrolabe(rgb, self.cx, self.cy, r_cur, t, self.col("accent", "#ff8a3a"), alpha=0.88 * k_geo)

        rgb = readability_vignette(rgb, top_amt=0.38, bot_amt=0.48)
        if t >= 0.40:
            a1 = ease_out((t - 0.40) / 0.52)
            rgb = over_prem(rgb, layers.get("back"), a1 * 0.96)
            rgb = over_prem(rgb, layers.get("g1"), a1)
        if t >= 0.80:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - 0.80) / 0.52))
        if t >= 1.20:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - 1.20) / 0.52))
        return clamp01(rgb)

    def render_intro_frame(self, t: float, intro_dur: float, first_live_rgb: np.ndarray,
                           layers: dict, i2v_pipeline: str) -> np.ndarray:
        """Act 1: Real photo -> Act 2: v1 Multi-climate geometric slices + astrolabe + typography build -> Act 3 I2V!"""
        t_hold = intro_dur * 0.25
        if t <= t_hold:
            return self.img.copy()

        # Act 2: Layer-by-layer v1 geometric climate slicing directly over the real photo!
        rgb = self.img.copy()
        k_cool = ease_out((t - t_hold) / 0.45)
        rgb = rgb * (1.0 - 0.42 * k_cool) + self.s_base * (0.42 * k_cool)

        t_c = t_hold
        t_l = t_hold + 0.28
        t_d = t_hold + 0.52
        t_n = t_hold + 0.72

        if t >= t_c:
            k1 = ease_out((t - t_c) / 0.50)
            r_cur = self.cr * (0.32 + 0.68 * k1)
            d_c = np.sqrt((self.xx - self.cx) ** 2 + (self.yy - self.cy) ** 2)
            mc = smoothstep(r_cur + 2.0, r_cur - 2.0, d_c)
            lc = np.exp(-((d_c - r_cur) / 1.8) ** 2)
            rgb = over(rgb, self.climates[1], mc * 0.88)
            rgb = over(rgb, np.ones(3, F32)[None, None], lc * 0.86)
            if self.params.get("kinetic_ring", True):
                rgb = draw_kinetic_astrolabe(rgb, self.cx, self.cy, r_cur, t, self.col("accent", "#ff8a3a"), alpha=0.88 * k1)

        if t >= t_l:
            k2 = ease_out((t - t_l) / 0.48)
            wipe = smoothstep(k2 * 1.10, k2 * 1.10 - 0.08, self.yy / H)
            rgb = over(rgb, self.climates[0], self.m_left * wipe * (1.0 - self.m_circle * 0.65) * 0.85)
            rgb = over(rgb, np.ones(3, F32)[None, None], self.l_left * wipe * 0.86)

        if t >= t_d:
            k3 = ease_out((t - t_d) / 0.50)
            wipe = smoothstep(k3 * 1.10, k3 * 1.10 - 0.08, (self.xx / W + self.yy / H) * 0.55)
            rgb = over(rgb, self.climates[2], self.m_diag * wipe * (1.0 - self.m_circle) * 0.78)
            rgb = over(rgb, np.ones(3, F32)[None, None], self.l_diag * wipe * 0.84)

        if t >= t_n:
            k4 = ease_out((t - t_n) / 0.48)
            m_tr = (1.0 - self.m_left) * (1.0 - self.m_diag) * (1.0 - self.m_circle)
            rgb = over(rgb, self.climates[3], m_tr * k4 * 0.75)

        rgb = readability_vignette(rgb, top_amt=0.38 * k_cool, bot_amt=0.48 * k_cool)

        t_ty = t_hold + 0.35
        if t >= t_ty:
            a1 = ease_out((t - t_ty) / 0.42)
            rgb = over_prem(rgb, layers.get("back"), a1 * 0.96)
            rgb = over_prem(rgb, layers.get("g1"), a1)
        if t >= t_ty + 0.30:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - (t_ty + 0.30)) / 0.42))
        if t >= t_ty + 0.58:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - (t_ty + 0.58)) / 0.42))

        # Seamless final handoff into Act 3 Frame 0 (pixel-identical at t == intro_dur!)
        t_morph = intro_dur - 0.62
        if t > t_morph:
            target = (
                self.render_live_frame(t, first_live_rgb, layers)
                if i2v_pipeline == "live_bg"
                else self.composite_styled_video(t, first_live_rgb, layers)
            )
            km = ease_in_out((t - t_morph) / 0.62)
            rgb = rgb * (1.0 - km) + target * km
        return clamp01(rgb)

    def render_act1_live_frame(self, t: float, act1_dur: float, live_rgb: np.ndarray,
                               layers: dict, i2v_pipeline: str) -> np.ndarray:
        """Chained Seg 1 on live harbor video: pure living harbor -> v1 multi-climate geometric slices + astrolabe -> Seg 2!"""
        t_hold = act1_dur * 0.18
        if t <= t_hold:
            return live_rgb.copy()

        # Live v1 climate grading on the real moving Seg 1 video!
        s_base, climates = self._build_climates(live_rgb)
        k_cool = ease_out((t - t_hold) / 0.55)
        rgb = live_rgb * (1.0 - 0.40 * k_cool) + s_base * (0.40 * k_cool)

        t_c = t_hold
        t_l = t_hold + 0.35
        t_d = t_hold + 0.68
        t_n = t_hold + 0.96

        if t >= t_c:
            k1 = ease_out((t - t_c) / 0.58)
            r_cur = self.cr * (0.32 + 0.68 * k1)
            d_c = np.sqrt((self.xx - self.cx) ** 2 + (self.yy - self.cy) ** 2)
            mc = smoothstep(r_cur + 2.0, r_cur - 2.0, d_c)
            lc = np.exp(-((d_c - r_cur) / 1.8) ** 2)
            rgb = over(rgb, climates[1], mc * 0.85)
            rgb = over(rgb, np.ones(3, F32)[None, None], lc * 0.86)
            if self.params.get("kinetic_ring", True):
                rgb = draw_kinetic_astrolabe(rgb, self.cx, self.cy, r_cur, t, self.col("accent", "#ff8a3a"), alpha=0.88 * k1)

        if t >= t_l:
            k2 = ease_out((t - t_l) / 0.55)
            wipe = smoothstep(k2 * 1.10, k2 * 1.10 - 0.08, self.yy / H)
            rgb = over(rgb, climates[0], self.m_left * wipe * (1.0 - self.m_circle * 0.65) * 0.82)
            rgb = over(rgb, np.ones(3, F32)[None, None], self.l_left * wipe * 0.86)

        if t >= t_d:
            k3 = ease_out((t - t_d) / 0.55)
            wipe = smoothstep(k3 * 1.10, k3 * 1.10 - 0.08, (self.xx / W + self.yy / H) * 0.55)
            rgb = over(rgb, climates[2], self.m_diag * wipe * (1.0 - self.m_circle) * 0.76)
            rgb = over(rgb, np.ones(3, F32)[None, None], self.l_diag * wipe * 0.84)

        if t >= t_n:
            k4 = ease_out((t - t_n) / 0.55)
            m_tr = (1.0 - self.m_left) * (1.0 - self.m_diag) * (1.0 - self.m_circle)
            rgb = over(rgb, climates[3], m_tr * k4 * 0.72)

        rgb = readability_vignette(rgb, top_amt=0.38 * k_cool, bot_amt=0.48 * k_cool)

        t_ty = t_hold + 0.45
        if t >= t_ty:
            a1 = ease_out((t - t_ty) / 0.48)
            rgb = over_prem(rgb, layers.get("back"), a1 * 0.96)
            rgb = over_prem(rgb, layers.get("g1"), a1)
        if t >= t_ty + 0.40:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - (t_ty + 0.40)) / 0.48))
        if t >= t_ty + 0.80:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - (t_ty + 0.80)) / 0.48))

        # Smoothly hand off heavy v1 climate overlays into sleek optical lens styling before Seg 2 cosmic invasion!
        t_rel = act1_dur - 0.85
        if t > t_rel and i2v_pipeline != "live_bg":
            target = self.composite_styled_video(t, live_rgb, layers)
            km = ease_in_out((t - t_rel) / 0.85)
            rgb = rgb * (1.0 - km) + target * km
        return clamp01(rgb)


class EclipseCut(MaskTreatment):
    """红月棱角·昼夜跃迁：暗夜苍穹中血红圆月在主体背后升起→跃迁金黄+暖窗聚光，完美适配首尾帧图生视频！"""
    name = "eclipse_cut"
    hero_t = 6.2

    def setup(self):
        img = self.img
        self.day = color_grade(img, sat=0.62, contrast=1.10, exp=0.98)
        self.night = color_grade(img, sat=0.28, contrast=1.30, exp=0.52, shadow_tint="#090c14", hi_tint="#445066", tint_amt=0.38)
        self.gold_lit = color_grade(img, sat=1.35, contrast=1.36, exp=1.04, shadow_tint="#1a1204", hi_tint="#ffe44d", tint_amt=0.52)
        self.occ = self.occluder()
        if (self.occ > 0.4).mean() < 0.08:
            self.occ = smoothstep(0.32, 0.44, self.yy / H) * smoothstep(0.75, 0.40, lum(img))
        self.edges = clean_edges(img, lo=50, hi=140, dilate=2)
        self.windows = extract_window_lights(img) * self.occ
        self.wire_order = np.clip((self.xx / W * 0.55 + self.yy / H * 0.45), 0.0, 1.0)
        self.sx = W * float(self.params.get("sun_x", 0.68))
        self.sy = H * float(self.params.get("sun_y", 0.30))
        self.sr = W * float(self.params.get("sun_r", 0.32))

    def _render_eclipse_base(self, k_dark: float, k_fg_night: float, k_sun: float, k_gold: float,
                             k_win: float, k_cone: float, t: float) -> np.ndarray:
        fg = self.day * (1.0 - k_fg_night) + self.night * k_fg_night
        sky_bg = self.day * (1.0 - k_dark) + hex2rgb("#0a0d14")[None, None] * k_dark
        rgb = sky_bg * (1.0 - self.occ[..., None]) + fg * self.occ[..., None]

        if k_sun > 0.01:
            sun_c = self.col("sun1", "#c4141c") * (1.0 - k_gold) + self.col("sun2", "#ffe61a") * k_gold
            cur_y = self.sy + (1.0 - k_sun) * H * 0.14
            d = np.sqrt((self.xx - self.sx) ** 2 + (self.yy - cur_y) ** 2)
            disk = smoothstep(self.sr + 2.0, self.sr - 2.0, d)
            halo = np.exp(-(d / (self.sr * 1.48)) ** 2) * (0.30 + 0.36 * k_gold)
            moon_tex = np.clip(0.94 + 0.06 * np.sin(d * 0.035) - 0.14 * (d / max(1.0, self.sr)) ** 2, 0.72, 1.02)
            behind = 1.0 - self.occ
            rgb = over(rgb, sun_c[None, None] * moon_tex[..., None], disk * behind)
            rgb = screen(rgb, sun_c[None, None] * (halo * behind)[..., None])

        if k_win > 0.01:
            tw = 0.85 + 0.15 * math.sin(t * 3.5)
            w_g = blur(self.windows, 3.5) * 0.75 + self.windows * 1.3
            rgb = screen(rgb, hex2rgb("#ffcc66")[None, None] * np.clip(w_g * k_win * tw * 0.85, 0, 1)[..., None])

        if k_cone > 0.01:
            dx = (self.xx - self.sx) / W
            dy = (self.yy - self.sy) / H
            ang_dist = np.abs(dx + dy * 0.65 - (-0.06 + 0.14 * math.sin(t * 1.1)))
            cone = smoothstep(0.28 * k_cone, 0.06, ang_dist) * smoothstep(0.0, 0.12, dy) * k_cone
            rgb = over(rgb, self.gold_lit, cone * self.occ * 0.70)
            rgb = screen(rgb, self.col("sun2", "#ffe61a")[None, None] * (cone * 0.24)[..., None])
        return rgb

    def render_plate(self, stage: str = "start") -> np.ndarray:
        """Clean text-free & wire-free Start (Blood Moon) / End (Golden Eclipse) plates for VidMuse First-Last-Frame!"""
        if stage == "end":
            return clamp01(self._render_eclipse_base(
                k_dark=1.0, k_fg_night=0.92, k_sun=1.0, k_gold=1.0, k_win=1.0, k_cone=0.92, t=6.5
            ))
        return clamp01(self._render_eclipse_base(
            k_dark=0.95, k_fg_night=0.52, k_sun=1.0, k_gold=0.0, k_win=0.35, k_cone=0.0, t=2.2
        ))

    def _overlay_vector_wire(self, rgb: np.ndarray, kwire: float) -> np.ndarray:
        if kwire <= 0.01:
            return rgb
        wire_c = self.col("wire", "#e8ff1a")
        pts = np.array([
            [0, int(H * 0.68)], [int(W * 0.38), int(H * 0.76)],
            [int(W * 0.38), int(H * 0.88)], [int(W * 0.68), int(H * 0.88)],
            [int(W * 0.68), int(H * 0.94)], [W, int(H * 0.94)],
        ], np.int32)
        zl = np.zeros((H, W), F32)
        n_seg = len(pts) - 1
        prog = kwire * n_seg
        for i in range(n_seg):
            seg_f = min(1.0, max(0.0, prog - i))
            if seg_f > 0.01:
                p0, p1 = pts[i], pts[i + 1]
                pe = (int(p0[0] + (p1[0] - p0[0]) * seg_f), int(p0[1] + (p1[1] - p0[1]) * seg_f))
                cv2.line(zl, tuple(p0), pe, 1.0, 3, cv2.LINE_AA)
        return screen(rgb, wire_c[None, None] * (blur(zl, 3.5) * 0.55 + zl * 0.85)[..., None])

    def composite_styled_video(self, t: float, live_rgb: np.ndarray, layers: dict) -> np.ndarray:
        rgb = live_rgb.copy()
        if self.params.get("vector_wire", True) and t >= 1.4:
            rgb = self._overlay_vector_wire(rgb, ease_out((t - 1.4) / 2.2))
        return super().composite_styled_video(t, rgb, layers)

    def render_frame(self, t: float, layers: dict) -> np.ndarray:
        k_dark = ease_out(max(0.0, (t - 0.55) / 0.75))
        k_fg_night = ease_out(max(0.0, (t - 1.95) / 1.30))
        k_sun = ease_out(max(0.0, (t - 0.85) / 0.85))
        k_gold = ease_out(max(0.0, (t - 4.80) / 1.65))
        k_win = ease_out(max(0.0, (t - 2.00) / 1.05))
        k_cone = ease_out(max(0.0, (t - 5.10) / 1.40))
        rgb = self._render_eclipse_base(k_dark, k_fg_night, k_sun, k_gold, k_win, k_cone, t)

        if t >= 3.00:
            kwire = ease_out((t - 3.00) / 1.90)
            wire_c = self.col("wire", "#e8ff1a")
            w_vis = smoothstep(kwire * 1.10, kwire * 1.10 - 0.12, self.wire_order)
            rgb = screen(rgb, wire_c[None, None] * (self.edges * w_vis * 0.65)[..., None])
            rgb = self._overlay_vector_wire(rgb, kwire)

        if t >= 1.45:
            a1 = ease_out((t - 1.45) / 0.45)
            rgb = over_prem(rgb, layers.get("back"), a1)
            rgb = over_prem(rgb, layers.get("g1"), a1)
        if t >= 1.95:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - 1.95) / 0.45))
        if t >= 2.45:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - 2.45) / 0.45))
        return clamp01(rgb + self.grain)


class NegFrame(MaskTreatment):
    """负片蒙版取景窗：外部化为红外赤红动态残影，中央弹出带 PS 锚点的高清真彩活体取景窗并支持主体破框。"""
    name = "neg_frame"
    hero_t = 5.4

    def setup(self):
        img = self.img
        self.clean, self.mono, self.crimson_ext = self._grade_pair(img)
        bx = self.params.get("portal_box")
        if bx:
            self.box = [int(bx[0] * W), int(bx[1] * H), int(bx[2] * W), int(bx[3] * H)]
        else:
            self.box = [int(W * 0.19), int(H * 0.21), int(W * 0.81), int(H * 0.77)]
        self.scan = (0.91 + 0.09 * np.sin(self.xx * 1.4))[..., None]

    def _grade_pair(self, src: np.ndarray):
        clean = color_grade(src, sat=1.18, contrast=1.12, exp=1.02)
        mono = color_grade(src, sat=0.06, contrast=1.32, exp=0.78)
        # Fast box horizontal motion blur (~10x faster than filter2D!)
        mb = cv2.blur(src, (29, 1))
        crimson = duotone(mb, "#140206", self.P.get("tint", "#d91c2c"), contrast=1.36)
        return clean, mono, crimson

    def _render_common(self, t: float, clean: np.ndarray, mono: np.ndarray, crimson: np.ndarray,
                       layers: dict, live: bool = False) -> np.ndarray:
        x0, y0, x1, y1 = self.box
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        crimson_ext = clamp01(crimson * self.scan)

        k_ext = ease_out(max(0.0, (t - (0.20 if live else 0.50)) / 0.65))
        rgb = mono * (1.0 - k_ext) + crimson_ext * k_ext

        t_open = 0.50 if live else 0.95
        if t >= t_open:
            kp = ease_out((t - t_open) / 0.65)
            drift_k = ease_out(max(0.0, (t - (t_open + 0.9)) / 1.2))
            dx_d = int(round(7.0 * math.sin(t * 0.95) * drift_k))
            dy_d = int(round(5.0 * math.cos(t * 0.78) * drift_k))
            hw = max(8, int((x1 - x0) * 0.5 * kp))
            hh = max(8, int((y1 - y0) * 0.5 * kp))
            px0, py0 = max(14, cx - hw + dx_d), max(14, cy - hh + dy_d)
            px1, py1 = min(W - 14, cx + hw + dx_d), min(H - 14, cy + hh + dy_d)

            portal_m = np.zeros((H, W), F32)
            cv2.rectangle(portal_m, (px0, py0), (px1, py1), 1.0, -1)
            rgb = over(rgb, np.zeros(3, F32)[None, None], blur(portal_m, 18.0) * 0.44)
            inside = clean
            if t > t_open + 1.6:
                sy = py0 + ((t - (t_open + 1.6)) * 125.0) % max(10, py1 - py0)
                bar = np.exp(-((self.yy - sy) / 28.0) ** 2) * 0.16
                inside = screen(inside, hex2rgb("#ff88a8")[None, None] * bar[..., None])
            rgb = over(rgb, inside, portal_m)
            rgb = draw_anchor_box(rgb, px0, py0, px1, py1, self.col("frame", "#ffffff"), thick=2, handle=6)

            # Bold v5.0 Frame-Breaking Breakout (ONLY bright elements physically crossing OUT of the PS box break through!)
            if live and self.params.get("breakout", True) and kp > 0.65:
                k_brk = ease_out((kp - 0.65) / 0.35)
                by0 = max(int(H * 0.18), py0 - int(H * 0.10))
                by1 = min(int(H * 0.86), py1 + int(H * 0.10))
                L_src = lum(clean)
                thr = float(self.params.get("breakout_lum", 0.66))
                cand = ((L_src > thr) & (self.yy >= by0) & (self.yy <= by1)).astype(np.uint8)
                k_cl = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
                cand = cv2.morphologyEx(cand, cv2.MORPH_CLOSE, k_cl)
                # Keep ONLY connected bright components that physically touch/cross the portal box interior!
                # (So spreading wings & spray burst out of the frame while separate outer subjects stay crimson noir!)
                n_cc, lab_cc = cv2.connectedComponents(cand)
                keep = np.zeros((H, W), np.uint8)
                touch_mask = (portal_m > 0.5)
                for cid in range(1, n_cc):
                    comp = (lab_cc == cid)
                    if np.any(comp & touch_mask):
                        keep[comp] = 1
                brk_m = smoothstep(thr - 0.04, min(0.95, thr + 0.14), L_src) * blur(keep.astype(F32), 1.5) * (1.0 - portal_m * 0.94) * k_brk
                if brk_m.max() > 0.05:
                    if self.params.get("neon_trail", True):
                        edge_brk = np.clip(blur(brk_m, 6.0) - brk_m * 0.85, 0.0, 1.0) * 3.0
                        neon_c = self.col("accent", "#ff2e44") * 0.60 + hex2rgb("#ffd24d") * 0.40
                        rgb = screen(rgb, neon_c[None, None] * edge_brk[..., None])
                    rgb = over(rgb, clean, np.clip(brk_m * 1.18, 0.0, 1.0))

        t_ty = 0.95 if live else 1.55
        if t >= t_ty:
            a1 = ease_out((t - t_ty) / 0.45)
            rgb = over_prem(rgb, layers.get("back"), a1 * 0.90)
            rgb = over_prem(rgb, layers.get("g1"), a1)
        if t >= t_ty + 0.40:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - (t_ty + 0.40)) / 0.45))
        if t >= t_ty + 0.80:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - (t_ty + 0.80)) / 0.45))

        return clamp01(rgb if live else (rgb + self.grain))

    def render_frame(self, t: float, layers: dict) -> np.ndarray:
        return self._render_common(t, self.clean, self.mono, self.crimson_ext, layers, live=False)

    def render_live_frame(self, t: float, live_rgb: np.ndarray, layers: dict) -> np.ndarray:
        clean, mono, crimson = self._grade_pair(live_rgb)
        return self._render_common(t, clean, mono, crimson, layers, live=True)

    def render_intro_frame(self, t: float, intro_dur: float, first_live_rgb: np.ndarray,
                           layers: dict, i2v_pipeline: str) -> np.ndarray:
        """Act 1: Real true-color photo -> Act 2: Crimson noir exterior + 8-handle PS box + typography -> Act 3 breakout!"""
        t_hold = intro_dur * 0.26
        if t <= t_hold:
            return self.img.copy()

        # Blend source pixels smoothly into first_live_rgb in the last 0.40s for zero color-shift seam
        k_src = ease_in_out(max(0.0, (t - (intro_dur - 0.42)) / 0.42))
        src = self.img * (1.0 - k_src) + first_live_rgb * k_src
        clean, _, crimson = self._grade_pair(src)
        crimson_ext = clamp01(crimson * self.scan)

        x0, y0, x1, y1 = self.box
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2

        k_ext = ease_out((t - t_hold) / 0.72)
        rgb = src * (1.0 - k_ext) + crimson_ext * k_ext

        t_open = t_hold + 0.14
        if t >= t_open:
            kp = ease_out((t - t_open) / 0.68)
            # Ramp drift smoothly to match `_render_common` at t == intro_dur!
            drift_k = ease_out(max(0.0, (t - (t_open + 0.75)) / 0.85))
            dx_d = int(round(7.0 * math.sin(t * 0.95) * drift_k))
            dy_d = int(round(5.0 * math.cos(t * 0.78) * drift_k))
            hw = max(8, int((x1 - x0) * 0.5 * kp))
            hh = max(8, int((y1 - y0) * 0.5 * kp))
            px0, py0 = max(14, cx - hw + dx_d), max(14, cy - hh + dy_d)
            px1, py1 = min(W - 14, cx + hw + dx_d), min(H - 14, cy + hh + dy_d)

            portal_m = np.zeros((H, W), F32)
            cv2.rectangle(portal_m, (px0, py0), (px1, py1), 1.0, -1)
            rgb = over(rgb, np.zeros(3, F32)[None, None], blur(portal_m, 18.0) * 0.44 * kp)
            rgb = over(rgb, clean, portal_m)
            rgb = draw_anchor_box(rgb, px0, py0, px1, py1, self.col("frame", "#ffffff"), thick=2, handle=6, alpha=0.92 * kp)

        t_ty = t_hold + 0.36
        if t >= t_ty:
            a1 = ease_out((t - t_ty) / 0.42)
            rgb = over_prem(rgb, layers.get("back"), a1 * 0.90)
            rgb = over_prem(rgb, layers.get("g1"), a1)
        if t >= t_ty + 0.32:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - (t_ty + 0.32)) / 0.42))
        if t >= t_ty + 0.62:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - (t_ty + 0.62)) / 0.42))

        # Final 0.28s exact match to Act 3 frame 0 (including scan-glint & drift lock!)
        t_m = intro_dur - 0.28
        if t > t_m:
            target = self.render_live_frame(t, first_live_rgb, layers)
            km = ease_in_out((t - t_m) / 0.28)
            rgb = rgb * (1.0 - km) + target * km
        return clamp01(rgb)

    def render_act1_live_frame(self, t: float, act1_dur: float, live_rgb: np.ndarray,
                               layers: dict, i2v_pipeline: str) -> np.ndarray:
        """Chained Seg 1 on live video: pure living true-color pond -> crimson noir + 8-handle PS box + typography!"""
        t_hold = act1_dur * 0.18
        if t <= t_hold:
            return live_rgb.copy()

        clean, _, crimson = self._grade_pair(live_rgb)
        crimson_ext = clamp01(crimson * self.scan)
        x0, y0, x1, y1 = self.box
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2

        k_ext = ease_out((t - t_hold) / 0.80)
        rgb = live_rgb * (1.0 - k_ext) + crimson_ext * k_ext

        t_open = t_hold + 0.18
        if t >= t_open:
            kp = ease_out((t - t_open) / 0.78)
            drift_k = ease_out(max(0.0, (t - (t_open + 0.90)) / 1.0))
            dx_d = int(round(7.0 * math.sin(t * 0.95) * drift_k))
            dy_d = int(round(5.0 * math.cos(t * 0.78) * drift_k))
            hw = max(8, int((x1 - x0) * 0.5 * kp))
            hh = max(8, int((y1 - y0) * 0.5 * kp))
            px0, py0 = max(14, cx - hw + dx_d), max(14, cy - hh + dy_d)
            px1, py1 = min(W - 14, cx + hw + dx_d), min(H - 14, cy + hh + dy_d)

            portal_m = np.zeros((H, W), F32)
            cv2.rectangle(portal_m, (px0, py0), (px1, py1), 1.0, -1)
            rgb = over(rgb, np.zeros(3, F32)[None, None], blur(portal_m, 18.0) * 0.44 * kp)
            rgb = over(rgb, clean, portal_m)
            rgb = draw_anchor_box(rgb, px0, py0, px1, py1, self.col("frame", "#ffffff"), thick=2, handle=6, alpha=0.92 * kp)

        t_ty = t_hold + 0.48
        if t >= t_ty:
            a1 = ease_out((t - t_ty) / 0.48)
            rgb = over_prem(rgb, layers.get("back"), a1 * 0.90)
            rgb = over_prem(rgb, layers.get("g1"), a1)
        if t >= t_ty + 0.42:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - (t_ty + 0.42)) / 0.48))
        if t >= t_ty + 0.84:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - (t_ty + 0.84)) / 0.48))

        # Match Seg 2 frame 0 exact styling seamlessly in last 0.35s
        t_m = act1_dur - 0.35
        if t > t_m:
            target = self.render_live_frame(t, live_rgb, layers)
            km = ease_in_out((t - t_m) / 0.35)
            rgb = rgb * (1.0 - km) + target * km
        return clamp01(rgb)


class WirePortal(MaskTreatment):
    """立体线框反差视窗：冷灰低饱和实拍中展开 3D 透视线框，框内点亮超现实活体彩界。"""
    name = "wire_portal"
    hero_t = 5.6

    def setup(self):
        img = self.img
        self.cold, self.vivid1, self.vivid2 = self._grade_trio(img)
        self.edges = clean_edges(img, lo=42, hi=120, dilate=2)
        self.front = np.array([
            [W * 0.16, H * 0.30], [W * 0.78, H * 0.24],
            [W * 0.84, H * 0.74], [W * 0.22, H * 0.80],
        ], F32)
        self.depth_vec = np.array([W * 0.075, -H * 0.055], F32)
        rng = np.random.default_rng(self.seed + 32)
        self.motes = dict(x=rng.uniform(W * 0.18, W * 0.84, 50), y0=rng.uniform(H * 0.24, H * 0.80, 50),
                          v=rng.uniform(16, 46, 50), r=rng.uniform(1.5, 3.6, 50), ph=rng.uniform(0, 6.28, 50))

    def _grade_trio(self, src: np.ndarray):
        cold = color_grade(src, sat=0.14, contrast=1.18, exp=0.80, shadow_tint="#101824", hi_tint="#d4dce6", tint_amt=0.25)
        v1 = color_grade(src, sat=1.70, contrast=1.22, exp=1.06, shadow_tint="#043c32", hi_tint="#5affb8", tint_amt=0.36)
        v2 = color_grade(src, sat=1.75, contrast=1.24, exp=1.05, shadow_tint="#3b0836", hi_tint="#ff64c4", tint_amt=0.38)
        return cold, v1, v2

    def _cube_poly(self, k: float, sway_x: float, sway_y: float):
        ctr = self.front.mean(0)
        f_pts = ctr + (self.front - ctr) * (0.28 + 0.72 * k) + np.array([sway_x, sway_y], F32)
        b_pts = f_pts + self.depth_vec * k
        return f_pts.astype(np.int32), b_pts.astype(np.int32)

    def _render_common(self, t: float, raw: np.ndarray, cold: np.ndarray, v1: np.ndarray, v2: np.ndarray,
                       edges: np.ndarray | None, layers: dict, live: bool = False) -> np.ndarray:
        k_cold = ease_out(min(1.0, t / (0.45 if live else 0.60)))
        rgb = raw * (1.0 - k_cold) + cold * k_cold

        t_w = 0.35 if live else 0.70
        t_p = 0.85 if live else 1.35
        if t >= t_w:
            kw = ease_out((t - t_w) / 0.65)
            sw_k = ease_out(max(0.0, (t - (t_w + 1.0)) / 1.5))
            fp, bp = self._cube_poly(kw, 9.0 * math.sin(t * 0.95) * sw_k, 6.0 * math.cos(t * 0.8) * sw_k)

            if t >= t_p:
                kp = ease_out((t - t_p) / 0.60)
                cm = 0.5 - 0.5 * math.cos(max(0.0, t - (t_p + 2.2)) * 1.15)
                vivid = v1 * (1.0 - cm) + v2 * cm
                glow_c = self.col("portal", "#18e89a") * (1.0 - cm) + self.col("portal2", "#ff3ea5") * cm

                hull = cv2.convexHull(np.vstack([fp, bp]))
                pm = np.zeros((H, W), F32)
                cv2.fillConvexPoly(pm, hull, 1.0, cv2.LINE_AA)
                wipe = smoothstep(kp * 1.15, kp * 1.15 - 0.16, (self.xx / W + self.yy / H) * 0.55)
                pm_w = pm * wipe
                rgb = screen(rgb, glow_c[None, None] * (blur(pm_w, 22.0) * 0.40)[..., None])
                rgb = over(rgb, vivid, pm_w)
                if edges is not None:
                    rgb = screen(rgb, glow_c[None, None] * (edges * pm_w * 0.36)[..., None])
                mt = self.motes
                pl = np.zeros((H, W), F32)
                for i in range(len(mt["x"])):
                    py = H * 0.24 + ((mt["y0"][i] - mt["v"][i] * t - H * 0.24) % (H * 0.56))
                    px = mt["x"][i] + 10 * math.sin(t * 1.2 + mt["ph"][i])
                    cv2.circle(pl, (int(px), int(py)), int(mt["r"][i]), 0.82, -1, cv2.LINE_AA)
                rgb = screen(rgb, glow_c[None, None] * (blur(pl, 1.2) * pm_w)[..., None])

            wl = np.zeros((H, W), F32)
            cv2.polylines(wl, [bp], True, 0.55, 2, cv2.LINE_AA)
            for i in range(4):
                cv2.line(wl, tuple(fp[i]), tuple(bp[i]), 0.72, 2, cv2.LINE_AA)
            cv2.polylines(wl, [fp], True, 1.0, 3, cv2.LINE_AA)
            for pt in np.vstack([fp, bp]):
                cv2.circle(wl, tuple(pt), 5, 1.0, -1, cv2.LINE_AA)
            rgb = screen(rgb, self.col("accent", "#42ff9e")[None, None] * (blur(wl, 5.0) * 0.50)[..., None])
            rgb = over(rgb, self.col("wire", "#ffffff")[None, None], wl * 0.94)

        t_ty = 1.15 if live else 2.00
        if t >= t_ty:
            a1 = ease_out((t - t_ty) / 0.45)
            rgb = over_prem(rgb, layers.get("back"), a1)
            rgb = over_prem(rgb, layers.get("g1"), a1)
        if t >= t_ty + 0.40:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - (t_ty + 0.40)) / 0.45))
        if t >= t_ty + 0.80:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - (t_ty + 0.80)) / 0.45))
        return clamp01(rgb if live else (rgb + self.grain))

    def render_frame(self, t: float, layers: dict) -> np.ndarray:
        return self._render_common(t, self.img, self.cold, self.vivid1, self.vivid2, self.edges, layers, live=False)

    def render_live_frame(self, t: float, live_rgb: np.ndarray, layers: dict) -> np.ndarray:
        cold, v1, v2 = self._grade_trio(live_rgb)
        return self._render_common(t, live_rgb, cold, v1, v2, None, layers, live=True)


class BeatAssemble(MaskTreatment):
    """律动拼装·双光舞台：暗场平滑滑入建筑分块活体视窗→双束聚光锥→暖灯/彩砖柔和逐格点亮。"""
    name = "beat_assemble"
    hero_t = 5.8

    def setup(self):
        img = self.img
        self.mono, self.warm, self.neon = self._grade_trio(img)
        self.edges = clean_edges(img, lo=48, hi=130, dilate=1)
        self.blocks = [
            (0.06, 0.12, 0.50, 0.40, -1),
            (0.50, 0.18, 0.94, 0.46, +1),
            (0.06, 0.40, 0.50, 0.68, -1),
            (0.50, 0.46, 0.94, 0.74, +1),
            (0.06, 0.68, 0.50, 0.92, -1),
            (0.50, 0.74, 0.94, 0.92, +1),
        ]

    def _grade_trio(self, src: np.ndarray):
        mono = color_grade(src, sat=0.14, contrast=1.22, exp=0.86)
        warm = color_grade(src, sat=1.52, contrast=1.20, exp=1.04, shadow_tint="#261204", hi_tint="#ff9838", tint_amt=0.44)
        neon = color_grade(src, sat=1.60, contrast=1.24, exp=1.02, shadow_tint="#042238", hi_tint="#2ef2ff", tint_amt=0.44)
        return mono, warm, neon

    def _render_common(self, t: float, mono: np.ndarray, warm: np.ndarray, neon: np.ndarray,
                       edges: np.ndarray | None, layers: dict, live: bool = False) -> np.ndarray:
        rgb = np.zeros((H, W, 3), F32) + hex2rgb("#06070a")[None, None]
        grid_lines = np.zeros((H, W), F32)

        step = 0.18 if live else 0.28
        c0 = 2.40 if live else 3.80
        for i, (bx0, by0, bx1, by1, side) in enumerate(self.blocks):
            tb = 0.12 + i * step
            if t < tb:
                continue
            kb = ease_out((t - tb) / 0.42)
            x0, y0, x1, y1 = int(bx0 * W), int(by0 * H), int(bx1 * W), int(by1 * H)
            dx = int(round(side * (1.0 - kb) * W * 0.24))
            tc = c0 + i * 0.28
            if t >= tc:
                kc = ease_out((t - tc) / 0.45)
                tile_col = warm if (i % 2 == 0) else neon
                src = mono * (1.0 - kc) + tile_col * kc
            else:
                src = mono
            sx0, sx1 = max(0, x0 + dx), min(W, x1 + dx)
            if sx1 > sx0:
                rx0, rx1 = sx0 - dx, sx1 - dx
                rgb[y0:y1, sx0:sx1] = src[y0:y1, rx0:rx1]
                cv2.rectangle(grid_lines, (sx0, y0), (sx1, y1), 1.0, 2, cv2.LINE_AA)

        t_cone = 1.40 if live else 2.25
        if t >= t_cone:
            ks = ease_out((t - t_cone) / 0.60)
            cone = np.zeros((H, W), F32)
            poly_l = np.array([[int(W * 0.45), int(H * 0.26)], [int(W * 0.48), int(H * 0.26)],
                               [int(W * (0.26 - 0.14 * ks)), int(H * 0.92)], [int(W * (0.14 - 0.08 * ks)), int(H * 0.92)]], np.int32)
            poly_r = np.array([[int(W * 0.52), int(H * 0.26)], [int(W * 0.55), int(H * 0.26)],
                               [int(W * (0.86 + 0.08 * ks)), int(H * 0.92)], [int(W * (0.74 + 0.14 * ks)), int(H * 0.92)]], np.int32)
            cv2.fillPoly(cone, [poly_l, poly_r], 1.0, cv2.LINE_AA)
            rgb = screen(rgb, np.ones(3, F32)[None, None] * (blur(cone, 6.0) * 0.26 * ks)[..., None])

        if edges is not None and t >= 4.8:
            kg = ease_out((t - 4.8) / 0.65)
            rgb = screen(rgb, self.col("accent", "#1ef2ff")[None, None] * (edges * 0.30 * kg)[..., None])
            rgb = over(rgb, np.ones(3, F32)[None, None], grid_lines * (0.60 * kg))
        else:
            rgb = over(rgb, np.ones(3, F32)[None, None], grid_lines * 0.38)

        t_ty = 1.25 if live else 2.00
        if t >= t_ty:
            a1 = ease_out((t - t_ty) / 0.45)
            rgb = over_prem(rgb, layers.get("back"), a1)
            rgb = over_prem(rgb, layers.get("g1"), a1)
        if t >= t_ty + 0.40:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - (t_ty + 0.40)) / 0.45))
        if t >= t_ty + 0.80:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - (t_ty + 0.80)) / 0.45))
        return clamp01(rgb if live else (rgb + self.grain))

    def render_frame(self, t: float, layers: dict) -> np.ndarray:
        return self._render_common(t, self.mono, self.warm, self.neon, self.edges, layers, live=False)

    def render_live_frame(self, t: float, live_rgb: np.ndarray, layers: dict) -> np.ndarray:
        mono, warm, neon = self._grade_trio(live_rgb)
        return self._render_common(t, mono, warm, neon, None, layers, live=True)


class PrismHalo(MaskTreatment):
    """炫彩光环·雕塑景深：暗调雕塑/人物大片 + 3D 炫彩流光圆环 + 实时动态景深压字！"""
    name = "prism_halo"
    hero_t = 5.6

    def setup(self):
        img = self.img
        self.occ = self.occluder()
        if (self.occ > 0.4).mean() < 0.03:
            d = np.sqrt(((self.xx - W * 0.5) / (W * 0.32)) ** 2 + ((self.yy - H * 0.54) / (H * 0.34)) ** 2)
            self.occ = smoothstep(1.05, 0.80, d)
        keep_col = bool(self.params.get("keep_subject_color", True))
        self.subj_img = color_grade(img, sat=1.22 if keep_col else 0.10, contrast=1.24, exp=1.02)
        bg_c = self.col("bg", "#090b10")
        d_rad = np.sqrt(((self.xx - W * 0.5) / W) ** 2 + ((self.yy - H * 0.48) / H) ** 2)
        self.studio_bg = clamp01(bg_c[None, None] * (1.45 - 0.85 * np.clip(d_rad, 0.0, 1.0))[..., None])

        ys, xs = np.where(self.occ > 0.5)
        if len(xs) > 50:
            self.rcx = float(np.median(xs))
            self.rcy = float(np.percentile(ys, 52))
            self.rrx = max(W * 0.28, min(W * 0.44, float(xs.max() - xs.min()) * 0.58))
        else:
            self.rcx, self.rcy, self.rrx = W * 0.50, H * 0.52, W * 0.38
        self.rry = self.rrx * 0.34
        self.tilt_deg = float(self.params.get("ring_tilt", 22.0))
        self.band_h = float(self.params.get("ring_height", 74.0))

        th = math.radians(self.tilt_deg)
        dx = self.xx - self.rcx
        dy = self.yy - self.rcy
        self.rx = dx * math.cos(th) + dy * math.sin(th)
        self.ry = -dx * math.sin(th) + dy * math.cos(th)

        rng = np.random.default_rng(self.seed + 45)
        self.motes = dict(x=rng.uniform(0, W, 60), y0=rng.uniform(0, H, 60),
                          v=rng.uniform(14, 36, 60), r=rng.uniform(1.0, 2.6, 60), ph=rng.uniform(0, 6.28, 60))

    def _iridescent_color(self, hue_01: np.ndarray) -> np.ndarray:
        h = (hue_01 % 1.0) * 6.0
        r = np.clip(np.abs(h - 3.0) - 1.0, 0.0, 1.0)
        g = np.clip(2.0 - np.abs(h - 2.0), 0.0, 1.0)
        b = np.clip(2.0 - np.abs(h - 4.0), 0.0, 1.0)
        col = np.stack([r, g, b], axis=-1).astype(F32)
        return clamp01(0.18 + 0.82 * col)

    def _ring_layer(self, t: float, k_open: float, front_half: bool) -> tuple[np.ndarray, np.ndarray]:
        rrx = self.rrx * (0.55 + 0.45 * k_open)
        rry = self.rry * (0.55 + 0.45 * k_open)
        u = np.clip(self.rx / max(1.0, rrx), -1.0, 1.0)
        inside_x = (np.abs(self.rx) <= rrx + 2.0).astype(F32)
        y_arc = rry * np.sqrt(np.clip(1.0 - u * u, 0.0, 1.0))
        y_center = y_arc if front_half else -y_arc
        bh = self.band_h * (0.45 + 0.55 * k_open) * (0.72 if not front_half else 1.0)
        dy_rib = self.ry - y_center
        m = inside_x * smoothstep(bh * 0.5 + 2.0, bh * 0.5 - 2.0, np.abs(dy_rib))
        edge_taper = smoothstep(1.0, 0.96, np.abs(u))
        m = m * edge_taper
        ang = np.arccos(u) / (2.0 * math.pi)
        hue = (ang if front_half else (1.0 - ang)) + t * 0.24 + float(self.P.get("ring_shift", 0.0))
        col = self._iridescent_color(hue)
        spec = np.exp(-((dy_rib / max(4.0, bh * 0.24)) ** 2)) * 0.42
        rim_line = np.exp(-((np.abs(dy_rib) - bh * 0.47) / 1.8) ** 2) * 0.85
        col = clamp01(col * (0.62 if not front_half else 1.0) + spec[..., None] + rim_line[..., None])
        return col, m

    def render_plate(self, stage: str = "start") -> np.ndarray:
        """Clean text-free dark-studio plate with glowing 3D iridescent ring wrapping subject for VidMuse I2V."""
        t = 5.6 if stage == "start" else 7.8
        bg = self.studio_bg.copy()
        rc_b, rm_b = self._ring_layer(t, 1.0, front_half=False)
        bg = screen(bg, rc_b * (blur(rm_b, 14.0) * 0.55)[..., None])
        bg = over(bg, rc_b, rm_b * 0.92)
        rgb = bg * (1.0 - self.occ[..., None]) + self.subj_img * self.occ[..., None]
        rc_f, rm_f = self._ring_layer(t, 1.0, front_half=True)
        rgb = over(rgb, np.zeros(3, F32)[None, None], blur(rm_f, 12.0) * 0.35 * self.occ)
        rgb = screen(rgb, rc_f * (blur(rm_f, 18.0) * 0.65)[..., None])
        rgb = over(rgb, rc_f, rm_f * 0.96)
        return clamp01(rgb)

    def composite_styled_video(self, t: float, live_rgb: np.ndarray, layers: dict) -> np.ndarray:
        """Live per-frame depth occlusion on dark studio AI video: moving hero stays IN FRONT OF giant `back` masthead!"""
        rgb = live_rgb.copy()
        # Estimate live moving foreground mask from dark-studio contrast (updates every frame as subject moves!)
        if layers.get("back") is not None and t >= 0.30:
            a_b = ease_out((t - 0.30) / 0.55)
            # Dark studio backdrop stays dark (<0.12), illuminated moving figure/crown/halo stays bright (>0.20)!
            peak = np.maximum(lum(live_rgb), live_rgb.max(axis=-1) * 0.88)
            live_fg = smoothstep(0.10, 0.21, peak)
            # Morphological close removes tiny dark speck holes inside bright crown/halo
            k_cl = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
            live_fg = cv2.morphologyEx(live_fg, cv2.MORPH_CLOSE, k_cl)
            zone_y = smoothstep(0.05, 0.08, self.yy / H)
            zone_x = smoothstep(0.06, 0.14, self.xx / W) * smoothstep(0.94, 0.86, self.xx / W)
            fg_m = blur(live_fg * zone_y * zone_x, 1.0)
            occ_vis = (1.0 - np.clip(fg_m, 0.0, 1.0) * 0.98)[..., None]
            b_lay = layers["back"].copy()
            b_lay[..., :3] *= occ_vis
            b_lay[..., 3:4] *= occ_vis
            rgb = over_prem(rgb, b_lay, a_b)

        rgb = readability_vignette(rgb, top_amt=0.18, bot_amt=0.38)
        if self.params.get("kinetic_ring", True) and t >= 0.40:
            kr = ease_out((t - 0.40) / 0.75)
            rgb = draw_kinetic_astrolabe(
                rgb, W * 0.50, H * 0.44, W * 0.40, t,
                self.col("accent", "#3cf0ff"), alpha=0.62 * kr,
            )
        if t >= 0.45:
            rgb = over_prem(rgb, layers.get("g1"), ease_out((t - 0.45) / 0.50))
        if t >= 0.85:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - 0.85) / 0.50))
        if t >= 1.25:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - 1.25) / 0.50))
        return clamp01(rgb)

    def render_intro_frame(self, t: float, intro_dur: float, first_live_rgb: np.ndarray,
                           layers: dict, i2v_pipeline: str) -> np.ndarray:
        """Act 1: Original 2D photo -> Act 2: Studio dark cutout + depth masthead + astrolabe + 2D->3D morph -> Act 3!"""
        t_hold = intro_dur * 0.26
        if t <= t_hold:
            return self.img.copy()

        # Smooth obsidian studio cutout behind the original subject silhouette
        k_bg = ease_out((t - t_hold) / 0.65)
        bg = self.img * (1.0 - k_bg) + self.studio_bg * k_bg

        t_back = t_hold + 0.20
        if t >= t_back:
            bg = over_prem(bg, layers.get("back"), ease_out((t - t_back) / 0.45))

        subj_c = self.img * (1.0 - k_bg) + self.subj_img * k_bg
        rgb = bg * (1.0 - self.occ[..., None]) + subj_c * self.occ[..., None]
        rgb = readability_vignette(rgb, top_amt=0.18 * k_bg, bot_amt=0.38 * k_bg)

        if self.params.get("kinetic_ring", True) and t >= t_hold + 0.30:
            kr = ease_out((t - (t_hold + 0.30)) / 0.60)
            rgb = draw_kinetic_astrolabe(rgb, W * 0.50, H * 0.44, W * 0.40, t,
                                         self.col("accent", "#3cf0ff"), alpha=0.62 * kr)

        if t >= t_hold + 0.30:
            rgb = over_prem(rgb, layers.get("g1"), ease_out((t - (t_hold + 0.30)) / 0.42))
        if t >= t_hold + 0.62:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - (t_hold + 0.62)) / 0.42))
        if t >= t_hold + 0.92:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - (t_hold + 0.92)) / 0.42))

        # Smooth 2D poster -> 3D living sculptural deity elevation morph into Act 3 Frame 0!
        t_morph = intro_dur - 0.72
        if t > t_morph:
            target = self.composite_styled_video(t, first_live_rgb, layers)
            km = ease_in_out((t - t_morph) / 0.72)
            rgb = rgb * (1.0 - km) + target * km
        return clamp01(rgb)

    def render_act1_live_frame(self, t: float, act1_dur: float, live_rgb: np.ndarray,
                               layers: dict, i2v_pipeline: str) -> np.ndarray:
        """Chained Seg 1 ([K0 2D photo -> K1 3D dark studio]): ZERO alpha ghosting! Let Seedance sculpt 2D->3D physically,
        then bring in depth-occluded masthead + rotating astrolabe + typography smoothly as the dark studio emerges!"""
        rgb = live_rgb.copy()
        # Wait for Seedance to begin dissolving the original backdrop into obsidian noir before bringing in masthead!
        t_back = act1_dur * 0.38
        if layers.get("back") is not None and t >= t_back:
            a_b = ease_out((t - t_back) / 0.75)
            peak = np.maximum(lum(live_rgb), live_rgb.max(axis=-1) * 0.88)
            live_fg = smoothstep(0.10, 0.21, peak)
            k_cl = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
            live_fg = cv2.morphologyEx(live_fg, cv2.MORPH_CLOSE, k_cl)
            zone_y = smoothstep(0.05, 0.08, self.yy / H)
            zone_x = smoothstep(0.06, 0.14, self.xx / W) * smoothstep(0.94, 0.86, self.xx / W)
            fg_m = blur(live_fg * zone_y * zone_x, 1.0)
            occ_vis = (1.0 - np.clip(fg_m, 0.0, 1.0) * 0.98)[..., None]
            b_lay = layers["back"].copy()
            b_lay[..., :3] *= occ_vis
            b_lay[..., 3:4] *= occ_vis
            rgb = over_prem(rgb, b_lay, a_b)

        k_vig = ease_out(max(0.0, (t - t_back) / 0.75))
        rgb = readability_vignette(rgb, top_amt=0.18 * k_vig, bot_amt=0.38 * k_vig)
        if self.params.get("kinetic_ring", True) and t >= t_back + 0.15:
            kr = ease_out((t - (t_back + 0.15)) / 0.80)
            rgb = draw_kinetic_astrolabe(rgb, W * 0.50, H * 0.44, W * 0.40, t,
                                         self.col("accent", "#3cf0ff"), alpha=0.62 * kr)
        if t >= t_back + 0.15:
            rgb = over_prem(rgb, layers.get("g1"), ease_out((t - (t_back + 0.15)) / 0.55))
        if t >= t_back + 0.65:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - (t_back + 0.65)) / 0.55))
        if t >= t_back + 1.15:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - (t_back + 1.15)) / 0.55))
        return clamp01(rgb)

    def render_step1_build_frame(self, t: float, step1_dur: float, layers: dict,
                                 first_seg1_rgb: np.ndarray) -> np.ndarray:
        """Step 1 (act1_from=='styled'): Preserves the exact original-photo -> dark-studio + chromatic-halo poster build
        so viewers clearly absorb the original-photo poster FIRST before Seedance sculpts it into 3D!"""
        t_hold = step1_dur * 0.23
        if t <= t_hold:
            return self.img.copy()

        # 100% pixel-aligned cutout of the original photo against dark studio
        k_bg = ease_out((t - t_hold) / 0.65)
        bg = self.img * (1.0 - k_bg) + self.studio_bg * k_bg

        if t >= t_hold + 0.18:
            bg = over_prem(bg, layers.get("back"), ease_out((t - (t_hold + 0.18)) / 0.48))

        # Flowing 3D chromatic ring eases right onto render_plate("start")'s exact phase (t_ring=5.6) at t == step1_dur!
        k_ring = ease_out(max(0.0, (t - (t_hold + 0.32)) / 0.85))
        t_ring = 5.6 - max(0.0, (step1_dur - 0.35) - t) * 0.55
        if k_ring > 0.01:
            rc_b, rm_b = self._ring_layer(t_ring, k_ring, front_half=False)
            bg = screen(bg, rc_b * (blur(rm_b, 14.0) * 0.55)[..., None])
            bg = over(bg, rc_b, rm_b * 0.92)

        subj_c = self.img * (1.0 - k_bg) + self.subj_img * k_bg
        rgb = bg * (1.0 - self.occ[..., None]) + subj_c * self.occ[..., None]

        if k_ring > 0.01:
            rc_f, rm_f = self._ring_layer(t_ring, k_ring, front_half=True)
            rgb = over(rgb, np.zeros(3, F32)[None, None], blur(rm_f, 12.0) * 0.35 * self.occ)
            rgb = screen(rgb, rc_f * (blur(rm_f, 18.0) * 0.65)[..., None])
            rgb = over(rgb, rc_f, rm_f * 0.96)

        rgb = readability_vignette(rgb, top_amt=0.18 * k_bg, bot_amt=0.38 * k_bg)
        if self.params.get("kinetic_ring", True) and t >= t_hold + 0.35:
            kr = ease_out((t - (t_hold + 0.35)) / 0.65)
            rgb = draw_kinetic_astrolabe(rgb, W * 0.50, H * 0.44, W * 0.40, t,
                                         self.col("accent", "#3cf0ff"), alpha=0.62 * kr)
        if t >= t_hold + 0.30:
            rgb = over_prem(rgb, layers.get("g1"), ease_out((t - (t_hold + 0.30)) / 0.45))
        if t >= t_hold + 0.65:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - (t_hold + 0.65)) / 0.45))
        if t >= t_hold + 1.00:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - (t_hold + 1.00)) / 0.45))

        # Final 0.28s gentle pixel-aligned lock into Seg 1 Frame 0 (exact same original dark-studio plate!)
        t_m = step1_dur - 0.28
        if t > t_m:
            target = self.composite_styled_video(t, first_seg1_rgb, layers)
            km = ease_in_out((t - t_m) / 0.28)
            rgb = rgb * (1.0 - km) + target * km
        return clamp01(rgb)

    def render_frame(self, t: float, layers: dict) -> np.ndarray:
        k_bg = ease_out(max(0.0, (t - 0.50) / 0.60))
        bg = self.img * (1.0 - k_bg) + self.studio_bg * k_bg

        if t >= 0.90:
            bg = over_prem(bg, layers.get("back"), ease_out((t - 0.90) / 0.45))

        k_ring = ease_out(max(0.0, (t - 1.50) / 0.80))
        if k_ring > 0.01:
            rc_b, rm_b = self._ring_layer(t, k_ring, front_half=False)
            bg = screen(bg, rc_b * (blur(rm_b, 14.0) * 0.55)[..., None])
            bg = over(bg, rc_b, rm_b * 0.92)

        subj_c = self.img * (1.0 - k_bg) + self.subj_img * k_bg
        rgb = bg * (1.0 - self.occ[..., None]) + subj_c * self.occ[..., None]

        if k_ring > 0.01:
            rc_f, rm_f = self._ring_layer(t, k_ring, front_half=True)
            rgb = over(rgb, np.zeros(3, F32)[None, None], blur(rm_f, 12.0) * 0.35 * self.occ)
            rgb = screen(rgb, rc_f * (blur(rm_f, 18.0) * 0.65)[..., None])
            rgb = over(rgb, rc_f, rm_f * 0.96)

        if t >= 1.25:
            rgb = over_prem(rgb, layers.get("g1"), ease_out((t - 1.25) / 0.45))
        if t >= 2.00:
            rgb = over_prem(rgb, layers.get("g2"), ease_out((t - 2.00) / 0.45))
        if t >= 2.55:
            rgb = over_prem(rgb, layers.get("g3"), ease_out((t - 2.55) / 0.45))

        if t >= 1.60:
            ma = ease_out((t - 1.60) / 0.80)
            mt = self.motes
            pl = np.zeros((H, W), F32)
            for i in range(len(mt["x"])):
                py = (mt["y0"][i] - mt["v"][i] * t) % H
                px = mt["x"][i] + 12 * math.sin(t * 0.9 + mt["ph"][i])
                cv2.circle(pl, (int(px), int(py)), int(mt["r"][i]), 0.72 * ma, -1, cv2.LINE_AA)
            rgb = screen(rgb, self.col("accent", "#3cf0ff")[None, None] * blur(pl, 1.0)[..., None])

        return clamp01(rgb + self.grain)


MASK_TREATMENTS = dict(
    geo_slice=GeoSlice,
    eclipse_cut=EclipseCut,
    neg_frame=NegFrame,
    wire_portal=WirePortal,
    beat_assemble=BeatAssemble,
    prism_halo=PrismHalo,
)


def resolve_mask_palette(treatment: str, palette) -> dict:
    pdef = MASK_DEFAULTS[treatment]["palette"]
    base = dict(MASK_PRESETS.get(pdef, {}))
    if isinstance(palette, str) and palette in MASK_PRESETS:
        base.update(MASK_PRESETS[palette])
    elif isinstance(palette, dict):
        if palette.get("preset") in MASK_PRESETS:
            base.update(MASK_PRESETS[palette["preset"]])
        base.update({k: v for k, v in palette.items() if k != "preset"})
    return base


def preview_sheet(img: np.ndarray, subj: np.ndarray | None, sky: np.ndarray | None, out_jpg: Path) -> Path:
    """Render a 4x2 contact sheet (photo, mask, + 6 mask_cinema treatments at hero frame)."""
    tiles = []
    orig = cv2.resize(cv2.cvtColor(np.uint8(img * 255), cv2.COLOR_RGB2BGR), (270, 360))
    cv2.rectangle(orig, (0, 0), (270, 28), (0, 0, 0), -1)
    cv2.putText(orig, "photo (full-bleed)", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255, 255, 255), 1, cv2.LINE_AA)
    tiles.append(orig)

    mk = img * 0.45
    if sky is not None:
        mk = over(mk, np.array([0.2, 0.55, 1.0], F32), sky[..., None] * 0.45)
    if subj is not None:
        mk = over(mk, np.array([1.0, 0.25, 0.2], F32), subj[..., None] * 0.72)
    mk_u = cv2.resize(cv2.cvtColor(np.uint8(np.clip(mk, 0, 1) * 255), cv2.COLOR_RGB2BGR), (270, 360))
    cv2.rectangle(mk_u, (0, 0), (270, 28), (0, 0, 0), -1)
    cv2.putText(mk_u, "red=subject blue=sky", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1, cv2.LINE_AA)
    tiles.append(mk_u)

    empty_layers = dict(back=None, g1=None, g2=None, g3=None)
    for name, cls in MASK_TREATMENTS.items():
        pal = resolve_mask_palette(name, "auto")
        tr = cls(img, subj, sky, pal, {}, seed=7, dur=8.0)
        fr = tr.render_frame(tr.hero_t, empty_layers)
        t_u = cv2.resize(cv2.cvtColor(np.uint8(np.clip(fr, 0, 1) * 255), cv2.COLOR_RGB2BGR), (270, 360), interpolation=cv2.INTER_AREA)
        cv2.rectangle(t_u, (0, 0), (270, 28), (0, 0, 0), -1)
        cv2.putText(t_u, name, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255, 230, 60), 2, cv2.LINE_AA)
        tiles.append(t_u)

    r1 = np.concatenate(tiles[:4], 1)
    r2 = np.concatenate(tiles[4:8], 1)
    sheet = np.concatenate([r1, r2], 0)
    cv2.imwrite(str(out_jpg), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return out_jpg


def _save_png(path: Path, rgb_f32: np.ndarray) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    u8 = np.uint8(np.clip(rgb_f32, 0.0, 1.0) * 255.0 + 0.5)
    cv2.imwrite(str(path), cv2.cvtColor(u8, cv2.COLOR_RGB2BGR))
    return path


def _fit_frame_1080x1440(bgr: np.ndarray) -> np.ndarray:
    """Resize/crop any incoming VidMuse frame cleanly to 1080x1440 RGB float32 with zero distortion."""
    sh, sw = bgr.shape[:2]
    if sw == W and sh == H:
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        return rgb.astype(F32) / 255.0
    s = max(W / sw, H / sh)
    nw, nh = max(W, int(math.ceil(sw * s))), max(H, int(math.ceil(sh * s)))
    interp = cv2.INTER_AREA if s < 1.0 else cv2.INTER_CUBIC
    r = cv2.resize(bgr, (nw, nh), interpolation=interp)
    ox, oy = (nw - W) // 2, (nh - H) // 2
    crop = r[oy:oy + H, ox:ox + W]
    return cv2.cvtColor(crop, cv2.COLOR_BGR2RGB).astype(F32) / 255.0


def _resolve_i2v_video(spec: dict, base_dir: Path, work_dir: Path, tr: MaskTreatment,
                       img: np.ndarray) -> tuple[list[Path], str, list[str]]:
    """Resolve 1 or 2 chained living source videos (`[K0->K1]`, `[K1->K2]`) via `source_video` or VidMuse CLI.

    Returns (video_paths_list, pipeline_mode, exported_plate_paths).
    """
    tr_name = tr.name
    default_pipe = MASK_DEFAULTS[tr_name]["i2v_pipeline"]
    i2v_cfg = spec.get("i2v")
    if isinstance(i2v_cfg, bool):
        i2v_cfg = {"enabled": i2v_cfg}
    i2v_cfg = i2v_cfg or {}

    pipeline = i2v_cfg.get("pipeline", "auto")
    if pipeline == "auto":
        pipeline = default_pipe

    if spec.get("source_video"):
        svs = spec["source_video"] if isinstance(spec["source_video"], list) else [spec["source_video"]]
        resolved = []
        for s in svs:
            p = (base_dir / s).expanduser().resolve()
            if not p.exists():
                raise FileNotFoundError(f"source_video not found: {p}")
            resolved.append(p)
        return resolved, pipeline, []

    if not i2v_cfg.get("enabled", False):
        return [], "offline", []

    keyframes = i2v_cfg.get("keyframes", "single")
    plates_dir = work_dir / "plates"
    plates: list[Path] = []

    re_start = i2v_cfg.get("reimagine_start")
    re_end = i2v_cfg.get("reimagine_end")
    re_model = str(i2v_cfg.get("reimagine_model", vidmuse_i2v.DEFAULT_IMAGE_MODEL))
    re_res = str(i2v_cfg.get("reimagine_resolution", "1080p"))
    force = bool(i2v_cfg.get("force", False))

    raw_plate = _save_png(plates_dir / f"{tr_name}_raw_plate.png", img)

    if re_start or re_end:
        re_cache = work_dir / "reimagine_cache"
        if re_start:
            base_in = raw_plate if i2v_cfg.get("reimagine_from", "raw") == "raw" else _save_png(
                plates_dir / f"{tr_name}_styled_base.png", tr.render_plate("start")
            )
            start_p = vidmuse_i2v.edit_image(
                [base_in], str(re_start), re_cache,
                model=re_model, resolution=re_res, aspect_ratio="3:4", force=force,
            )
        else:
            start_p = raw_plate if i2v_cfg.get("reimagine_from", "raw") == "raw" else _save_png(
                plates_dir / f"{tr_name}_start_plate.png", tr.render_plate("start")
            )
        plates.append(start_p)
        if re_end:
            end_p = vidmuse_i2v.edit_image(
                [start_p], str(re_end), re_cache,
                model=re_model, resolution=re_res, aspect_ratio="3:4", force=force,
            )
            plates.append(end_p)
            keyframes = "first_last"
    elif pipeline == "live_bg":
        plates.append(raw_plate)
    else:
        plates.append(_save_png(plates_dir / f"{tr_name}_start_plate.png", tr.render_plate("start")))
        if keyframes == "first_last":
            plates.append(_save_png(plates_dir / f"{tr_name}_end_plate.png", tr.render_plate("end")))

    model = i2v_cfg.get("model", vidmuse_i2v.DEFAULT_VIDEO_MODEL)
    duration = int(i2v_cfg.get("duration", spec.get("duration", 5)))
    resolution = str(i2v_cfg.get("resolution", "720p"))
    aspect_ratio = str(i2v_cfg.get("aspect_ratio", "3:4"))
    prompt = str(i2v_cfg.get("prompt") or vidmuse_i2v.default_motion_prompt(tr_name, pipeline, keyframes))

    videos: list[Path] = []
    exported_plates: list[str] = []

    # Chained Multi-Act Segment 1 ([K0=raw_plate -> K1=plates[0]]) via Seedance First-Last-Frame!
    # Eliminates 2D alpha crossfade ghosting: End(Seg 1) == K1 == Start(Seg 2)!
    act1_prompt = i2v_cfg.get("act1_prompt")
    if act1_prompt:
        act1_dur = int(i2v_cfg.get("act1_duration", 4))
        act1_from = str(i2v_cfg.get("act1_from", "raw"))
        if act1_from == "styled":
            act1_start = _save_png(plates_dir / f"{tr_name}_step1_poster_plate.png", tr.render_plate("start"))
        else:
            act1_start = raw_plate
        seg1_plates = [act1_start, plates[0]]
        seg1_mp4 = vidmuse_i2v.generate_i2v(
            seg1_plates,
            str(act1_prompt),
            work_dir / "i2v_cache",
            model=model,
            duration=act1_dur,
            resolution=resolution,
            aspect_ratio=aspect_ratio,
            generate_audio=bool(i2v_cfg.get("generate_audio", False)),
            force=force,
        )
        videos.append(seg1_mp4)
        exported_plates.append(str(act1_start))

    seg2_mp4 = vidmuse_i2v.generate_i2v(
        plates,
        prompt,
        work_dir / "i2v_cache",
        model=model,
        duration=duration,
        resolution=resolution,
        aspect_ratio=aspect_ratio,
        generate_audio=bool(i2v_cfg.get("generate_audio", False)),
        force=force,
    )
    videos.append(seg2_mp4)
    for p in plates:
        s = str(p)
        if s not in exported_plates:
            exported_plates.append(s)
    return videos, pipeline, exported_plates


def render_mask_spec(spec: dict, base_dir: Path, img_card: np.ndarray, subj_card: np.ndarray | None,
                     sky_card: np.ndarray | None, out: Path, fast: bool = False, still_only: bool = False,
                     subject_source: str = "auto", work_dir: Path | None = None) -> dict:
    """Render a full-bleed 1080x1440 Mask Vision dynamic poster (VidMuse I2V hybrid OR silky offline)."""
    t0 = time.time()
    work_dir = work_dir or (out.parent / f"{out.stem}_work")
    img = cv2.resize(img_card, (W, H), interpolation=cv2.INTER_CUBIC)
    subj = cv2.resize(subj_card, (W, H), interpolation=cv2.INTER_LINEAR) if subj_card is not None else None
    sky = cv2.resize(sky_card, (W, H), interpolation=cv2.INTER_LINEAR) if sky_card is not None else None

    tr_name = spec["treatment"]
    layout = spec.get("layout") or MASK_DEFAULTS[tr_name]["layout"]
    pal = resolve_mask_palette(tr_name, spec.get("palette", "auto"))
    if spec.get("ink"):
        pal["ink"] = spec["ink"]
    dur = float(spec.get("duration", 8.0))
    fps = int(spec.get("fps", 30 if not fast else 15))
    seed = int(spec.get("seed", 7))
    params = spec.get("params", {})

    layers = render_mask_type(layout, spec.get("text"), pal, scale=1 if fast else 2)
    tr = MASK_TREATMENTS[tr_name](img, subj, sky, pal, params, seed=seed, dur=dur)

    still = out.with_suffix(".still.jpg")
    cardp = out.with_suffix(".card.png")
    if still_only:
        hero = np.uint8(tr.render_frame(tr.hero_t, layers) * 255 + 0.5)
        bgr = cv2.cvtColor(hero, cv2.COLOR_RGB2BGR)
        cv2.imwrite(str(still), bgr, [cv2.IMWRITE_JPEG_QUALITY, 94])
        cv2.imwrite(str(cardp), bgr)
        return dict(mode="mask", still=str(still), card=str(cardp), treatment=tr_name, layout=layout,
                    palette=pal, seconds=round(time.time() - t0, 1), subject_source=subject_source)

    # Check if VidMuse I2V / living source_video is enabled!
    src_videos, i2v_pipeline, plates = _resolve_i2v_video(spec, base_dir, work_dir, tr, img)

    if src_videos:
        return _render_from_living_video(
            spec, base_dir, tr, layers, src_videos, i2v_pipeline, plates,
            out, still, cardp, pal, layout, fast, subject_source, t0,
        )

    # Silky-smooth offline renderer (zero stutter fallback)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(fps), "-i", "-"]
    audio = spec.get("audio")
    if audio:
        cmd += ["-i", str((base_dir / audio).expanduser()), "-shortest", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast" if fast else "medium", "-crf", "17",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(round(dur * fps))
    sheet_ts = [0.25, 0.95, 1.75, 2.65, 3.65, 4.75, 6.00, dur - 1.0 / fps]
    sheet_idx = {min(n - 1, int(round(s * fps))) for s in sheet_ts}
    hero_i = min(n - 1, int(round(tr.hero_t * fps)))
    thumbs, hero = [], None
    try:
        for i in range(n):
            fr = tr.render_frame(i / fps, layers)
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

    bgr_h = cv2.cvtColor(hero, cv2.COLOR_RGB2BGR)
    cv2.imwrite(str(still), bgr_h, [cv2.IMWRITE_JPEG_QUALITY, 94])
    cv2.imwrite(str(cardp), bgr_h)
    sheet = out.with_suffix(".frames.jpg")
    cv2.imwrite(str(sheet), cv2.cvtColor(np.concatenate(thumbs, 1), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return dict(mode="mask", pipeline="offline", video=str(out), still=str(still), card=str(cardp),
                frames=str(sheet), treatment=tr_name, layout=layout, palette=pal, duration=dur, fps=fps,
                seconds=round(time.time() - t0, 1), subject_source=subject_source)


def _render_from_living_video(
    spec: dict, base_dir: Path, tr: MaskTreatment, layers: dict, src_videos: list[Path], i2v_pipeline: str,
    plates: list[str], out: Path, still: Path, cardp: Path, pal: dict, layout: str,
    fast: bool, subject_source: str, t0: float,
) -> dict:
    """Render 1:1 native-FPS living poster — supports seamless chained Multi-Act I2V (`[K0->K1]` + `[K1->K2]`, ZERO ghosting!)
    or single-segment I2V with optional smooth intro build."""
    chained = len(src_videos) >= 2
    main_vid = src_videos[-1]
    cap_main = cv2.VideoCapture(str(main_vid))
    if not cap_main.isOpened():
        raise RuntimeError(f"failed to open living source video: {main_vid}")
    native_fps = float(cap_main.get(cv2.CAP_PROP_FPS) or 24.0)
    if native_fps < 10.0 or native_fps > 60.0:
        native_fps = 24.0
    total_main = int(cap_main.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

    i2v_cfg = spec.get("i2v") if isinstance(spec.get("i2v"), dict) else {}
    act1_from = str(i2v_cfg.get("act1_from", "raw"))
    cap_act1 = None
    total_act1 = 0
    step1_dur = 0.0
    n_step1 = 0
    first_seg1_rgb = None
    if chained:
        cap_act1 = cv2.VideoCapture(str(src_videos[0]))
        if not cap_act1.isOpened():
            cap_main.release()
            raise RuntimeError(f"failed to open Act-1 video: {src_videos[0]}")
        total_act1 = int(cap_act1.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        # Drop the single duplicate boundary frame K1 at end of seg1 -> exact K1==K1 frame handoff!
        n_act1_emit = max(1, total_act1 - 1)
        act1_dur = n_act1_emit / native_fps
        if act1_from == "styled":
            step1_dur = float(i2v_cfg.get("step1_dur", 3.0))
            n_step1 = int(round(step1_dur * native_fps)) if step1_dur > 0.1 else 0
        n_intro = 0
        total_est = n_step1 + n_act1_emit + max(1, total_main)
        ok0, first_bgr = True, None
        first_live_rgb = None
    else:
        ok0, first_bgr = cap_main.read()
        if not ok0 or first_bgr is None:
            cap_main.release()
            raise RuntimeError(f"zero frames decoded from {main_vid}")
        first_live_rgb = _fit_frame_1080x1440(first_bgr)
        intro_build = bool(i2v_cfg.get("intro_build", True))
        intro_dur = float(i2v_cfg.get("intro_dur", 2.55)) if intro_build else 0.0
        n_intro = int(round(intro_dur * native_fps)) if intro_dur > 0.05 else 0
        n_act1_emit = 0
        act1_dur = 0.0
        total_est = n_intro + max(1, total_main)

    fps_str = f"{native_fps:.3f}".rstrip("0").rstrip(".")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", fps_str, "-i", "-"]
    audio = spec.get("audio")
    if audio:
        cmd += ["-i", str((base_dir / audio).expanduser()), "-shortest", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast" if fast else "fast", "-crf", "16",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]

    if chained:
        print(
            f"[mask_cinema] chained multi-act I2V {i2v_pipeline} @ {fps_str}fps "
            f"(step1={n_step1}f + seg1={n_act1_emit}f + seg2~{total_main}f) -> {out.name}",
            file=sys.stderr,
        )
        lead_n = n_step1 + n_act1_emit
        if n_step1 > 0:
            sheet_picks = [
                min(total_est - 1, int(round(n_step1 * 0.12))),                        # Pure original photo
                min(total_est - 1, int(round(n_step1 * 0.85))),                        # Step 1: Original photo -> poster!
                min(total_est - 1, n_step1 + int(round(n_act1_emit * 0.45))),          # Step 2: Seedance 2D->3D sculpting
                min(total_est - 1, max(0, lead_n - 1)),                                # Step 2 end == K1 (seamless!)
                min(total_est - 1, lead_n + int(round(max(1, total_main) * 0.25))),    # Step 3 early awakening
                min(total_est - 1, lead_n + int(round(max(1, total_main) * 0.54))),    # Step 3 action surge
                min(total_est - 1, lead_n + int(round(max(1, total_main) * 0.80))),    # Step 3 climax
                max(0, total_est - 2),                                                 # Finale K2
            ]
        else:
            sheet_picks = [
                min(total_est - 1, int(round(lead_n * 0.05))),
                min(total_est - 1, int(round(lead_n * 0.38))),
                min(total_est - 1, int(round(lead_n * 0.72))),
                min(total_est - 1, max(0, lead_n - 1)),
                min(total_est - 1, lead_n + int(round(max(1, total_main) * 0.25))),
                min(total_est - 1, lead_n + int(round(max(1, total_main) * 0.52))),
                min(total_est - 1, lead_n + int(round(max(1, total_main) * 0.78))),
                max(0, total_est - 2),
            ]
    elif n_intro > 0:
        print(
            f"[mask_cinema] 3-act compositing {i2v_pipeline} @ {fps_str}fps "
            f"(intro={n_intro}f + i2v~{total_main}f) from {main_vid.name}",
            file=sys.stderr,
        )
        lead_n = n_intro
        sheet_picks = [
            min(total_est - 1, int(round(n_intro * 0.12))),
            min(total_est - 1, int(round(n_intro * 0.56))),
            min(total_est - 1, int(round(n_intro * 0.90))),
            min(total_est - 1, n_intro + int(round(max(1, total_main) * 0.20))),
            min(total_est - 1, n_intro + int(round(max(1, total_main) * 0.42))),
            min(total_est - 1, n_intro + int(round(max(1, total_main) * 0.64))),
            min(total_est - 1, n_intro + int(round(max(1, total_main) * 0.84))),
            max(0, total_est - 2),
        ]
    else:
        print(
            f"[mask_cinema] compositing {i2v_pipeline} @ {fps_str}fps (~{total_main}f) from {main_vid.name}",
            file=sys.stderr,
        )
        lead_n = 0
        sheet_picks = [int(round(p * max(1, total_est - 1))) for p in (0.02, 0.14, 0.28, 0.42, 0.56, 0.70, 0.84, 0.98)]

    sheet_set = set(sheet_picks)
    hero_i = min(total_est - 1, lead_n + int(round(max(1, total_main) * 0.82)))

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    thumbs: list[np.ndarray] = []
    hero: np.ndarray | None = None
    last_u8: np.ndarray | None = None
    idx = 0

    def _emit(fr_f32: np.ndarray):
        nonlocal idx, hero, last_u8
        u8 = np.uint8(np.clip(fr_f32, 0.0, 1.0) * 255.0 + 0.5)
        proc.stdin.write(u8.tobytes())
        if idx in sheet_set and len(thumbs) < 8:
            thumbs.append(cv2.resize(u8, (270, 360), interpolation=cv2.INTER_AREA))
        if idx == hero_i:
            hero = u8
        last_u8 = u8
        idx += 1

    def _act3(live_rgb: np.ndarray):
        t = idx / native_fps
        if i2v_pipeline == "live_bg":
            return tr.render_live_frame(t, live_rgb, layers)
        return tr.composite_styled_video(t, live_rgb, layers)

    try:
        if chained and cap_act1 is not None:
            ok_a, prev_bgr = cap_act1.read()
            if ok_a and prev_bgr is not None and n_step1 > 0:
                first_seg1_rgb = _fit_frame_1080x1440(prev_bgr)
                # Step 1: Original photo smoothly builds into the completed original-photo poster first!
                for s_i in range(n_step1):
                    _emit(tr.render_step1_build_frame(s_i / native_fps, step1_dur, layers, first_seg1_rgb))
            # Stream seg1 lazily with 1-frame lookahead, dropping ONLY the final duplicate frame K1!
            j = 0
            while ok_a:
                ok_next, next_bgr = cap_act1.read()
                if not ok_next:
                    break
                rgb_s1 = _fit_frame_1080x1440(prev_bgr)
                if n_step1 > 0:
                    # Poster typography is already built & locked by Step 1 -> stream straight with locked typography!
                    _emit(_act3(rgb_s1))
                else:
                    _emit(tr.render_act1_live_frame(j / native_fps, act1_dur, rgb_s1, layers, i2v_pipeline))
                prev_bgr = next_bgr
                ok_a = True
                j += 1
            while True:
                ok, bgr = cap_main.read()
                if not ok:
                    break
                _emit(_act3(_fit_frame_1080x1440(bgr)))
        else:
            for j in range(n_intro):
                t = j / native_fps
                _emit(tr.render_intro_frame(t, intro_dur, first_live_rgb, layers, i2v_pipeline))
            _emit(_act3(first_live_rgb))
            while True:
                ok, bgr = cap_main.read()
                if not ok:
                    break
                _emit(_act3(_fit_frame_1080x1440(bgr)))
    finally:
        if cap_act1 is not None:
            cap_act1.release()
        cap_main.release()
        proc.stdin.close()
        rc = proc.wait()

    if rc != 0 or idx == 0:
        raise RuntimeError(f"ffmpeg failed or zero frames decoded from {src_videos}")

    if hero is None:
        hero = last_u8
    while len(thumbs) < 8 and last_u8 is not None:
        thumbs.append(cv2.resize(last_u8, (270, 360), interpolation=cv2.INTER_AREA))

    bgr_h = cv2.cvtColor(hero, cv2.COLOR_RGB2BGR)
    cv2.imwrite(str(still), bgr_h, [cv2.IMWRITE_JPEG_QUALITY, 94])
    cv2.imwrite(str(cardp), bgr_h)
    sheet = out.with_suffix(".frames.jpg")
    cv2.imwrite(str(sheet), cv2.cvtColor(np.concatenate(thumbs[:8], 1), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    dur = round(idx / native_fps, 2)
    return dict(
        mode="mask",
        pipeline=f"chained_{i2v_pipeline}" if chained else (f"3act_{i2v_pipeline}" if n_intro > 0 else f"i2v_{i2v_pipeline}"),
        source_videos=[str(p) for p in src_videos],
        plates=plates,
        video=str(out),
        still=str(still),
        card=str(cardp),
        frames=str(sheet),
        treatment=tr.name,
        layout=layout,
        palette=pal,
        duration=dur,
        fps=round(native_fps, 2),
        frames_count=idx,
        seconds=round(time.time() - t0, 1),
        subject_source=subject_source,
    )
