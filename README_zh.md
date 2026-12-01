<div align="center">

# maoyu-photo-dynamic-poster

**双流派照片动态海报视频生成技能（`1080×1440` 竖版 H.264 MP4）**

[English](README.md) | **简体中文**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-v5.4-brightgreen.svg)](https://skills.sh/maomyu/maoyu-photo-dynamic-poster)

</div>

一个面向 AI Agent（Claude Code / Codex / OpenClaw / Antigravity / Cursor 等 70+ 支持 Agent Skills 的客户端）的开源视觉动态海报生成技能（**v5.4**）：

- **【模式 A · 艺术动态海报（默认 · 纯离线零 API 成本 · v5.4 扩展至 21 套引擎！）】** 原图铺底 + 居中 `3:4` 艺术画框；含 **14 种经典艺术媒介**（水粉/三色孔版/油画棒蜡笔/磨砂内发光/点阵光绘/天际线剪影等）+ **v5.4 全新 7 套前卫视觉美学引擎**（覆盖**酸性设计、光晕美学、弥散美学、全息美学、液态金属、参数化设计、热成像美学、X 光艺术**），全部具备 4 阶段现场绘制与物理生长（`0% → 100%`）。
- **【模式 B · 蒙版视界海报（全屏满幅 AI 活体 + 超清矢量排版）】** 全屏 `1080×1440` 满画幅；严格遵循 **三阶段无缝节奏**——*先在原图上逐层建构蒙版与超清排版（给观众充分反应时间）→ 再接力 Seedream 5.5 + Seedance 2.5 首尾帧物理大爆发（零 2D 叠化重影、零卡顿抽搐）→ 后置旋转星轨、破框景深、暗棚逐帧前景遮挡与 Playwright 2× 超清矢量排版（1:1 原生 24fps 丝滑锁帧）*。

---

## 一键安装

```bash
npx -y skills add maomyu/maoyu-photo-dynamic-poster -g --all
```

---

## 双流派模式区隔（自然语言自动路由）

| 用户触发说法 | 启用流派 | 画布与动态灵魂 |
|---|---|---|
| **「做动态海报」「随手拍变海报」「酸性/光晕/弥散/全息/液态金属/参数化/热成像/X光海报」**（默认） | **模式 A：艺术与前卫动态海报**（纯离线 0 API · 21 套引擎） | 原图铺底 + 居中 `900×1200` 3:4 浮框；14 种经典纯艺术媒介 + v5.4 新增 7 套前卫光学/物理着色引擎，`0% → 100%` 4 阶段实拍生长 |
| **「蒙版海报」「蒙版视界」「蒙版动态海报」「时空切片海报」「图生视频海报」** | **模式 B：蒙版视界海报**（`mode: "mask"` · v5.3 新增） | **`1080×1440` 全屏满画幅**；先在原图上逐层建构蒙版与超清排版，再接力 Seedream 5.5 + Seedance 2.5 首尾帧物理大爆发（零 2D 叠化重影、原生 24fps 丝滑零卡顿），同时支持离线丝滑兜底 |

---

## 模式 B 效果预览（v5.3 新增 · 蒙版视界海报：原图成稿 → 接力首尾帧大爆发）

> 每一条均严格遵循「**无字底板进 AI → 后置 Playwright 2× 超清矢量排版锁帧**」与「**先成原图海报 → 接力首尾帧无缝蜕变**」，动图为 `1080×1440` 24fps MP4 压缩预览：

<table>
  <tr>
    <td align="center" width="33%">
      <img src="docs/demos/mask_01_tara_awakening.gif" width="260" alt="绿度母·破壁苏醒 — prism_halo × dominion_split" /><br/>
      <strong>01 · 度母·破壁苏醒 / AWAKENED</strong><br/>
      <code>prism_halo</code> × <code>dominion_split</code><br/>
      <sub>2D 原图唐卡先成暗棚光环海报 → Seedance 物理升维 3D 翠玉神女 → 双目金光、抬手结印、鎏金披帛实底压过巨字 + 3D 虹彩环与莲瓣炸散</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/mask_02_piran_celestial.gif" width="260" alt="皮兰·星海入侵 — geo_slice × editorial_depth" /><br/>
      <strong>02 · 皮兰*星海入侵 / TIDAL INVASION</strong><br/>
      <code>geo_slice</code> × <code>editorial_depth</code><br/>
      <sub>真实活水威尼斯海港先切开四季几何切片与星轨 → 无缝转入血金星月升空 + 4 只发光半透明水母与天灯从海面腾空入侵</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/mask_03_swans_breakout.gif" width="260" alt="天鹅·振翅破界 — neg_frame × frame_noir" /><br/>
      <strong>03 · 振翅破界 / BREAKOUT</strong><br/>
      <code>neg_frame</code> × <code>frame_noir</code><br/>
      <sub>原始全彩池塘先建构赤红残影外域与 PS 8 锚点高清取景窗 → 白天鹅猛然腾水展翅，鹅首与双翼真实冲破白色边框并泛出赤金霓虹光边</sub>
    </td>
  </tr>
</table>

### 蒙版视界三阶段无缝接力演进全景（原图成稿 → 接力蜕变 → 高潮爆发）

![蒙版视界三阶段演进全景](docs/demos/mask_v5_all_frames.jpg)

### 蒙版视界定格三联画廊

![蒙版视界定格三联画廊](docs/demos/mask_v5_showcase.jpg)

---

## 模式 A 效果预览 · v5.4 全新 7 套前卫美学引擎（覆盖 8 大美学 · 100% 纯离线 0 API）

> 以下 7 件前卫美学动态海报均由 `scripts/avant_treatments.py` **纯本地 30fps 物理/光学着色实时渲染（0 外部积分消耗）**，每套均为真正的 4 阶段活态生长（`0% → 100%`），绝非静态滤镜贴图：

<table>
  <tr>
    <td align="center" width="25%">
      <img src="docs/demos/avant_01_cairo_acid.gif" width="200" alt="酸性·脉冲长街 — acid_chrome × stepped" /><br/>
      <strong>01 · 酸性设计</strong><br/>
      <code>acid_chrome</code> × <code>stepped</code><br/>
      <sub>赛博酸绿网格与轨道椭圆 → 铬银线框径向描边 → 高饱和液化迷幻色带与阶梯标牌 → 旋转 Y2K 铬银星芒</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/demos/avant_02_sakura_aura.gif" width="200" alt="光晕·弥散·春雾 — aura_diffusion × serif" /><br/>
      <strong>02 · 光晕 &amp; 弥散美学</strong><br/>
      <code>aura_diffusion</code> × <code>serif</code><br/>
      <sub>多色弥散渐变色云流动 → 柔焦花影溶入色场 → 居中粉青同心光晕环呼吸扩散 + 磨砂浮尘（支持 <code>aura</code>/<code>mesh</code>）</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/demos/avant_03_tara_holo.gif" width="200" alt="全息·虹彩神祇 — holographic × masthead" /><br/>
      <strong>03 · 全息美学</strong><br/>
      <code>holographic</code> × <code>masthead</code><br/>
      <sub>对角激光扫亮银白浅浮雕 → 真实薄膜光学干涉随入射角连续幻彩流转 + 棱镜色散光带与钻石星芒</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/demos/avant_04_apples_chrome.gif" width="200" alt="液态水银·静物 — liquid_chrome × masthead" /><br/>
      <strong>04 · 液态金属</strong><br/>
      <code>liquid_chrome</code> × <code>masthead</code><br/>
      <sub>暗场银边微光凝结 → 2.5D 平滑球面高程鼓胀成 C4D 级液态水银与棚拍柔光 MatCap 反射 + 悬浮银珠</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="25%">
      <img src="docs/demos/avant_05_piran_parametric.gif" width="200" alt="拓扑海岸·等高重构 — parametric × transit" /><br/>
      <strong>05 · 参数化设计</strong><br/>
      <code>parametric</code> × <code>transit</code><br/>
      <sub>工程蓝图网格展开 → 主基准等高线径向绘出 → 24 层抗锯齿算法等高曲面与波浪格栅 + 金色极值锚点</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/demos/avant_06_swans_thermal.gif" width="200" alt="红外热源·浮游体 — thermal_scan × bigtype" /><br/>
      <strong>06 · 热成像美学</strong><br/>
      <code>thermal_scan</code> × <code>bigtype</code><br/>
      <sub>红外激光自上而下扫描曝光 → 生命热源由靛紫→绯红→炽橙→37.8°C 白热传导 + 等温线与右侧 FLIR 温标尺</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/demos/avant_07_thames_xray.gif" width="200" alt="穿透·隐匿骨架 — xray_scan × corners" /><br/>
      <strong>07 · X 光艺术</strong><br/>
      <code>xray_scan</code> × <code>corners</code><br/>
      <sub>放射底片标尺渐亮 → X 射线水平狭缝扫过 → 亮空化黑、建筑群转通透钴青，内部桁架与尖塔骨白透显</sub>
    </td>
    <td align="center" width="25%">
      <strong>7 大新引擎 · 17 套色板</strong><br/><br/>
      <code>acid_chrome</code> · <code>aura_diffusion</code><br/>
      <code>holographic</code> · <code>liquid_chrome</code><br/>
      <code>parametric</code> · <code>thermal_scan</code><br/>
      <code>xray_scan</code><br/><br/>
      <sub>8 大前卫美学英文关键词也已同步融入模式 B（<code>mask-cinema-dna.md</code>）的 Seedream 5.5 图生视频提示词库！</sub>
    </td>
  </tr>
</table>

### 模式 A v5.4 · 56 格前卫美学活态生长全景图（7 风格 × 8 阶段）

![模式 A v5.4 56 格前卫美学活态生长全景图](docs/demos/avant_v54_all_frames.jpg)

### 模式 A v5.4 · 7 套前卫美学定格海报画廊

![模式 A v5.4 7 套前卫美学定格海报画廊](docs/demos/avant_v54_showcase.jpg)

---

## 模式 A 效果预览 · 经典纯艺术媒介（14 套离线现场绘制引擎）

> 以下 6 件作品均由普通实拍照片经本 Skill **纯离线引擎**自动生成（动图为原片 `1080×1440` 30fps MP4 压缩预览）：

<table>
  <tr>
    <td align="center" width="33%">
      <img src="docs/demos/01_swans_stipple.gif" width="260" alt="静水行舟 — stipple_glow × corners" /><br/>
      <strong>01 · 静水行舟 / THE WHITE PROCESSION</strong><br/>
      <code>stipple_glow</code> × <code>corners</code><br/>
      <sub>翡翠夜水 → 同心荧光涟漪荡开 → 天鹅一家星尘凝聚 → 活水正弦波纹倒影</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/02_piran_flat.gif" width="260" alt="亚得里亚钟声 — flat_graphic × split" /><br/>
      <strong>02 · 亚得里亚钟声 / ADRIATIC BELLS</strong><br/>
      <code>flat_graphic</code> × <code>split</code><br/>
      <sub>空白奶油纸 → 钟楼向外钢笔勾线 → 藏青/金赭/赤陶三遍水粉晕染 → 活水波纹扫光</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/03_cairo_riso.gif" width="260" alt="旧城长街 — risograph × transit" /><br/>
      <strong>03 · 旧城长街 → 光之尽头</strong><br/>
      <code>risograph</code> × <code>transit</code><br/>
      <sub>空白棉纸 → 消失点钴蓝线框爆破 → 蓝/红/黄三道实体滚筒套印 + 6fps 纸纹抖动</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="33%">
      <img src="docs/demos/04_thames_silhouette.gif" width="260" alt="静待暮色沉入泰晤士 — silhouette × serif" /><br/>
      <strong>04 · 静待○暮色○沉入泰晤士○</strong><br/>
      <code>silhouette</code> × <code>serif</code><br/>
      <sub>金橘落日 → 天际线与钢桥大梁切入 → 星夜万家灯火逐盏亮起 → 升月与斜向流星</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/05_apples_crayon.gif" width="260" alt="ORCHARD STILL LIFE — crayon_pastel × swatch" /><br/>
      <strong>05 · ORCHARD STILL LIFE</strong><br/>
      <code>crayon_pastel</code> × <code>swatch</code><br/>
      <sub>空白冷压纸 → 真实轮廓逐笔炭笔速写 → 红/绿两遍往复蜡笔涂色 → 6fps 手绘沸腾</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/demos/06_sakura_innerglow.gif" width="260" alt="仰望春天的天窗 — inner_glow × stepped" /><br/>
      <strong>06 · 仰望春天的天窗 / SPRING APERTURE</strong><br/>
      <code>inner_glow</code> × <code>stepped</code><br/>
      <sub>纯蓝晴空 → 樱枝向内生长 → 手绘花瓣勾线成簇绽放 → 磨砂粉晕盛开 + 28 片落樱</sub>
    </td>
  </tr>
</table>

### 模式 A 8 阶段动态生长过程全景（`0.25s → 8.97s`）

![8 阶段动态生长过程全景](docs/demos/growth_6_frames.jpg)

### 模式 A 6 张定格海报母版画廊

![6 张定格海报母版画廊](docs/demos/showcase_6.jpg)

---

## 核心特性

### 模式 A：艺术与前卫动态海报（21 视觉引擎 × 8 套排版 × 纯本地零 API）
- **v5.4 新增 7 套前卫光学/物理引擎**：`acid_chrome`（酸性液化 + 铬银轮廓 + Y2K 星芒）、`aura_diffusion`（光晕同心环与流体弥散色云，`variant: "aura" | "mesh"`）、`holographic`（真实薄膜光学干涉虹彩镭射）、`liquid_chrome`（2.5D 平滑球面液态水银 MatCap）、`parametric`（24 层抗锯齿算法等高曲面与建筑波浪格栅）、`thermal_scan`（FLIR Ironbow/Plasma 红外热传导 + 等温线 + 温标尺）、`xray_scan`（通透钴青软组织 + 手术白内部骨架放射显影）。
- **14 种经典纯艺术媒介**：`flat_graphic`（钢笔勾线 → 三遍水粉晕染 → 活水扫光）、`risograph`（透视爆破 → 三色实体滚筒套印）、`crayon_pastel`（逐笔炭笔速写 → 双遍蜡笔涂色沸腾）、`inner_glow`（枝干向内生长 → 花瓣绽放 → 磨砂内发光与落樱）、`stipple_glow`（夜水涟漪 → 星尘凝聚）、`silhouette`（落日熔入星夜 → 点亮原图真实窗灯 → 升月流星）、`lineart`、`glow`、`burn`、`cutout` 及保真电影风。

### 模式 B：蒙版视界海报（6 大蒙版引擎 × 4 套景深/花字排版 × VidMuse 双段接力 I2V）
- **六大视觉引擎**：`prism_halo`（暗棚 3D 雕塑流彩光环 + 逐帧实时前景遮挡压字）、`geo_slice`（几何时空多气候切片 + 逆向旋转星轨双环）、`neg_frame`（红外赤红动态残影 + PS 8 锚点取景窗 + 连通域破框景深与霓虹描边）、`eclipse_cut`（血红圆月 → 金日昼夜跃迁）、`wire_portal`（3D 透视白线框双态视界）、`beat_assemble`（暗场平滑建筑分块双光舞台）。
- **无字底板进 AI + 双层 SHA-1 缓存**：通过本机 `vidmuse` CLI 调用 **Seedream 5.5** 链式首尾帧形态重绘与 **Seedance 2.5 Flash** 首尾帧图生视频，后置 Playwright 2× 超清矢量排版 1:1 原生帧率叠合；自动缓存重绘底板与视频，改文案/改版式/改图形均为 **0 积分**；未登录 `vidmuse` 时可设 `i2v.enabled: false` 走纯离线丝滑兜底。

---

## 快速开始

安装完成后，在支持 Agent Skills 的对话中直接发一张照片：

- **默认艺术动态海报（模式 A）**：
  > 用 `maoyu-photo-dynamic-poster` 把这张照片做成动态海报。
- **蒙版视界海报（模式 B）**：
  > 用 `maoyu-photo-dynamic-poster` 把这张照片做成**蒙版视界海报**（先原图变海报，再做大胆的图生视频蜕变）。

也可以直接通过 CLI 驱动底层引擎：

```bash
# 1. 分析照片遮罩与预览图（--mode art 生成 4x4 艺术预览；--mode mask 生成 4x2 蒙版预览）
python3 skills/maoyu-photo-dynamic-poster/scripts/dynposter.py analyze photo.jpg --work ./out/demo_work
python3 skills/maoyu-photo-dynamic-poster/scripts/dynposter.py analyze photo.jpg --mode mask --work ./out/mask_work

# 2. 0 积分静帧母版预检（约 4~8 秒，核对构图、遮罩与文字避让）
python3 skills/maoyu-photo-dynamic-poster/scripts/dynposter.py render spec.json --still

# 3. 渲染完整 1080x1440 动态海报 MP4 + 8 格动态演化质检图
python3 skills/maoyu-photo-dynamic-poster/scripts/dynposter.py render spec.json

# 4. 拼接多条动态海报为展示合集（自动统一帧率与分辨率）
python3 skills/maoyu-photo-dynamic-poster/scripts/dynposter.py concat 01.mp4 02.mp4 03.mp4 --out collection.mp4
```

详细配置字段参考：[skills/maoyu-photo-dynamic-poster/references/spec.md](skills/maoyu-photo-dynamic-poster/references/spec.md)  
模式 A 视觉体系：[skills/maoyu-photo-dynamic-poster/references/style-dna.md](skills/maoyu-photo-dynamic-poster/references/style-dna.md)  
模式 B 蒙版视界 DNA：[skills/maoyu-photo-dynamic-poster/references/mask-cinema-dna.md](skills/maoyu-photo-dynamic-poster/references/mask-cinema-dna.md)

## 运行环境依赖

- **操作系统**：macOS（主体抠图调用原生 Apple Vision Framework，首次运行由 `swiftc` 自动编译缓存至 `~/.cache/photo-dynamic-poster/`；无 Swift 环境时自动降级为对比度主体分割）
- **Python 3.10+**：
  ```bash
  pip install numpy opencv-python Pillow playwright
  playwright install chromium
  ```
- **FFmpeg**：用于 H.264 MP4 编码与合集拼接（`brew install ffmpeg`）
- **可选（模式 B AI 图生视频）**：本机已登录的 `vidmuse` CLI（用于 Seedream 5.5 关键帧重构与 Seedance 2.5 首尾帧图生视频；不启用或离线时自动走本地丝滑兜底）

## 仓库结构

```text
maoyu-photo-dynamic-poster/
├── LICENSE
├── README.md                             # English README
├── README_zh.md                          # 简体中文 README
├── docs/
│   └── demos/                            # README 展示用动图与全景图（不随 skills 安装下载）
└── skills/
    └── maoyu-photo-dynamic-poster/
        ├── SKILL.md
        ├── references/
        │   ├── mask-cinema-dna.md        # 模式 B：蒙版视界三阶段接力与 6 大引擎 DNA
        │   ├── spec.md                   # 双模式完整 spec.json 字段参考
        │   └── style-dna.md              # 模式 A：21 种经典艺术与前卫美学媒介 + 8 套排版 DNA
        └── scripts/
            ├── dynposter.py              # 双模式统一 CLI 与模式 A 渲染引擎
            ├── avant_treatments.py       # v5.4 新增 7 套纯离线前卫美学视觉引擎（17 套色板）
            ├── mask_cinema.py            # 模式 B 蒙版视界引擎（星轨/破框/实时景深/三阶段接力）
            ├── vidmuse_i2v.py            # VidMuse CLI 异步封装（Seedream 5.5 + Seedance 2.5 + SHA-1 缓存）
            ├── typeset.py                # Playwright 2x 超清矢量排版引擎
            └── segment.swift             # macOS Apple Vision 主体分割器
```

## License

MIT License. See [LICENSE](LICENSE) for details.
