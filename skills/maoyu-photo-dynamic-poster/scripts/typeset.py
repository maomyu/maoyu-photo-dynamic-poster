"""Typography layer for 随手拍动态海报.

Builds the poster typography as HTML (Swiss / editorial grid, bilingual), renders each reveal
group (tex, g1, g2, g3) with headless Chromium into premultiplied RGBA layers at card size
(900x1200, px).
"""
from __future__ import annotations

import base64
import datetime as _dt
import html
import io

import cv2
import numpy as np

CW, CH = 900, 1200

FONTS = dict(  # single quotes only: these go inside style="..." attributes
    sans="'Helvetica Neue','PingFang SC',Arial,sans-serif",
    geo="'Avenir Next','Futura','Helvetica Neue','PingFang SC',sans-serif",
    cond="'DIN Condensed','Avenir Next Condensed','DIN Alternate','Helvetica Neue','PingFang SC',sans-serif",
    cn="'PingFang SC','Hiragino Sans GB','Helvetica Neue',sans-serif",
    serif="'Iowan Old Style','Charter','Times New Roman','Songti SC',serif",
    scn="'Songti SC','STSong','Iowan Old Style',serif",
    slab="'Rockwell','Iowan Old Style','PingFang SC',serif",
)

BODY_FALLBACK = (
    "Collect the small fireworks along the way. Most of us shuttle between home and work, "
    "overwhelmed by trivial days, yet the city never lacks vivid moments. When walking after "
    "work you will see light falling on a corner, a stranger pausing, a wire holding the sky. "
    "Slow down and keep these plain, warm scenes. They are not masterpieces, but they can "
    "dispel anxiety and fatigue, reminding us that life is lovely beyond hurried survival."
)

LAYOUTS = ("split", "corners", "bigtype", "serif", "swatch", "masthead", "transit", "stepped")


def defaults() -> dict:
    today = _dt.date.today()
    return dict(
        kicker="DAILY", code=today.strftime("%m-%d"), year=str(today.year),
        num_a="", num_a_tag="(am)", num_b="", num_b_tag="(pm)",
        title_en="Fragments Of Daily Life", title_cn="生活碎片", hero_en="",
        sub_en=["The Daily", "Fragment", "Of Life"],
        sub_cn=["随手一拍\n把日常做成海报", "路过的风景\n也值得被设计"],
        tl=["Moment", "瞬间"], tr=["Archive", "存档"], bl_cn="随手拍系列",
        words=["Notice", "Wander", "Keep"], v=["看见", "记住"],
        body_en=BODY_FALLBACK, meta=["NO BODY\nCARE", "TIME", "©", "SNAPSHOT"],
        mark="©", sign="std-", foot_cn=["", ""],
        lines_en=["The street", "Said nothing at all", "But the light", "Spoke instead"],
        pills=["OFFLINE", "ARCHIVE"],
        steps=["专注", "沉淀", "抵达"],
        step_pos=[0.36, 0.44],
        step_bg="#f2e6a8",
        step_ink="#141414",
        step_tag="14D",
        badge_l="01",
        badge_r="14",
        arrow_cn="",
    )


def _e(s) -> str:
    return html.escape(str(s if s is not None else "")).replace("\n", "<br>")


def _lst(v, n, fill=""):
    v = list(v) if isinstance(v, (list, tuple)) else [v]
    return (v + [fill] * n)[:n]


def _hero_lines(title: str) -> str:
    words = title.split()
    if len(words) <= 2:
        return "\n".join(words)
    n = len(words)
    a, b = max(1, round(n / 3)), max(2, round(2 * n / 3))
    return "\n".join([" ".join(words[:a]), " ".join(words[a:b]), " ".join(words[b:])]).strip()


def merge_text(text: dict | None) -> dict:
    t = defaults()
    for k, v in (text or {}).items():
        if v is not None:
            t[k] = v
    if not t.get("hero_en"):
        t["hero_en"] = _hero_lines(t["title_en"])
    return t


# ---------------------------------------------------------------- layouts
def _split(t, ink, x):
    f, M = FONTS, 46
    g1 = (
        f'<div style="left:{M}px;top:36px;font:800 50px/1 {f["geo"]};letter-spacing:-.5px">{_e(t["kicker"])}</div>'
        f'<div style="left:{M}px;top:92px;font:800 58px/1 {f["geo"]};letter-spacing:-1px">{_e(t["code"])}</div>'
        f'<div class="fit" data-w="487" style="right:{M}px;top:40px;font:800 48px/1 {f["geo"]};'
        f'text-transform:uppercase;letter-spacing:-.3px">{_e(t["title_en"])}</div>'
    )
    y = 100
    if t.get("num_a"):
        g1 += (
            f'<div class="row" style="left:367px;width:487px;top:92px">'
            f'<span style="font:500 19px/1 {f["sans"]};padding-top:5px">{_e(t["num_a_tag"])}</span>'
            f'<span style="font:800 60px/1 {f["geo"]};letter-spacing:-1px">{_e(t["num_a"])}</span>'
            f'<span style="font:500 19px/1 {f["sans"]};padding-top:5px">{_e(t["num_b_tag"])}</span>'
            f'<span style="font:800 60px/1 {f["geo"]};letter-spacing:-1px">{_e(t["num_b"])}</span></div>'
        )
        y = 168
    se, sc = _lst(t["sub_en"], 3), _lst(t["sub_cn"], 2)
    g2 = (
        f'<div class="fit" data-w="487" style="left:367px;top:{y}px;font:600 46px/1.1 {f["cn"]}">{_e(t["title_cn"])}</div>'
        f'<div class="row" style="left:367px;width:487px;top:{y + 64}px;font:500 16px/1 {f["sans"]};text-transform:uppercase">'
        f'<span style="max-width:150px">{_e(se[0])}</span><span>{_e(se[1])}</span><span style="text-align:right">{_e(se[2])}</span></div>'
        f'<div class="row" style="left:367px;width:487px;top:{y + 112}px;font:400 16px/1.12 {f["cn"]}">'
        f'<span>{_e(sc[0])}</span><span style="text-align:right">{_e(sc[1])}</span></div>'
    )
    meta = _lst(t["meta"], 4)
    tops = [48, 102, 170, 234]
    g3 = (
        f'<div style="left:{M}px;top:170px;width:182px;font:400 8.3px/1.13 {f["sans"]};text-align:justify;'
        f'max-height:300px;overflow:hidden">{_e(t["body_en"])}</div>'
    )
    for m, tp in zip(meta, tops):
        g3 += (f'<div style="left:262px;top:{tp}px;width:74px;text-align:center;'
               f'font:400 8.5px/1.1 {f["sans"]};text-transform:uppercase">{_e(m)}</div>')
    return dict(g1=g1, g2=g2, g3=g3, tex="")


def _texture(t, opacity=0.11, cols=5, size=7.0):
    f = FONTS
    words = (t["body_en"] + " ") * 40
    w = (CW - (cols - 1) * 8) / cols
    out = ""
    for i in range(cols):
        off = (i * 137) % max(1, len(t["body_en"]))
        out += (f'<div style="left:{i * (w + 8):.1f}px;top:0;width:{w:.1f}px;height:{CH}px;overflow:hidden;'
                f'opacity:{opacity};font:400 {size}px/{size * 1.18:.2f}px {f["sans"]};text-align:justify;'
                f'word-break:break-all">{_e(words[off:off + 9000])}</div>')
    return out


def _corners(t, ink, x):
    f, M = FONTS, 20
    tl, tr, w = _lst(t["tl"], 2), _lst(t["tr"], 2), _lst(t["words"], 3)
    g1 = (
        f'<div style="left:{M}px;top:12px;font:500 29px/1.1 {f["sans"]}">{_e(tl[0])}</div>'
        f'<div style="left:{M}px;top:50px;font:500 16px/1.2 {f["cn"]}">{_e(tl[1])}</div>'
        f'<div style="right:{M}px;top:12px;text-align:right;font:500 29px/1.1 {f["sans"]}">{_e(tr[0])}</div>'
        f'<div style="right:{M}px;top:50px;text-align:right;font:500 16px/1.2 {f["cn"]}">{_e(tr[1])}</div>'
    )
    icon = x.get("icon")
    g2 = (
        f'<div style="left:218px;bottom:20px;font:500 33px/.92 {f["sans"]};letter-spacing:-.3px">{_e(t["hero_en"])}</div>'
        f'<div style="right:{M}px;bottom:22px;font:600 34px/1 {f["cn"]}">{_e(t["title_cn"])}</div>'
        f'<div style="left:{M}px;bottom:24px;font:400 17px/1 {f["cn"]}">{_e(t["bl_cn"])}</div>'
    )
    if icon:
        g2 += f'<img src="{icon}" style="left:505px;bottom:24px;width:132px;height:86px;object-fit:contain">'
    g3 = (
        f'<div style="left:218px;top:1040px;font:400 12px/1 {f["sans"]};opacity:.85">{_e(w[0])}</div>'
        f'<div style="left:610px;top:1040px;font:400 12px/1 {f["sans"]};opacity:.85">{_e(w[1])}</div>'
        f'<div style="right:{M}px;top:1040px;font:400 12px/1 {f["sans"]};opacity:.85">{_e(w[2])}</div>'
        f'<div style="right:{M}px;top:1108px;font:400 13px/1 {f["sans"]}">{_e(t["mark"])}</div>'
    )
    return dict(g1=g1, g2=g2, g3=g3, tex=_texture(t))


def _vert(s):
    return "<br>".join(_e(c) for c in str(s) if c.strip())


def _bigtype(t, ink, x):
    f, M = FONTS, 12
    tl, tr, v, w = _lst(t["tl"], 2), _lst(t["tr"], 2), _lst(t["v"], 2), _lst(t["words"], 2)
    g1 = (
        f'<div style="left:{M}px;top:4px;font:500 82px/1 {f["sans"]};letter-spacing:-3px">{_e(t["num_a"] or t["code"])}</div>'
        f'<div style="right:{M}px;top:4px;font:500 82px/1 {f["sans"]};letter-spacing:-3px;text-align:right">{_e(t["num_b"])}</div>'
    )
    g2 = (
        f'<div style="left:{M}px;top:112px;display:flex;gap:16px;align-items:flex-start">'
        f'<div style="font:500 42px/1.08 {f["cn"]}">{_e(tl[1])}</div>'
        f'<div style="font:400 20px/1 {f["sans"]};padding-top:6px">{_e(t["num_a_tag"])}</div></div>'
        f'<div style="right:{M}px;top:112px;display:flex;flex-direction:row-reverse;gap:16px;align-items:flex-start">'
        f'<div style="font:500 42px/1.08 {f["cn"]};text-align:right">{_e(tr[1])}</div>'
        f'<div style="font:400 20px/1 {f["sans"]};padding-top:6px">{_e(t["num_b_tag"])}</div></div>'
        f'<div style="left:{M}px;top:242px;font:400 23px/1.05 {f["sans"]}">{_e(tl[0])}</div>'
        f'<div style="right:{M}px;top:242px;font:400 23px/1.05 {f["sans"]};text-align:right">{_e(tr[0])}</div>'
        f'<div style="left:{M}px;top:330px;font:400 30px/1.08 {f["cn"]}">{_vert(v[0])}</div>'
        f'<div style="right:{M}px;top:330px;font:400 30px/1.08 {f["cn"]};text-align:right">{_vert(v[1])}</div>'
    )
    g3 = (
        f'<div style="left:{M}px;top:448px;width:205px;max-height:430px;overflow:hidden;'
        f'font:500 11.6px/1.03 {f["sans"]};text-transform:capitalize">{_e(t["body_en"])}</div>'
        f'<div style="left:{M}px;top:940px;font:400 22px/1 {f["sans"]}">{_e(w[0])}</div>'
        f'<div style="right:{M}px;top:940px;font:400 22px/1 {f["sans"]}">{_e(w[1])}</div>'
        f'<div style="left:{M}px;bottom:16px;font:500 52px/.95 {f["sans"]};letter-spacing:-1px">{_e(t["hero_en"])}</div>'
        f'<div style="right:{M}px;bottom:16px;font:500 52px/.95 {f["sans"]};letter-spacing:-1px">{_e(t["code"])}</div>'
    )
    return dict(g1=g1, g2=g2, g3=g3, tex=_texture(t, opacity=0.07))


def _serif(t, ink, x):
    f, M = FONTS, 47
    sc, se, fc = _lst(t["sub_cn"], 2), _lst(t["sub_en"], 3), _lst(t["foot_cn"], 2)
    g1 = (
        f'<div style="left:{M}px;top:40px;font:400 21px/1.2 {f["scn"]}">{_e(sc[0].replace(chr(10), "，"))}</div>'
        f'<div style="left:487px;top:40px;font:400 21px/1.2 {f["scn"]}">{_e(sc[1].replace(chr(10), "，"))}</div>'
        f'<div style="left:{M}px;top:90px;width:175px;font:400 12px/1.05 {f["serif"]}">{_e(se[0])}</div>'
        f'<div style="left:232px;top:90px;font:400 12px/1.05 {f["serif"]}">{_e(t["year"])}</div>'
        f'<div style="left:330px;top:90px;font:400 12px/1.05 {f["serif"]}">{_e(t["mark"])}</div>'
        f'<div style="left:395px;top:90px;font:400 12px/1.05 {f["serif"]}">{_e(t["code"])}</div>'
        f'<div style="left:487px;top:90px;width:180px;font:400 12px/1.05 {f["serif"]}">{_e(se[1])}</div>'
        f'<div style="left:720px;top:90px;width:135px;font:400 12px/1.05 {f["serif"]}">{_e(se[2])}</div>'
    )
    segs = str(t["title_cn"]).split() or [str(t["title_cn"])]
    circ = '<span style="font-size:.3em;vertical-align:.95em;margin:0 .32em">○</span>'
    hero_cn = circ.join(_e(s) for s in segs) + circ
    g2 = (
        f'<div class="fit" data-w="806" style="left:{M}px;top:150px;font:300 74px/1 {f["scn"]}">{hero_cn}</div>'
        f'<div style="left:{M}px;top:272px;font:400 20px/1 {f["scn"]}">{_e(t["bl_cn"])}</div>'
        f'<div style="left:487px;top:272px;font:400 20px/1 {f["serif"]}">{_e(t["kicker"])}</div>'
        f'<div style="right:{M}px;top:272px;font:400 20px/1 {f["serif"]}">{_e(t["sign"])}</div>'
    )
    g3 = (
        f'<div class="fit" data-w="806" data-grow="1" style="left:{M}px;bottom:80px;font:300 80px/1 {f["serif"]};'
        f'letter-spacing:-1px">{_e(str(t["title_en"]).replace(chr(10), " "))}</div>'
        f'<div style="left:{M}px;bottom:40px;font:400 20px/1 {f["scn"]}">{_e(fc[0])}</div>'
        f'<div style="right:{M}px;bottom:40px;font:400 20px/1 {f["scn"]}">{_e(fc[1])}</div>'
    )
    return dict(g1=g1, g2=g2, g3=g3, tex="")


def _swatch(t, ink, x):
    f, M = FONTS, 22
    sw = _lst(x.get("swatches") or ["#ffffff", "#c8463a", "#3a2312"], 3, "#ffffff")
    accent = x.get("accent") or "#0a1cf0"
    sc, se = _lst(t["sub_cn"], 2), _lst(t["sub_en"], 3)
    g1 = (f'<div class="fit" data-w="620" style="right:{M}px;top:16px;font:400 80px/1 {f["slab"]}">'
          f'{_e(str(t["title_en"]).split()[0] if t["title_en"] else "")}</div>')
    g2 = (
        f'<div style="right:{M}px;top:140px;text-align:right;font:400 18px/1.35 {f["cn"]}">{_e(sc[0])}</div>'
        f'<div style="right:{M}px;top:250px;width:30px;height:30px;border-radius:50%;background:{accent}"></div>'
        f'<div style="right:{M}px;top:335px;text-align:right;font:400 15.5px/1.15 {f["slab"]}">{_e(chr(10).join(x for x in se if x))}</div>'
    )
    g3 = "".join(
        f'<div style="left:{M}px;top:{tp}px;width:30px;height:30px;border-radius:50%;background:{c}"></div>'
        for c, tp in zip(sw, (712, 772, 832))
    )
    g3 += (
        f'<div style="left:{M}px;top:912px;font:400 15.5px/1.15 {f["slab"]}">{_e(chr(10).join(_lst(t["lines_en"], 4)))}</div>'
        f'<div style="left:{M}px;bottom:14px;font:400 64px/.98 {f["slab"]}">{_e(t["hero_en"])}</div>'
    )
    return dict(g1=g1, g2=g2, g3=g3, tex="")


def _masthead(t, ink, x):
    """Gallery magazine masthead layout."""
    f, M = FONTS, 40
    accent = x.get("accent") or "#9b2226"
    sc, se, fc = _lst(t["sub_cn"], 2), _lst(t["sub_en"], 3), _lst(t["foot_cn"], 2)
    g1 = (
        f'<div class="fit" data-w="820" data-grow="1" style="left:{M}px;top:24px;'
        f'font:400 84px/.92 {f["serif"]};letter-spacing:-2px;text-transform:uppercase">'
        f'{_e(t["title_en"])}</div>'
    )
    g2 = (
        f'<div style="left:{M}px;top:134px;font:600 44px/1.1 {f["scn"]};letter-spacing:1px">'
        f'{_e(t["title_cn"])}</div>'
        f'<div style="left:{M}px;top:194px;font:500 13px/1.2 {f["sans"]};letter-spacing:1.2px;'
        f'text-transform:uppercase;color:{accent}">{_e(se[0])} &nbsp;·&nbsp; {_e(se[1])}</div>'
        f'<div style="right:165px;top:138px;width:235px;font:400 14px/1.45 {f["cn"]};opacity:.86">'
        f'{_e(sc[0])}</div>'
        f'<div style="right:{M}px;top:136px;text-align:right;font:500 13px/1.35 {f["sans"]};opacity:.78">'
        f'{_e(t["year"])}<br>{_e(t["code"])}<br>{_e(t["mark"])}</div>'
        f'<div style="left:{M}px;top:234px;width:820px;height:1px;background:currentColor;opacity:.25"></div>'
    )
    bl, br = t.get("badge_l") or "01", t.get("badge_r") or "14"
    g3 = (
        f'<div style="left:{M}px;bottom:84px;width:820px;height:1px;background:currentColor;opacity:.22"></div>'
        f'<div style="left:{M}px;bottom:34px;width:36px;height:36px;border-radius:50%;'
        f'border:1.5px solid currentColor;display:flex;align-items:center;justify-content:center;'
        f'font:600 14px/1 {f["sans"]}">{_e(bl)}</div>'
        f'<div style="left:94px;bottom:38px;font:500 15px/1.3 {f["cn"]}">{_e(fc[0] or t["bl_cn"])}</div>'
        f'<div style="right:94px;bottom:38px;text-align:right;font:400 13px/1.3 {f["sans"]};opacity:.78;'
        f'text-transform:uppercase">{_e(fc[1] or se[2])}</div>'
        f'<div style="right:{M}px;bottom:34px;width:36px;height:36px;border-radius:50%;'
        f'border:1.5px solid {accent};color:{accent};display:flex;align-items:center;justify-content:center;'
        f'font:700 14px/1 {f["sans"]}">{_e(br)}</div>'
    )
    return dict(g1=g1, g2=g2, g3=g3, tex="")


def _transit(t, ink, x):
    """Documentary transit / HUD editorial grid layout."""
    f, M = FONTS, 44
    accent = x.get("accent") or "#5ce1e6"
    sc, se, fc = _lst(t["sub_cn"], 2), _lst(t["sub_en"], 3), _lst(t["foot_cn"], 2)
    pills = [p for p in (t.get("pills") or []) if p]
    arrow = t.get("arrow_cn") or t["title_cn"]
    g1 = (
        f'<div class="fit" data-w="640" style="left:{M}px;top:38px;font:800 42px/1.05 {f["geo"]};'
        f'letter-spacing:.4px;text-transform:uppercase">{_e(t["title_en"])}</div>'
        f'<div style="right:{M}px;top:40px;text-align:right;font:600 15px/1.25 {f["sans"]};opacity:.85">'
        f'{_e(t["kicker"])}<br>{_e(t["code"])}</div>'
        f'<div class="fit" data-w="640" style="left:{M}px;top:88px;font:700 42px/1.12 {f["cn"]}">'
        f'{_e(arrow)}</div>'
    )
    # Metro-style circle node + time + capsule badges
    time_line = f'{t["num_a"]} — {t["num_b"]}' if t.get("num_a") and t.get("num_b") else (t.get("num_a") or t["code"])
    pill_html = "".join(
        f'<span style="display:inline-block;padding:4px 14px;border:1.5px solid currentColor;'
        f'border-radius:999px;font:500 15px/1.1 {f["cn"]};margin-right:8px">{_e(p)}</span>'
        for p in pills[:3]
    )
    g2 = (
        f'<div style="left:{M}px;top:154px;display:flex;align-items:center;gap:14px">'
        f'<span style="display:inline-block;width:24px;height:24px;border-radius:50%;'
        f'border:4px solid {accent};box-sizing:border-box"></span>'
        f'<span style="font:700 32px/1 {f["geo"]};letter-spacing:.5px">{_e(time_line)}</span>'
        f'<span style="font:500 18px/1 {f["cn"]};opacity:.9">{_e(t["bl_cn"])}</span></div>'
        f'<div style="left:82px;top:198px;display:flex;align-items:center;flex-wrap:wrap">{pill_html}</div>'
    )
    g3 = (
        f'<div style="left:{M}px;bottom:94px;max-width:390px;font:500 17px/1.38 {f["cn"]}">{_e(sc[0])}</div>'
        f'<div style="right:{M}px;bottom:94px;max-width:390px;text-align:right;font:500 17px/1.38 {f["cn"]}">'
        f'{_e(sc[1])}</div>'
        f'<div style="left:{M}px;bottom:68px;width:812px;height:1px;background:currentColor;opacity:.28"></div>'
        f'<div class="row" style="left:{M}px;width:812px;bottom:34px;font:500 12px/1 {f["sans"]};'
        f'letter-spacing:1px;text-transform:uppercase;opacity:.82">'
        f'<span>{_e(se[0])}</span><span>{_e(se[1])}</span><span>{_e(fc[0] or (t["year"] + " · " + t["code"]))}</span></div>'
    )
    return dict(g1=g1, g2=g2, g3=g3, tex="")


def _stepped(t, ink, x):
    """Stepped editorial highlight blocks layout."""
    f, M = FONTS, 38
    sc, se, w = _lst(t["sub_cn"], 2), _lst(t["sub_en"], 3), _lst(t["words"], 3)
    steps = [s for s in (t.get("steps") or ["专注", "沉淀", "上岸"]) if s]
    sbg = t.get("step_bg") or "#f2e6a8"
    sink = t.get("step_ink") or "#141414"
    accent = x.get("accent") or "#d93829"
    sx0, sy0 = t.get("step_pos") or [0.32, 0.44]
    bx, by = int(sx0 * CW), int(sy0 * CH)

    g1 = (
        f'<div class="fit" data-w="824" data-grow="1" style="left:{M}px;top:16px;'
        f'font:800 112px/.88 {f["cond"]};letter-spacing:1px;text-transform:uppercase;opacity:.92">'
        f'{_e(t["title_en"])}</div>'
    )
    # Build stair-stepped highlight cards along visual diagonal axis
    blocks = []
    if t.get("step_tag"):
        blocks.append(
            f'<div style="left:{bx + 120}px;top:{by - 48}px;padding:6px 14px;background:{accent};color:#ffffff;'
            f'font:800 28px/1 {f["geo"]};letter-spacing:1px">{_e(t["step_tag"])}</div>'
        )
    for i, s in enumerate(steps[:4]):
        dx = i * 62
        dy = i * 74
        blocks.append(
            f'<div style="left:{bx + dx}px;top:{by + dy}px;padding:10px 18px;background:{sbg};color:{sink};'
            f'font:800 50px/1.05 {f["cn"]};box-shadow:0 8px 24px rgba(0,0,0,.32)">{_e(s)}</div>'
        )
    g2 = "".join(blocks) + (
        f'<div style="left:{M}px;top:148px;font:600 24px/1.2 {f["cn"]}">{_e(t["title_cn"])}</div>'
        f'<div style="right:{M}px;top:150px;text-align:right;font:500 14px/1.35 {f["sans"]};'
        f'text-transform:uppercase;opacity:.88">{_e(se[0])}<br>{_e(se[1])}</div>'
    )
    g3 = (
        f'<div style="left:{M}px;bottom:84px;max-width:420px;font:400 17px/1.4 {f["cn"]}">{_e(sc[0])}</div>'
        f'<div style="right:{M}px;bottom:84px;max-width:340px;text-align:right;font:400 17px/1.4 {f["cn"]}">{_e(sc[1])}</div>'
        f'<div class="row" style="left:{M}px;width:824px;bottom:34px;font:600 15px/1 {f["geo"]};'
        f'letter-spacing:1px;text-transform:uppercase;opacity:.85">'
        f'<span>{_e(t["bl_cn"])}</span><span>{_e(w[0])} · {_e(w[1])}</span><span>{_e(t["year"])} / {_e(t["code"])}</span></div>'
    )
    return dict(g1=g1, g2=g2, g3=g3, tex="")


BUILDERS = dict(
    split=_split, corners=_corners, bigtype=_bigtype, serif=_serif, swatch=_swatch,
    masthead=_masthead, transit=_transit, stepped=_stepped,
)


def render_bg_word(word: str, color: str = "#ffffff", opacity: float = 0.24,
                   y_norm: float = 0.34, repeat: int = 1, scale: int = 2) -> np.ndarray | None:
    """Render massive display word layer for depth-occluded typography (e.g. LIGHT / DRIFT)."""
    if not word or not str(word).strip():
        return None
    f = FONTS["cond"]
    rows = []
    if repeat >= 2:
        rows.append(
            f'<div class="fit" data-w="860" data-grow="1" style="left:20px;top:30px;'
            f'font:800 240px/.85 {f};color:{color};opacity:{opacity};text-transform:uppercase;'
            f'letter-spacing:-4px;transform:scaleY(-1)">{_e(word)}</div>'
        )
        rows.append(
            f'<div class="fit" data-w="860" data-grow="1" style="left:20px;bottom:40px;'
            f'font:800 240px/.85 {f};color:{color};opacity:{opacity};text-transform:uppercase;'
            f'letter-spacing:-4px">{_e(word)}</div>'
        )
    else:
        top_px = int(y_norm * CH)
        rows.append(
            f'<div class="fit" data-w="860" data-grow="1" style="left:20px;top:{top_px}px;'
            f'font:800 240px/.88 {f};color:{color};opacity:{opacity};text-transform:uppercase;'
            f'letter-spacing:-3px">{_e(word)}</div>'
        )
    doc = PAGE.format(ink=color, tex="", g1="".join(rows), g2="", g3="")
    layers = render_layers(doc, scale=scale)
    return layers.get("g1")

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;background:transparent}}
#card{{position:relative;width:900px;height:1200px;overflow:hidden;color:{ink};
-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision}}
.g{{position:absolute;left:0;top:0;width:900px;height:1200px}}
.g>*{{position:absolute;margin:0}}
.fit{{white-space:nowrap;display:inline-block}}
.row{{display:flex;justify-content:space-between;align-items:flex-start}}
</style></head><body><div id="card">
<div class="g" id="tex">{tex}</div><div class="g" id="g1">{g1}</div>
<div class="g" id="g2">{g2}</div><div class="g" id="g3">{g3}</div>
</div><script>
function fit(){{document.querySelectorAll('.fit').forEach(el=>{{
 const w=+el.dataset.w; let fs=parseFloat(getComputedStyle(el).fontSize); let g=0;
 if(el.dataset.grow==='1'){{while(el.getBoundingClientRect().width<w&&g++<500){{fs+=1;el.style.fontSize=fs+'px'}}}}
 g=0; while(el.getBoundingClientRect().width>w&&fs>6&&g++<800){{fs-=.5;el.style.fontSize=fs+'px'}}
}});return true}}
</script></body></html>"""


def build_html(layout: str, text: dict, ink: str, extras: dict | None = None) -> str:
    if layout not in BUILDERS:
        raise ValueError(f"unknown layout {layout!r}; choose from {', '.join(LAYOUTS)}")
    groups = BUILDERS[layout](text, ink, extras or {})
    return PAGE.format(ink=ink, **groups)


def png_data_uri(rgba: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA))
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode()


def render_layers(html_doc: str, scale: int = 2) -> dict:
    """Return {group: premultiplied float32 RGBA (CH,CW,4) or None}."""
    from playwright.sync_api import sync_playwright

    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": CW, "height": CH}, device_scale_factor=scale)
        page.set_content(html_doc, wait_until="load")
        page.evaluate("document.fonts.ready.then(()=>true)")
        page.evaluate("fit()")
        for gid in ("tex", "g1", "g2", "g3"):
            page.evaluate(
                "gid=>document.querySelectorAll('.g').forEach(g=>g.style.visibility=(g.id===gid?'visible':'hidden'))",
                gid,
            )
            png = page.locator("#card").screenshot(omit_background=True)
            arr = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)
            if arr is None or arr.ndim != 3 or arr.shape[2] != 4:
                out[gid] = None
                continue
            rgba = cv2.cvtColor(arr, cv2.COLOR_BGRA2RGBA).astype(np.float32) / 255.0
            rgba[..., :3] *= rgba[..., 3:4]
            if rgba.shape[1] != CW:
                rgba = cv2.resize(rgba, (CW, CH), interpolation=cv2.INTER_AREA)
            out[gid] = rgba if rgba[..., 3].max() > 0.01 else None
        browser.close()
    return out
