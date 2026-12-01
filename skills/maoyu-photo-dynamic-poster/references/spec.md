# spec.json 字段参考（v5.4：21 套模式 A 引擎 + 6 套模式 B 蒙版引擎 × 双语排版）

```jsonc
{
  "photo": "照片路径（绝对路径或相对 spec）",       // 必填
  "out": "../output/name.mp4",
  "treatment": "flat_graphic|risograph|crayon_pastel|stipple_glow|inner_glow|lineart|cutout|silhouette|glow|burn|acid_chrome|aura_diffusion|holographic|liquid_chrome|parametric|thermal_scan|xray_scan|selective_depth|editorial_loupe|masthead_film|sticker_cinema",
  "layout": "masthead|transit|stepped|split|corners|bigtype|serif|swatch",
  "palette": "flat_crimson",                       // 预设名 | "auto" | {"preset":"...","accent":"#..."}
  "ink": "#f5f1e8",                                // 文字色，省略自动
  "subject": {"box":[x0,y0,x1,y1], "polarity":"dark|bright", "source":"auto|foreground|person|contrast|none", "mask":"path.png"},
  "focus": [0.5, 0.5],
  "duration": 9, "fps": 30, "seed": 7,
  "timeline": {"card":0.45,"visual":0.85,"g1":0.75,"g2":1.35,"g3":1.95,"m0":0.85,"m1":8.60},
  "type_reveal": "cut|fade",
  "params": {},
  "audio": "music.mp3",
  "text": { ... }
}
```

## 21 种模式 A treatment 与专属 params（全艺术与先锋系内置 4 阶段动态生长/现场绘制过程）

| treatment | 类别与动态生长过程 | 默认 layout / palette | 专属 `params` |
|---|---|---|---|
| `flat_graphic` | **艺术插画**：空白纸→地标向外现场钢笔勾线→冷色阴影/金赭墙面/赤陶屋顶三遍水粉分色晕染→水面波纹+压克力扫光 | `stepped` / `flat_crimson` | `draw_origin`（线稿起笔中心 `[x,y]`）、`water_y`（水面波纹起始高度 0~1）、`hero_box`、`bg_word`、`edge_lo/hi`、`line_px`、`outline_alpha`、`top_vig/bot_vig/vig_strength` |
| `risograph` | **艺术版画**：空白棉纸→从消失点爆破射出蓝墨透视线框→克莱因蓝/荧光珊瑚/日晒金三道实体滚筒逐版套印 + 6fps 纸纹抖动 | `transit` / `riso_klein` | `vanishing_point`（透视爆破中心 `[x,y]`）、`dot_pitch`（默认 5.5）、`top_clean`、`bot_clean`、`accent_boxes`、`gold_boxes` |
| `crayon_pastel` | **艺术手绘**：空白水彩纸→OpenCV 真实轮廓逐笔炭笔速写→暖色/冷色两遍斜向之字形蜡笔涂色→6fps 手绘线沸腾 | `swatch` / `crayon_warm` | `isolate_subject`、`pigment_sat`、`preserve_small_text`、`edge_px` / `edge_lo` / `edge_hi` |
| `stipple_glow` | **艺术光绘**：漆黑夜水→同心发光涟漪荡开→荧光星尘与轮廓波浪式凝聚→活水波纹倒影 + 萤火粒子升腾 | `corners` / `stipple_blue` | `anchor`（涟漪与波浪扩散中心 `[x,y]`）、`water_y`（倒影水波起始高度） |
| `inner_glow` | **磨砂内发光图形**：纯色晴空→边缘暗色枝干向内生长→手绘花瓣轮廓成簇绽放→磨砂内发光云雾蓬松盛开→微风摇曳 + 飘落花瓣 | `split` / `ice_glow` | `core_ratio`（中心亮白占比，默认 0.58） |
| `lineart` | **艺术线稿**：雾蓝建筑线稿 + 雨刮扫出 | `split` / `mist` | `pivot`: `[0.06, 0.95]`、`canny_lo` / `canny_hi` |
| `cutout` | 图形：实拍主体抠图 + 平涂底轻摆 | `swatch` / `auto` | `type_behind_subject`: `false` |
| `silhouette` | **图形（室外天际线）**：金橘落日晴空→天际线升起+上方桥桁/画框切入→落日熔入深蓝星夜+真实城市窗灯逐盏点亮→新月弧线升起+流星划过 | `split` / `klein` | `motion`: `sunrise\|night`、`sun_x`、`moon`: `[x,y]` |
| `glow` | 图形：深海光柱 + 发光人形 | `corners` / `abyss` | `subject_size`、`subject_x`、`subject_y`、`outro`: `hold\|dissolve` |
| `burn` | 图形：暗纸火洞烧穿 | `bigtype` / `ember` | `burn_scale`（默认 1.1） |
| `selective_depth` | 保真照片：聚光留色 + 景深大字 | `masthead` / `crimson_film` | `spotlight_box`/`spotlight_boxes`、`keep_warm`、`base_sat`、`bg_word`、`occluder` |
| `editorial_loupe` | 保真照片：局部细节放大窗 + HUD 进度条 | `transit` / `teal_cinema` | `loupes`、`hud_bar`、`top_vig/bot_vig/vig_strength` |
| `masthead_film` | 保真照片：画廊杂志头版 + 建筑画窗 | `masthead` / `gallery_white` | `photo_rect`、`photo_focus`、`photo_sat`、`selective_warm` |
| `sticker_cinema` | 保真照片：电影调色 + 阶梯色块贴纸 | `stepped` / `slate_hud` | `bg_word`、`base_sat`、`exposure`、`contrast` |
| `acid_chrome` | **先锋·酸性设计**：Y2K 网格→铬银线框→液化荧光撞色→旋转星芒扫光 | `stepped` / `acid_lime` | `warp`（液化波浪强度，默认 `1.0`）；色板 `acid_lime` / `acid_cyber` |
| `aura_diffusion` | **先锋·光晕/弥散美学**：流体色云→柔焦光雾→同心能量光环 | `serif` / `aura_dream` | `variant`（`"aura"` 光晕轮廓 \| `"mesh"` 极柔流体弥散）；色板 `aura_dream` / `aura_peach` / `aura_jade` |
| `holographic` | **先锋·全息美学**：斜向镭射激活→薄膜光学干涉彩虹→棱镜焦散星闪 | `masthead` / `holo_noir` | —（内置真实薄膜干涉与连续倾角变色）；色板 `holo_noir` / `holo_pearl` |
| `liquid_chrome` | **先锋·液态金属**：银边凝聚→2.5D 高程隆起→影棚 MatCap 镜面水银波纹 | `masthead` / `chrome_silver` | `bump`（浮雕深度系数，默认 `1.0`）；色板 `chrome_silver` / `chrome_gold` / `chrome_rose` |
| `parametric` | **先锋·参数化设计**：坐标网格→主曲率骨架→24 层拓扑等高丝带与肋片波浪 | `transit` / `param_blueprint` | `bands`（等高线层数，默认 `24`）；色板 `param_blueprint` / `param_ivory` / `param_obsidian` |
| `thermal_scan` | **先锋·热成像美学**：红外激光扫描→铁红/等离热扩散→等温线+测温准星色条 | `bigtype` / `thermal_iron` | —（内置 FLIR 铁红 `thermal_iron` / 等离 `thermal_plasma` 与峰值追踪准星） |
| `xray_scan` | **先锋·X光透视艺术**：观片灯箱曝光→冷青半透明组织+内构脉络白光透显 | `corners` / `xray_cobalt` | —（内置钴蓝 `xray_cobalt` / 银盐 `xray_silver` 与胶片毫米刻度） |

## 8 套 layout 专属 text 字段

- 通用字段：`title_en`、`title_cn`、`kicker`、`code`、`year`、`bl_cn`、`sub_en` (`[3]`)、`sub_cn` (`[2]`)、`foot_cn` (`[2]`)、`body_en`、`mark`
- `masthead`：`title_en`（满宽古典衬线）、`title_cn`、`sub_en[0..2]`、`sub_cn[0]`、`year/code/mark`、`foot_cn[0..1]`、`badge_l`、`badge_r`（底部左右圆圈徽章）
- `transit`：`title_en`、`arrow_cn`（带 `→` 的主标）、`kicker/code`、`num_a/num_b`、`bl_cn`、`pills`（最多 3 个胶囊标签）、`sub_cn[0..1]`、`sub_en[0..1]`、`foot_cn[0]`
- `stepped`：`title_en`（顶部巨型压缩英文）、`title_cn`、`steps`（3~4 个阶梯高亮色块词）、`step_pos`（`[x,y]` 起始坐标）、`step_bg`、`step_ink`、`step_tag`（红色/强调色小标）、`sub_en[0..1]`、`sub_cn[0..1]`、`bl_cn`、`words[0..1]`
- `split` / `corners` / `bigtype` / `serif` / `swatch`：沿用原字段。

## 配色预设（`PRESETS`）

- 纯艺术插画/版画/手绘系：`flat_crimson`（奶油墙+墨蓝+绯红金）、`flat_matcha`（抹茶青柠扁平）、`riso_klein`（棉纸+克莱因蓝+珊瑚红+明黄）、`riso_forest`（棉纸+松林绿+橘红+钴蓝）、`crayon_warm`（暖冷压水彩纸+暗红点缀）、`stipple_blue`（深夜绒蓝点阵光晕）
- 内发光系：`ice_glow`（冰蓝弥散）、`warm_glow`（暖金弥散）、`crimson_glow`（绯红弥散）
- 图形系：`mist`、`sky`、`klein_flat`、`cream`、`lime`、`lilac`、`noir`、`klein`、`dusk`、`abyss`、`violet`、`ember`
- 保真照片系：`crimson_film`（冷暗电影+红金聚光）、`teal_cinema`（青蓝纪实）、`slate_hud`（冷灰蓝 HUD）、`sepia_film`（暖棕胶片）、`gallery_white`（画廊米白纸）、`gallery_dark`（美术馆黑纸）

---

## 模式 B：蒙版视界海报（`mode: "mask"` · v5.0 Seedream 5.5 形态重构 + Seedance 2.5 首尾帧 + 破框/星轨矢量排版）

当 `spec.json` 设置 `"mode": "mask"`，或 `treatment` 为以下 6 种之一时，引擎自动切入 `1080×1440` 全屏满画幅蒙版视界模式（详见 [mask-cinema-dna.md](mask-cinema-dna.md)）：

```jsonc
{
  "photo": "照片路径",
  "mode": "mask",
  "treatment": "geo_slice|eclipse_cut|neg_frame|wire_portal|beat_assemble|prism_halo",
  "layout": "editorial_depth|portal_skew|frame_noir|dominion_split",
  "palette": "season_cut|crimson_eclipse|crimson_noir|cyber_emerald|neon_arcade|iridescent_noir|dominion_red",
  "i2v": {
    "enabled": true,                        // true=调用本机 vidmuse；false=纯本地丝滑离线兜底
    "pipeline": "auto",                     // "auto" | "live_bg"（逐帧实时蒙版） | "styled_plate"（保留完整 AI 超现实光影+矢量图形排版）
    "model": "seedance-2.5-flash",          // 视频模型（720p 15积分/s）
    "keyframes": "first_last",              // "single" | "first_last"（设了 reimagine_end 自动切 first_last！）
    "act1_from": "raw",                     // "raw"（原图直接活体建构）| "styled"（先 3s 原图成稿海报让观众反应，再图生视频蜕变，如 2D→3D！）
    "step1_dur": 3.0,                       // act1_from="styled" 时第一步原图变海报的时长（秒）
    "act1_duration": 4,                     // 可选：接力第一段 [K0/P_step1 -> K1] 时长（4..6s），彻底消除 2D 叠化重影！
    "act1_prompt": "...",                   // 可选：第一段物理蜕变提示词（如 2D 唐卡真实立体浮雕化为 3D 暗棚雕塑，零重影衔接第二段）
    "duration": 5,                          // 第二段 [K1 -> K2] 高潮时长（4..15s，总成片约 9s）
    "resolution": "720p",
    "reimagine_model": "bytedance/seedream/v5.5", // 仅 3 积分/张（1080p）！
    "reimagine_start": "...",               // 可选：大胆重绘首帧（如 2D→3D雕塑/白裙→红绸，严禁含文字）
    "reimagine_end": "...",                 // 可选：以首帧为基准链式重绘终态（强手势/展翅/液态流金/超现实入侵），锁死机位与人脸！
    "prompt": "Locked static tripod camera, zero camera shake, zero zoom, strictly zero text...（大胆动作/衣袂/物件爆发导演指令）"
  },
  // "source_video": "existing_i2v.mp4",    // 可选：直接复用已有 MP4 跳过 AI 调用
  "params": {},
  "text": { ... }
}
```

> **双层 SHA-1 本地缓存**：Seedream 5.5 关键帧缓存在 `<work>/reimagine_cache/`，Seedance 2.5 视频缓存在 `<work>/i2v_cache/`。微调 `text`、`layout`、图形参数或重渲染排版 **0 积分复算**；跑 `--still` 同样 **0 积分**。

| treatment | 默认 layout / palette | 默认 I2V 管线 | 专属 `params` |
|---|---|---|---|
| `geo_slice` | `editorial_depth` / `season_cut` | `live_bg`（做超现实重绘时推荐 `styled_plate`） | `cx`、`cy`、`cr`（圆环中心与半径）、`kinetic_ring`（默认 `true`，开启逆向旋转星轨双环+扫光彗星） |
| `eclipse_cut` | `editorial_depth` / `crimson_eclipse` | `styled_plate` | `sun_x`、`sun_y`、`sun_r`、`vector_wire`（默认 `true`） |
| `neg_frame` | `frame_noir` / `crimson_noir` | `live_bg` | `portal_box`（`[x0,y0,x1,y1]`）、`breakout`（默认 `true`，高光翅膀/水花/衣袖真实冲破白色 PS 边框！）、`breakout_lum`（默认 `0.70`）、`neon_trail`（默认 `true`，破框边缘霓虹流光描边） |
| `wire_portal` | `portal_skew` / `cyber_emerald` | `live_bg` | —（3D 透视呼吸线框 + 青绿↔洋红活体彩界） |
| `beat_assemble` | `portal_skew` / `neon_arcade` | `live_bg` | —（暗场 6 块活体视窗平滑滑入 + 双聚光锥 + 暖霓虹点亮） |
| `prism_halo` | `dominion_split` / `iridescent_noir` | `styled_plate` | `keep_subject_color`、`ring_tilt`、`ring_height`、`kinetic_ring`（默认 `true`，叠加立体星轨旋转光弧 + 暗棚逐帧实底前景遮挡压字） |

### 蒙版模式 4 套版式专属 `text` 字段

- 通用：`title_en`（景深大标）、`script_en`（撞色手写花字）、`title_cn`（中文主标）、`sub_en`、`sub_cn`、`kicker`、`code`、`tag_l`（左下比例微数据，默认 `"45%\n30%\n20%\n5%"`）、`foot_en`、`foot_cn`
- `frame_noir` 额外支持：`vert_l`（左上竖排大宋体）、`vert_r`（右下竖排大宋体）
- 蒙版配色预设：`season_cut`、`crimson_eclipse`、`crimson_noir`、`cyber_emerald`、`neon_arcade`、`iridescent_noir`、`dominion_red`
