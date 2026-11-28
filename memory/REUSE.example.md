> **本文件是示例版**：路径已脱敏成 `%USERPROFILE%` / `<占位>`。
> 真实清单在你自己机器上的 `memory/INVENTORY.md` —— 那份含全盘路径，**不要提交进仓库**。

# 高价值复用清单（REUSE）

> 从 `inventory.json` 里人工挑出来的「能直接省一周」的东西。每条都写清**能干什么**和**必须改什么**（delta ≥2 项，见 `references/50-resource.md`）。
> 扫于 2026-11-28（`INVENTORY.md` 有全量分布）。新增资源后重扫，再回来补这一页。

## A. 前作工程（最高优先，先看能不能直接长出来）

| 路径 | 是什么 | 能复用 | 必须改 |
|---|---|---|---|
| `%USERPROFILE%\Documents\aegis` | **AEGIS · 实时 3A 框架骨架 v0.1**，纯 WebGL2 + three.js r159，无第三方运行时；`src/00-core.js` 数学/噪声/输入/机位/主循环，`10-render.js` 天穹+IBL+后处理(AO→体积光→Bloom→合成)，`20-world.js` 风场/地形/草地/散布/水面/空气粒子，`30-sim.js` 物理+漂浮+玩家+抓取，`40-main.js` 场景装配+6 机位+HUD；`tools/pack.mjs` 打成单文件 HTML，`tools/verify.mjs` 无头 CDP 截图验收 | **任何网页 3A 项目的渲染/地形/草水/后处理/验收管线**，可直接当 T2/T6/T7/T13 的底座；`verify.mjs` 就是现成的 T13 自动化验收 | 换配色与 Art Bible；换 three r159→r187 或锁定；地形尺寸/散布规则重调；命名与 UI 重做 |
| `%USERPROFILE%\Documents\sanguo` | **sanguo-beyond v0.2.0「三分之外」**，Electron 31 ARPG：`src/10-render.js` 渲染、`15-actordata.js` 角色数据、`16-voice.js` 语音、`17-flora.js` 植被、`20-world.js` 世界、`30-sim.js` 模拟、`50-hydro.js` 水体、`55-jungle.js` 丛林；`parts/`、`assets/raw/` 有资产 | 角色数据表结构、植被/水体模块、Electron 打包壳（T13） | 去 Electron 依赖改纯 Web 或保留但要重打包；美术资产按新 Art Bible 重调；`assets/raw/tree_small_02/textures` 190MB 的 10 张贴图先压到 2K |
| `%USERPROFILE%\WorkBuddy\2026-10-01-13-41-40\dist\<本人的旧卡牌项目·dist>` | **某商业卡牌游戏·自走棋 复刻版**：零依赖纯前端，21 主公/全套武将/锦囊/装备数据 + 三连合成 + 8 人混战 + 逐帧战斗演出 + 招募/刷新/升级经济 | **卡牌/自走棋/回合制经济的整套系统（T8）+ 数据表 + 战斗演出**；`assets/arts` 268 张图可当 T9 参考 | 换皮换名（避免直接沿用现成 IP 素材）；战斗演出分辨率/时长重排；经济数值重平衡 |
| `%USERPROFILE%\失心疯` | Unity 工程 97.7MB（含 `Library_旧缓存可删`） | Unity 侧脚本/场景/预制体骨架 | 版本对齐 2022.3.62f3c1；删 Library 缓存再导入 |
| `%USERPROFILE%\出城测试` / `%USERPROFILE%\utest1` | Unity 小工程 48MB 级 | 移动/相机/场景切换样板 | 同版本对齐；重命名 |
| `%USERPROFILE%\WorkBuddy\2026-11-20-23-50-13\endday-wuxia` | Unity 武侠工程 103.7MB | 武侠题材的角色/场景结构、UI 布局 | 资产换新；去旧美术 |
| `%USERPROFILE%\WorkBuddy\2026-11-20-23-50-13\endday-game` | Unity 工程 63.6MB | 同上，偏战斗 | 同上 |
| `%USERPROFILE%\WorkBuddy\2026-11-23-12-23-16\<godot 参考>\engine_adapters\godot\examples\*` | 6 个 Godot 4 示例（SolarRally3D / RpgExplorer3D / OrbitPinball2D / NeonDodge2D / FpsArena3D / ArenaDuel3D），各 12–26KB | Godot 侧的最小可跑骨架，装 Godot 后可直接开局 | 我们本机没装 Godot；要用先装 |

## B. 音频库（T11 直接省几千块）

| 路径 | 内容 | 用法 |
|---|---|---|
| `%USERPROFILE%\Desktop\<某商业卡牌游戏·解包目录>\resources\app\audio\skill` | **5325 个技能/打击音效，352.8MB** | 战斗 SFX 的主力来源。同名做变体分组，取 3 个一组做随机池（pitch ±8%），重采样到 48kHz，按 `sfx_{cat}_{desc}_{n}` 重命名 |
| `...\resources\app\audio\background` | 35 首 BGM，221MB | 选 2–3 首当氛围底；必须做 2s 交叉循环（首尾对不齐会听见接缝） |
| `...\resources\app\extension\千幻聆音` | 语音/念白资源 | 参考配音节奏；不可直接当自家角色语音 |

## C. 视觉素材

| 路径 | 内容 | 用法 / 改法 |
|---|---|---|
| `...\resources\app\image\character` | 1659 张角色立绘，279.9MB | T9 头像框/选人界面练手；正式项目要重绘或重度调色（色相偏移 + 重打光 + 换构图），不能原样用 |
| `%USERPROFILE%\Desktop\<某商业卡牌游戏·印刷素材>\武将牌` | 117 张高清卡面，318MB | 卡牌版式参考（框、字体层级、稀有度标识）→ 抽版式不抽画 |
| `...\resources\app\extension\标记补充\animation` | 161 张序列帧，208MB | 序列帧动画参考；可当 VFX 贴图序列（T5） |
| `%USERPROFILE%\RosettaStone\build-vs-local\Sources\Rosetta\RosettaStone.dir\Release` | 189 个模型，517MB | 3D 模型库；先看拓扑与 UV，多为扫描件需 retopo/减面 |
| `%USERPROFILE%\WorkBuddy\2026-11-23-12-23-16` | 1047 张贴图，1.0GB | 材质/贴图来源；必须过 texel density 检查 |
| `%USERPROFILE%\WorkBuddy\2026-10-01-13-41-40\assets\arts` | 268 张，67MB | 与自走棋配套的美术，版式参考 |
| `%USERPROFILE%\Documents\sanguo\assets\raw\tree_small_02` | 树木模型 + 190MB 贴图 | 植被；贴图先降 2K，否则一个树丛吃掉 200MB 包体 |

## D. 字体（T9 直接可用，注意授权范围）

| 路径 | 内容 |
|---|---|
| `...\某商业卡牌游戏·琉璃版5.5...\resources\app\font` | 75.4MB，字体族 |
| `...\resources\app\extension\手杀ui\fonts` | 62.5MB，UI 字体 |
| 全机共 137 个 ttf/otf（见 `INVENTORY.md` §7） | 中文书法/黑体备选；**发布前确认授权**，不确定就换开源的思源系列 |

## E. 复用纪律（不是建议，是硬规则）

1. 复用前先 `ledger.py query --key`，确认没做过同一个改动。
2. 任何复用件至少改 2 处**实质**内容：几何/贴图/参数/配色/布局/时长，并写进 `provenance.json` 的 `delta`。
3. 复用音频必须：重采样 48kHz、响度归一到 -16 LUFS（SFX）/-18（音乐）、做随机变体。
4. 复用贴图必须过 `check_mesh.py` 的 texel 检查，拉伸就重做 UV。
5. 现成 IP 的识别性元素（角色名、卡面插画、专属字体字形）不直接进发行版——换名换皮后再用。

## F. 逆向得来的「可抄结构」（不是资产，是做法 —— 比资产值钱）

> 这三份不是给你搬素材用的，是给你抄**参数与结构**用的。每份的正文在 `memory/steam/`。

| 来源 | 抄什么 | 落在哪 | 纪律 |
|---|---|---|---|
| **某 UE5.6 商业 Demo**（Steam 5236080，UE5.6，17GB，已全量转 legacy） | 四套系统：① MetaHuman lookdev 分层（`MF_skin_scalableNormals` 分区域毛孔 / `MI_eye_lacrimal_fluid_unified` 泪膜 / `MI_Hair_Cards` / `MI_Head_Baked_LOD0_VT…LOD4_VT`）；② UltraDynamicSky 13 天气 + 每时段 lighting 子关卡；③ 样条 PCG + World Partition 5×5 瓦片 + 10 层 LayerInfo；④ 每时段一个 sound 子关卡、台词 3–8 变体。**参数级实测**：皮肤 SSS `MeanFreePathColor #A06753 / distance 0.3 / ExtinctionScale 18.6`，眼球 `IoR 1.41 / Pupil 0.95 / Cornea 0.165 / Iris Saturation 1.7`，泪膜 `Opacity 0.015 / DepthOffset 0.1`，皮肤微细节 `Micro Skin Tiling 44 / Cavity Specular 0.6`，音频 `BINKA 48k` | `memory/steam/UE5_RECIPE.md`、`params_lookdev.md/.json`、`school2_inventory.json`、`_s2legacy/`（30GB 全量转储） | 只抄参数与结构；不搬脸、不搬校服、不搬标志性场景。转储占 30GB，**不用时删 `_s2legacy`**（`retoc to-legacy` 可随时重生成） |
| **某 Unity IL2CPP 手游**（Steam 2421310，Unity 2020.3.33f1c2 IL2CPP + URP） | ① 表驱动实体（`TableHero` 86 列 / `TableDialog` 18 列含 Voice/Music/Sound/CG 列）→ **演出 = 一行数据**；② 分包边界 = 切片边界（322 个 YooAsset bundle）；③ 存档四段式 `GZIP(XXTEA(BSON))` + 备份槽 + 槽位缩略图；④ 2D 七件套；⑤ IL2CPP v27 反推 51 类 ≈ 48 张表 | `memory/steam/UNITY_MOBILE.md` | 美术 ~80% 是采购包（`assets/effectfloder_used/` 目录名即发票），别当自研参考；表内容有 `3BDgxk` 魔数加密未破 |
| **某插帧/放大工具**（某 Steam 工具，原生 C++ 宿主 DLL 3.2.2.0） | ① 帧节奏优先于插帧：`frametime_buffer_size=15 / reset_multiplier=6`；② 动态分辨率带滞回（0.70–1.00，降 ×0.9 / 升 ×1.15 且稳定 60 帧）；③ CAS 两 pass 公式 `peak=-1/(8(1-0.25s))`、`amp=sqrt(saturate(min(mn,1-mx)/(mx-mn)))`；④ **LSFG 不需要 depth / 不需要 motion vector**，纯颜色双向光流 + 6 级金字塔 + UI 检测；⑤ HUD 独立全分辨率通道 | `memory/steam/FRAME_PACING_TOOL.md`、`references/30-tracks.md` T13.1 | 浏览器里插帧无收益（RAF 本身 16.7ms），Web 项目优先级：稳定帧时间 → 动态分辨率+CAS → 可选插帧 |

## G. 可复用的「切片底座」

| 路径 | 是什么 | 怎么用 |
|---|---|---|
| `%USERPROFILE%\Documents\game-forge\slices\S01_stormwatch` | **一次跑通的垂直切片样板**（从 aegis 长出来）：13 个脚本 872KB 单文件；地形世界坐标四尺度细节、落叶/贴地雾/风暴墙、石卫十态 AI + 战斗反馈、行者角色、UI 三件套、WebAudio 三层、叙事层（楔子/断碑/双结算）、`tools/verify.mjs` 十四项断言 + 七机位截图 | 新切片直接 `cp -r` 这一份当 S0x 起点，改 `src/40-main.js` 的装配与 `slice.md` 的验收；`CHECKPOINT.md` 里有未解疑点（chase 机位看不到角色）与下一步动作 |
| `%USERPROFILE%\Documents\_cue4` + `_gf_dump` + `_sdk\dotnet10` | UE5 属性级转储工具链（CUE4Parse + 自写 `uadump`，已打 -9 头补丁） | 见 `references/50-resource.md` §7.9；换机器要重下 dotnet10 与 sparse clone |
