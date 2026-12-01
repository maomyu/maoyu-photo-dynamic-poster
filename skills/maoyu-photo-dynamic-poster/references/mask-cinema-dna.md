# 蒙版视界海报 DNA（`mode: "mask"` · 全屏满幅三幕融合架构 · v5.4）

与默认「模式 A：艺术动态海报（居中 3:4 浮框画布）」形成清晰双轨区隔：

| 维度 | 模式 A：艺术动态海报（默认） | 模式 B：蒙版视界海报（`mode: "mask"`） |
|---|---|---|
| 触发关键词 | 「做动态海报」「随手拍变海报」「艺术动态海报」 | **「蒙版海报」「蒙版视界」「蒙版动态海报」「时空切片海报」「图生视频海报」** |
| 画布形态 | 原图铺底 + 居中 `900×1200` 3:4 浮框画布 | **`1080×1440` 全屏满画幅**（无外围相框） |
| 视觉哲学 | 整图艺术与先锋美学转译（21 套离线视觉引擎） | **原图出发逐层建构 + 大胆超现实/形态重绘 + 几何/破框蒙版 + 景深压字多字体混搭** |
| 动态灵魂 | 柔和诗意、0%→100% 现场绘制与自然生长 | **三幕式渐进融合（第一步原图动态变成海报 → 第二步接力首尾帧物理蜕变 → 第三步高潮大爆发 + 旋转星轨/破框景深，原生 24fps 丝滑零卡顿）** |

## 0. 黄金「先成原图海报 → 再接力首尾帧爆发」架构（v5.3+ · 零重影、给观众充分反应时间）

1. **第一步（原图动态变成海报，约 3s）**：**绝不能一开场就急着跳进 AI 重绘后的新形象，否则观众来不及反应！**
   - 当主体需要大幅跨维度重构（如 2D 平面画作 → 3D 雕塑）时，设置 `"act1_from": "styled", "step1_dur": 3.0`：先 100% 像素对齐地把**原始照片**逐层做成成稿海报（入暗棚 + 景深巨字 + 3D 流彩光环 + 完整排版），让观众先充分消化「原图已经变成一张完整海报」；
   - 当第一段保持原景活体（如海港/水域）时，设置 `"act1_from": "raw"`：前 4 秒就在活体原图视频上逐层切开几何多气候切片或 PS 8 锚点取景窗与排版。
2. **第二步（接力第一段 Seedance 首尾帧 `P_step1 → K1`，4s）**：从第一步成稿底板出发，由 Seedance 2.5 **物理真实地完成形态蜕变**（彻底取代 2D 叠化，零重影）；
3. **第三步（接力第二段 Seedance 首尾帧 `K1 → K2`，5s）**：以 **`End(Seg1) === K1 === Start(Seg2)`** 像素级无缝承接高潮大爆发（抬手结印、飞帛压字、水母入侵、展翅破框），全程原生 24fps 丝滑无断层！

## 1. 四大「大胆动态」导演心法

> **核心原则**：只让人物「轻微眨眼/呼吸」、只让海面「轻轻泛波」、只在原图贴 4 块调色滤镜，完全不够大胆！真正打动人的蒙版视界海报，必须让画面在 5–6 秒内完成一次**肉眼惊艳的物理或超现实大蜕变**。

1. **人物动态够大胆（姿态突破 + 维度跃迁）**：
   - 敢改**动作与姿态**：从静坐/站立到**抬手轻推墨镜、双手起势结印、张弓引箭、挥舞法器、傲然仰首回眸**；
   - 敢改**材质与维度**：把平面画作/石膏像大胆升维为**3D 活体雕塑或流金神祇**，或从白石膏裂开烟雾蜕变为**液态鎏金战甲**（用 `reimagine_start` → 链式 `reimagine_end` 锁死面部与机位！）。
2. **衣服、羽翼与随身物件动态够炸裂**：
   - **衣物材质与形态重构**：普通素裙变深蓝月海上的**巨幅绯红绸缎大摆**并在烈风中剧烈翻涌；披帛、长发与丝带被狂风卷起飞舞；
   - **动物与物件爆发**：飞鸟/天鹅不是静静划水，而是**猛然腾水振翅高扬、双翼完全舒展、银白水花四溅如瀑**；火焰、莲瓣、金沙、霓虹丝带从指尖/羽翼边缘爆散升腾。
3. **场景与建筑敢做「超现实入侵」**：
   - 把普通建筑中庭变成**热带鱼穿梭+瀑布倾泻的水下水族馆**，或让夜空长出**发光旋转摩天轮**；
   - 把现实海港/城市变成**巨型星象血金天体升空 + 发光半透明水母与炽金天灯从发光潮汐中飞入云霄**——用 `reimagine_end`（Seedream 5.5，仅 3 积分）锁定原建筑轮廓，让 Seedance 2.5 首尾帧丝滑演绎「现实 → 超现实奇观」的真实降临！
4. **后置图形本身也要「活起来 + 破框」**：
   - **无字底板进 AI → 超清矢量排版后置锁帧**，保证每一个中英文字母 100% 锐利不变形；
   - 叠加**活体旋转星轨双环 + 扫光彗星点（`kinetic_ring: true`）**、**暗棚逐帧实时前景景深压字**（活体移动的头冠/手臂/背光实底压在巨型大标前面）、以及 **`neg_frame` 破框景深 + 羽翼霓虹轮廓流光（`breakout: true, neon_trail: true`）**——让振翅的羽翼或挥舞的衣袖直接冲破白色 PS 锚点框！

## 2. 六大蒙版视界引擎（`treatment`）

| treatment | 中文流派名 | 推荐管线与大胆玩法 | 专属动效图形 | 默认版式 / 配色 |
|---|---|---|---|---|
| `prism_halo` | **炫彩光环·雕塑景深** | `styled_plate` + `reimagine_start`（2D→3D 暗棚雕塑/换装）+ `reimagine_end`（强手势+流金/烈风衣袂+粒子爆发） | **暗棚逐帧实底前景遮挡压字** + 旋转星轨光环 | `dominion_split` / `iridescent_noir` |
| `geo_slice` | **几何时空·超现实视窗** | `styled_plate` + `reimagine_end`（现实地标→巨月/水母/水族馆/摩天轮超现实入侵）或 `live_bg` 4 气候同步流转 | 光学圆窗 + 斜切白线 + **逆向旋转星轨双环与彗星光点** | `editorial_depth` / `season_cut` |
| `neg_frame` | **负片取景窗·破框爆发** | `live_bg` + `reimagine_end`（静谧主体→猛然振翅/起跳/飞溅水花） | PS 8 锚点白框 + **`breakout` 翅膀/水花冲破边框** + 霓虹流光轮廓 | `frame_noir` / `crimson_noir` |
| `eclipse_cut` | **红月棱角·昼夜跃迁** | `styled_plate` + `keyframes: "first_last"`（血红巨月→耀金烈日+满城灯火） | 可选荧光折线 + 昼夜首尾流变 | `editorial_depth` / `crimson_eclipse` |
| `wire_portal` | **立体线框·双态视窗** | `live_bg`（冷灰实拍外框 + 3D 线框内超现实高饱和活体彩界） | 3D 透视呼吸线框 + 上升霓光粒子 | `portal_skew` / `cyber_emerald` |
| `beat_assemble` | **律动拼装·双光舞台** | `live_bg`（暗场 6 块错位活体视窗平滑滑入 + 双聚光锥 + 暖霓虹点亮） | 建筑快门网格 + 双光束舞台 | `portal_skew` / `neon_arcade` |

## 3. 八大先锋美学 AI 重绘关键词库（模式 B `reimagine_end` 联动）

在模式 B 中若想将原图用 Seedream 5.5 升级为超写实 3D 先锋质感（再接 Seedance 2.5 首尾帧大爆发），可直接选用以下英文关键词组合：
- **Acid Graphics**：`Acid Graphics, psychedelic chrome distortion, high-saturation neon lime and magenta, experimental Y2K editorial`
- **Aura & Diffusion**：`Ethereal luminous aura glow, soft diffusion gradient boundaries, dreamy pastel mist light bloom, fine frosted grain`
- **Holographic**：`Holographic iridescent rainbow foil reflection, prismatic thin-film dispersion, futuristic pearlescent caustics`
- **Liquid Chrome**：`Liquid chrome molten mercury fluid, 3D mirror metallic reflections, soft flowing silver chrome sculpture`
- **Parametricism**：`Parametric architectural topography, fluid sculptural computational curves, algorithmic extruded contour louvers`
- **Thermal Imaging**：`FLIR infrared thermography heat map, false-color ironbow thermal gradient from deep indigo to incandescent white-hot`
- **X-Ray Art**：`Museum-grade translucent X-ray radiography photography, glowing cobalt-cyan internal skeletal structure and delicate veins on black lightbox`
