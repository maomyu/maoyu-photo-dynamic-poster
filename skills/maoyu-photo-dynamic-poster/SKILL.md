---
name: maoyu-photo-dynamic-poster
description: 双流派照片动态海报视频生成技能（1080×1440 MP4）：【模式A·艺术动态海报（默认）】3:4浮框+21种艺术与先锋美学媒介（含酸性/光晕弥散/全息/液态金属/参数化/热成像/X光）与4阶段现场绘制生长；【模式B·蒙版视界海报】全屏满幅+调用 vidmuse CLI 接力图生视频/首尾帧让人物景物真实活起来，再叠加6大几何蒙版与超清矢量排版（丝滑零卡顿）。当用户说「做动态海报」「随手拍变海报」时默认走模式A；当用户说「蒙版海报」「蒙版视界」「蒙版动态海报」「时空切片海报」「图生视频海报」时使用模式B。
---

# 随手拍动态海报 & 蒙版视界海报（v5.4 双流派融合引擎）

一张照片 → 一条 `1080×1440` 竖版动态海报视频 + 静帧 + 海报卡 PNG + 8 阶段动态质检图。引擎位于 `scripts/`（`dynposter.py` + `avant_treatments.py` + `typeset.py` + `mask_cinema.py` + `vidmuse_i2v.py`），风格依据在 [references/style-dna.md](references/style-dna.md) 与 [references/mask-cinema-dna.md](references/mask-cinema-dna.md)，字段配置在 [references/spec.md](references/spec.md)。

## 第 0 步：识别流派模式（清晰区隔，严禁混用）

| 用户触发说法 | 启用模式 | 画布与核心美学 | 引擎参数 |
|---|---|---|---|
| **「做动态海报」「随手拍变海报」「艺术动态海报」**（默认，未指定流派时） | **模式 A：艺术动态海报**（纯离线零 API） | 原图铺底 + 居中 `900×1200` 3:4 艺术画框；整图艺术与先锋美学转译（水粉/孔版/蜡笔/内发光/点阵/剪影 + 酸性/光晕弥散/全息/液态金属/参数化/热成像/X光）+ 空白纸 `0%→100%` 4 阶段现场绘制与自然生长 | 默认 `mode: "art"`（21 种 `treatment` × 8 套 `layout`） |
| **「蒙版海报」「蒙版视界」「蒙版视界海报」「蒙版动态海报」「时空切片海报」「图生视频海报」** | **模式 B：蒙版视界海报**（全屏满幅混合 I2V） | **`1080×1440` 全屏满画幅**（无外围相框）；**接力首尾帧三幕架构（`K0原图 → K1建构终态 → K2高潮爆发`）：第一段先在原图建构蒙版与超清排版，再由 Seedance 2.5 从原图物理蜕变并逐层衔接，第二段以 `K1==K1` 无缝承接高潮大爆发 + 破框/星轨超清矢量排版**，零叠化重影、原生 24fps 丝滑零卡顿 | `mode: "mask"` + `i2v.enabled: true`（支持 `act1_from` + `act1_prompt` + `reimagine_start` / `reimagine_end` 接力首尾帧） |

**三条最高铁律：**
1. **先读照片母题，绝不机械套模版**：看懂照片里的真实故事、负空间窗口、地标中心与主体轮廓，定制专属媒介、配色世界、版式与文案。
2. **模式 B 创意与人物动态必须大胆（禁止保守微动，禁止卡顿抽搐）**：不要只写「轻微眨眼 / 水面轻晃」，要敢于用 `reimagine_start` / `reimagine_end`（Seedream 5.5，仅 3 积分/张）配合 Seedance 2.5 首尾帧做**真正大胆的物理蜕变**：人物主动抬手/转头/推镜/结印/展翅跃起、衣服材质与大摆在烈风中翻涌或蜕变为液态鎏金/绯红绸缎、建筑与街景被超现实物件入侵（发光巨月/水母群/水族馆瀑布/旋转摩天轮）、再叠加**破框景深与旋转星轨动态图形**！全程保持无字进 AI + 后置矢量排版锁帧 + 原生 24fps 丝滑播放。
3. **静帧先验、双层缓存省积分**：模式 B 先跑 `--still`（0 积分）敲定版式文案，再跑完整重绘+I2V 渲染；`reimagine_cache/` 与 `i2v_cache/` 均按 SHA-1 自动缓存，微调排版与图形绝不重复扣费。

## 依赖

- macOS（主体抠图走 Apple Vision，首次运行自动用 `swiftc` 编译缓存于 `~/.cache/photo-dynamic-poster/`）
- Python 3.10+：`numpy`、`opencv-python(-headless)`、`Pillow`、`playwright`（并已 `playwright install chromium`）
- `ffmpeg`；字体用 macOS 系统自带字体（PingFang SC / Songti SC / Helvetica Neue / Avenir Next / DIN Condensed / Didot / Snell Roundhand / Iowan Old Style / Rockwell）
- 模式 B 图生视频：本机已登录的 **`vidmuse` CLI**（如未登录或用户指定离线模式，可将 `i2v.enabled` 设为 `false` 走纯本地丝滑兜底）

## 流程

`S=<本技能目录>/scripts/dynposter.py`。输出默认放用户工作区（不要写进技能目录）。

### 1. 真正看懂照片（创意导演环节，禁止跳过）

先用肉眼仔细观察原图，回答 4 个问题再动手：
1. **方向、焦点与负空间窗口**：图片是否横置？`focus: [fx, fy]` 放哪能避开文字压主体？原图有没有天然负空间可直接作为排版舞台？
2. **核心叙事元素与动态导演设计**：
   - 模式 A：找出最适合作为**动态生长起点**的几何坐标（如 `draw_origin`、`vanishing_point`、`water_y`、`anchor`）。
   - 模式 B：构思**主体与环境如何真实活起来**——写一段锁定静态机位（`Locked static tripod camera, zero camera shake, zero zoom, zero text`）的精准图生视频提示词：人物如何微笑/眨眼/轻转头/扬起衣袂发丝、神像或雕塑的火焰/莲瓣/丝带如何流动、水面/海港/天鹅/游船/云层如何连续律动。
3. **选视觉语言与管线**：
   - 模式 A 优先纯艺术转译（`flat_graphic`、`risograph`、`crayon_pastel`、`stipple_glow`、`inner_glow`、`silhouette`、`lineart`）；仅在用户明确要求保留实拍质感时用保真照片派。
   - 模式 B 按画面题材从 6 大蒙版引擎选择（自动匹配最优 `live_bg` 或 `styled_plate` 混合管线）。
4. **遮罩进阶技巧**：若自动抠图（Vision/contrast）在花枝、树冠等复杂镂空前景上漏抠，**直接按 CIE LAB / HSV 色度差生成精准灰度遮罩 PNG**，通过 `"subject": {"mask": "path.png"}` 传入。

### 2. 分析与遮罩检查

```sh
# 模式 A（默认艺术动态海报，输出 4x4 previews.jpg）
python3 $S analyze <照片> --work <工作区>/output/<名字>_work [--focus fx fy]

# 模式 B（蒙版视界海报，输出 4x2 previews_mask.jpg）
python3 $S analyze <照片> --mode mask --work <工作区>/output/<名字>_work [--focus fx fy]
```

**必须打开 `previews.jpg`（或 `previews_mask.jpg`）查看**。遮罩不准时用 `--box x0 y0 x1 y1`（可选 `--polarity dark|bright`）或自定义色度 `mask` PNG 修正。

### 3. 选配流派视觉 × 版式 × 定制色板

#### 模式 A（默认）：艺术动态海报（21 种视觉媒介 × 8 套版式，纯离线零 API）

| 照片类型 | 首选艺术媒介 treatment（内置 4 阶段物理生长） | 推荐 layout | 配色建议（支持 `{"preset":..., ...}` 自由定制） |
|---|---|---|---|
| 建筑/海港/招牌/色块明快的实拍 | `flat_graphic`（勾线→三遍水粉→波纹扫光） | `split` / `stepped` | `flat_crimson` / `flat_matcha` / 定制地中海赤陶 |
| 一点透视街景/细节丰富的课堂现场 | `risograph`（透视线框爆破→三色实体滚筒套印） | `transit` / `masthead` | `riso_klein` / `riso_forest` |
| 静物/水果/画框/路牌/宠物 | `crayon_pastel`（逐笔炭笔速写→双遍蜡笔涂色沸腾） | `swatch` / `corners` | `crayon_warm` |
| 水面/动物/夜间光影/氛围感场景 | `stipple_glow`（涟漪荡开→星尘凝聚→活水波纹） | `corners` / `serif` | `stipple_blue` / 定制翡翠月夜 |
| 花卉/枝叶天窗/优雅独立物件 | `inner_glow`（枝干生长→手绘花瓣→磨砂绽放落樱） | `stepped` / `split` | `ice_glow` / `warm_glow` / 定制樱粉晴空 |
| 室外大天空/桥桁/地平线剪影 | `silhouette`（落日→天际线切入→窗灯星夜→升月流星） | `serif` / `split` | `dusk` / `klein` |
| 建筑线条极简/雨天窗景 | `lineart`（雾蓝发光线稿+雨刮） | `split` / `corners` | `mist` |
| 孤立人物 / 炙热情绪概念 | `glow` / `burn` | `corners` / `bigtype` | `abyss` / `ember` |
| **先锋潮流 / Y2K 酸性液化视觉** | **`acid_chrome`**（酸性网格→铬银线框→液化荧光撞色→旋转星芒） | `stepped` / `transit` | `acid_lime` / `acid_cyber` |
| **情绪光晕 / 弥散流体渐变美学** | **`aura_diffusion`**（流体弥散色云→柔焦光雾→同心能量光环，支持 `variant: "aura"\|"mesh"`） | `serif` / `swatch` | `aura_dream` / `aura_peach` / `aura_jade` |
| **未来镭射 / 虹彩全息薄膜质感** | **`holographic`**（镭射扫光→薄膜光学干涉彩虹→棱镜焦散星闪） | `masthead` / `corners` | `holo_noir` / `holo_pearl` |
| **雕塑感人像 / 器物 / 未来液态金属** | **`liquid_chrome`**（水银边缘汇聚→2.5D 高程浮雕隆起→镜面镀铬反射流波） | `masthead` / `bigtype` | `chrome_silver` / `chrome_gold` / `chrome_rose` |
| **建筑 / 山海 / 算法拓扑参数化美学** | **`parametric`**（图纸网格→主曲率等高线→24层拓扑曲面与参数肋片波浪） | `transit` / `stepped` | `param_blueprint` / `param_ivory` / `param_obsidian` |
| **红外热力科幻 / 生命体温感知** | **`thermal_scan`**（红外激光扫描→铁红/等离热扩散→等温线与测温准星色条） | `bigtype` / `corners` | `thermal_iron` / `thermal_plasma` |
| **植物脉络 / 羽翼 / 器物 X 光透视艺术** | **`xray_scan`**（观片灯箱曝光→冷青半透明组织+内构骨骼白光透显） | `corners` / `bigtype` | `xray_cobalt` / `xray_silver` |
| 明确需要保留真实实拍质感时 | `selective_depth` / `editorial_loupe` / `masthead_film` / `sticker_cinema` / `cutout` | `masthead` / `transit` / `stepped` / `swatch` | `crimson_film` / `teal_cinema` / `gallery_white` |

#### 模式 B（`mode: "mask"`）：蒙版视界海报（VidMuse 图生视频 + 超清矢量排版，详见 [references/mask-cinema-dna.md](references/mask-cinema-dna.md)）

| 照片类型 | 首选蒙版引擎 `treatment` | 默认 I2V 管线 | 推荐 `layout` / `palette` |
|---|---|---|---|
| 风景/海港/山海/全景建筑 | `geo_slice`（圆环+斜切 4 时空气候实时同步活体切片） | `live_bg`（原图生视频→逐帧实时切片调色） | `editorial_depth` / `season_cut` |
| 建筑天际线/强轮廓/暗夜主题 | `eclipse_cut`（血红圆月→金日首尾帧活体流变+暖窗） | `styled_plate`（支持 `keyframes: "first_last"`） | `editorial_depth` / `crimson_eclipse` |
| 动物/人物行走/街头动态主体 | `neg_frame`（外部红外残影+中央 PS 锚点活体高清取景窗） | `live_bg`（原图生视频→窗内外同步动态） | `frame_noir` / `crimson_noir` |
| 现代立面/街景/器物局部 | `wire_portal`（冷灰活体实拍中展开 3D 线框彩界） | `live_bg` | `portal_skew` / `cyber_emerald` |
| 建筑网格/夜景/强结构画面 | `beat_assemble`（暗场平滑滑入分块活体视窗+双聚光锥） | `live_bg` | `portal_skew` / `neon_arcade` |
| 人像/雕塑/神像/唐卡/动物特写 | `prism_halo`（暗棚主体+3D流彩光环活体动效+实时景深压字） | `styled_plate`（暗棚实时逐帧主体遮挡压字） | `dominion_split` / `iridescent_noir` |

多张照片批量出图时，保证每张都有专属的 `treatment + layout + palette` 与定制动作提示词，**绝不重复套用**。

### 4. 写文案、静帧打磨（0 积分预检）

- 按 `style-dna.md` 第 4 节或 `mask-cinema-dna.md` 写文案；如含品牌/产品信息，融入展览档案式元信息与克制诗意短句。
- **先出静帧（约 4 秒，模式 B `--still` 不调用 VidMuse、零积分消耗）**，并**打开 `*.card.png` 逐一检查**文字避让、对比度、边距与配色：

```sh
python3 $S render spec.json --still
```

### 5. 出完整成片、配乐与全帧终检

```sh
python3 $S render spec.json                 # 完整成片（模式 B 自动调用 vidmuse 并本地缓存，再 1:1 叠合超清排版）
python3 $S concat a.mp4 b.mp4 --out 合集.mp4  # 合集拼接（自动统一帧率与 1080x1440 分辨率）
```

- **配乐与速度匹配**：给合集配纯伴奏时，先测伴奏的连续无断口乐句时长并标准化至 `-14 LUFS`。
- **交付前必须打开 `*.frames.jpg`（8 格均匀覆盖首尾帧）**：
  - 模式 A：确认能一眼看出 0%→100% 现场绘制与自然生长过程；
  - 模式 B：确认主体/景物姿态或光影在 8 帧间有真实、连续、丝滑的活体演化，且所有中英文矢量排版 100% 锐利无变形、无遮脸压主体，再向用户汇报 clickable `file://` 链接与创意构思。
