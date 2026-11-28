# 70 · 硬质量线：不许大片空白，不许粗糙建模

两条都是**可测量的**，不靠感觉。检查不过 → 直接 FAIL，不进评分。

## 1. 空白（`scripts/check_frame.py`）

指标（**blank 是主判据**：距最近结构边 > 7px 的面积占比。低多边形/平涂到处低方差，但那是风格，不是空白——所以不用「低方差」判空白）：

| 指标 | 含义 | FAIL | WARN |
|---|---|---|---|
| `blank` | 半径 7px 内没有任何结构边的像素占比 | > 0.42（stylized）/ > 0.34（realistic） | > 0.32 / > 0.24 |
| `cell_max` | 3×3 九宫格里最空一格的 blank 占比 | > 0.92 | > 0.80 |
| `edge` | 平均梯度幅值（细节量） | < 0.006 / < 0.012 | < 0.010 / < 0.018 |
| `colors` | 5bit/通道量化后的不同颜色数 | < 150 / < 600 | < 350 / < 1200 |
| `content_bbox` | 非背景内容的包围盒占屏比 | < 0.40 | < 0.55 |
| `brightness` | 平均亮度 | < 0.03（黑屏） | — |
| `low_var` | 4px 块标准差 < 3/255 的占比（**诊断用，不判**） | — | — |

`--kind ui` 跳过 `content_bbox`。`--style realistic|stylized|minimal` 切换整套阈值（默认 stylized）。

**本机标定实测**（做参考）：细节充足的低多边形场景 blank ≈ 0.17–0.31、edge ≈ 0.0085–0.0158；纯渐变天空 blank 0.95；纯色 1.00；黑屏 1.00 + brightness 0。

用法：

```bash
python scripts/check_frame.py shot.png                       # 单帧
python scripts/check_frame.py evidence/*.png --json out.json  # 批量
python scripts/check_frame.py --seq frames/ --still 1.2      # 序列：检静止/黑屏
python scripts/check_frame.py --calibrate ref.png            # 只打指标，给定风格先标定
python scripts/check_frame.py shot.png --style realistic --kind ui
```

**补空白的正确做法**（不是加暗角）：

1. 天空：渐变 + 云层/星/光晕，至少 2 层。
2. 地面：材质变化（湿痕/裂纹/落叶/碎石）+ 边缘过渡。
3. 中景：剪影层（山脊/建筑群/树线），给纵深。
4. 前景：15–25% 画面有遮挡物（草/柱/栏），破开平面。
5. 边角：UI 信息或装饰元素，避免四角全空。
6. 空气感：雾/体积光/粒子（少量，每秒 15–40 个）。

## 2. 粗糙建模（`scripts/check_mesh.py`，Blender 内跑）

| 指标 | FAIL | 说明 |
|---|---|---|
| `primitive_only` | 对象名 `Cube.*/Sphere.*/Cylinder.*` 且无修改器无编辑历史 | 「方块人」判定 |
| `nonmanifold_edges`（可见件） | > 0 | 破面/漏光 |
| `uv_layers` | 0 | 无 UV 无法贴图 |
| `materials` | 0 或全部 default | 无材质 |
| `texel_density` | < `--texel-min` 的 60% | 贴图被拉伸 |
| `tris` | < `--min-tris`（按屏幕占比算） | 细节不足 |
| `ngons_over_5` | > 8% 面 | 细分/导出易崩 |
| `scale_applied` | 非 1,1,1 且无理由 | texel/物理错 |
| `lod_levels` | < 1（大场景件） | 远处也全精度 |

用法：

```bash
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b model.blend \
  -P scripts/check_mesh.py -- --min-tris 8000 --texel-min 512 --json report.json
```

屏幕占比与三角预算的换算（做参考，不是铁律）：

```
tris_min ≈ (屏幕像素覆盖 / 1000) * 1.2       # 角色近景 200k 像素 → ~240 三角起底
texel_px_per_m ≈ 屏幕像素高 / (2 * 视野内该物高度m) * 质量系数(1.0–1.5)
```

## 3. 「避免粗糙」的执行清单

1. 任何可见件必须有：倒角/切角（高光才活）、UV、非纯色材质、法线或细节层。
2. 角色必须有：剪影可辨、关节分段、衣物/配件分层、面部至少眼+口。
3. 硬表面必须有：面板线、螺栓/接缝、磨损层（edge wear）。
4. 场景必须有：3 层纵深 + 至少 2 种材质 + 至少 1 个光源变化。
5. 禁止：单一 primitive 拼装、无倒角盒子、纯色地面、纯色天空、默认字体。

## 4. 序列检查（防「能跑但死的」）

- 连续 1.2s 帧间差 < 阈值 → 判「静止」：要么是菜单（合理），要么是卡死（FAIL）。
- 整帧亮度 < 0.03 持续 > 0.5s → 黑屏 FAIL。
- 单帧闪烁（相邻帧差 > 3× 均值）→ 判抖动，检查 z-fighting / 后处理抖动。

## 5. 何时跑

| 节点 | 命令 |
|---|---|
| 每张渲染出图后 | `check_frame.py` |
| 每次导出前 | `check_mesh.py` |
| 打包后 | `check_frame.py --seq` + 跑 3 分钟录屏抽帧 |
| 审核前 | 全部 + 汇总进 `review/` |

## 1.9 别把整页截图当画框（实测踩坑 2026-11-28）

`verify.mjs` 同时产出两类 PNG：`<view>.png`（直接取 WebGL 缓冲，纯画框）与 `<view>.page.png`（整页截图，含 HUD、留白、可能含启动遮罩）。后者按画框阈值判会假 FAIL：S01 的 `orbit.page.png` 得 blank=0.744 / bri=0.048，而同一帧的画框 `orbit.png` 是 blank=0.185 PASS。

规则：**只对 `<view>.png` 跑画框门禁**；整页截图用 `--kind ui`，或根本不进 3A 评分。
