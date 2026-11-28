---
name: game-forge
description: "3A 游戏生产线：把项目拆成多个『单关/单 part』小项目逐片做完做透，每片切成建模/材质/动画/特效/灯光/关卡/玩法/UI/配音/音效/剧情/整合 12 条赛道并行派子代理施工，交另一个子代理按 3A 百分制审核（满分 100，<98 先自己返工一轮，仍不过才报主人）。27 条红线（颜色突兀/穿模无碰撞/空气墙/有限地图/可见棱角/不合时宜声音/移动过快/控制反了/动画不丝滑/无空气扰动/劣质水面反射/劣质流体/水不流动/世界观异物/无发光/无碰撞动画音效/NPC 不因玩家改态度/突然出现/脏话/台词与语域不符/风格不统一/无风/无落叶/无烟雾/草不摆/碰草不弯/泥土平整）任一命中即不通过。内嵌 awesome-gamedev-agent-skills（79 技能路由）与 dsh-independent-input（不抢键鼠）；首次扫盘建本机资产账本，能把本机现成素材带变换打包进项目；先找 GitHub/REA 成品微改复用（含 Steam 已购成品的 UE5 IoStore / Unity IL2CPP 逆向流水线，属性级参数直接抄）；每步先查 ledger 防循环；硬性禁止大片空白与粗糙建模。触发词：做游戏、游戏、3A、建模、动画、UI、剧情、关卡、Unity、Godot、Unreal、Blender、game、gamedev、playable、vertical slice、demo。"
version: "1.2.0"
---

# game-forge · 3A 游戏生产线

一个入口、十二赛道、两个审核门。所有动作都落到磁盘上的账本里，不靠记忆。

---

## 0. 三条总纲（违反即返工）

1. **先查账，再做。** 任何一步动手前先 `python scripts/ledger.py query --key "<任务键>"`。命中 `done` → 直接复用产物；命中 `failed` → 复用失败原因，禁止原样重试；命中 `open` → 先看 `notes/` 里有没有半成品思考链，有就接着写，没有才重新推理。
2. **先找现成，再自建。** 顺序固定：本机 inventory → GitHub/资源站 → REA 逆向别人成品 → 微改复用 → 最后才从零建。自建是兜底，不是默认。
3. **98 分是门。** 低于 98 不允许自称完成。**先自己返工一轮**（只改被扣分项，不重做整体），重判仍 <98 才把分项丢给主人。
4. **切片制。** 不许一口气做完一个游戏。先切成 8–20 个「单关/单 part」小切片，每片是独立可跑、独立过 98 的子项目；主工程只做装配。一个会话做不完 = 切得不够细。见 `references/35-slices.md`。
5. **引擎不预设。** 每项目按 `references/10-intake.md` 的决策树现场选（网页 three.js / Unity / Godot / Unreal / pygame…），没有默认答案；选定后写进 `DECISIONS.md`，之后不再议。

---

## 1. 开机自检（每次激活都跑，幂等）

```bash
SK=~/.dsh/skills/game-forge
python $SK/scripts/scan_disk.py --budget 240 --depth 7   # 首次 / inventory 超 7 天（写 $SK/memory/）
python $SK/scripts/ledger.py stats                        # 未闭环条目
```

| 步 | 动作 | 判定 |
|---|---|---|
| S0.1 | 读 `memory/inventory.json` | 不存在或 `scanned_at` 超 7 天 → 扫盘 |
| S0.2 | 探测 **gamedev 上游**：`ls ~/.dsh/skills \| grep -E '^(router\|godot-\|unity-\|unreal-\|phaser-\|threejs-\|create-game-assets\|game-ui-ux)'` | 命中 → 用真 skill；未命中 → 用 `references/20-engines.md` 内置路由表（自足，不联网） |
| S0.3 | 探测 **独立输入**：`independent_input` 工具是否可用（action=status） | 可用 → 点编辑器/上传/截图都走它；不可用 → `references/21-input.md` 降级链 |
| S0.4 | 读 `memory/ledger.json` | 列出 `open` / `failed`，本次优先收口，不开新坑 |

扫盘结果直接进 `memory/INVENTORY.md`（人读）与 `memory/inventory.json`（机读）。本机已有资产就是第一批免费素材，不许在已有 4K 贴图库旁边重新生成贴图。

开机回执只报三行：**引擎/版本 · 可用素材体量 · 可复用前作**。

---

## 2. 分诊：把需求切成 12 条赛道

不许「一口气做完一个游戏」。先出 `build/<slug>/PLAN.md`，一张表定死赛道归属与依赖。

| # | 赛道 | 核心交付 | 依赖 |
|---|---|---|---|
| T1 | **SPEC 设计** | GDD 一页 + Art Bible（色板/材质语言/相机/构图/参考图）+ 技术选型 | — |
| T2 | **MODEL 建模** | 角色/道具/场景/硬表面 mesh（.blend + 导出件）+ LOD | T1 |
| T3 | **MATERIAL 材质** | PBR 材质、贴图集、UV、texel density、shader | T1,T2 |
| T4 | **ANIM 动画** | 骨骼/权重、idle-run-attack 循环、状态机、root motion | T2 |
| T5 | **VFX 特效** | 粒子、拖尾、溶解、命中反馈、后处理 | T3,T7 |
| T6 | **LIGHT 灯光** | HDRI、三点光、lightmap、雾、调色 | T2,T7 |
| T7 | **LEVEL 关卡** | blockout→art pass、轴测/白模验证、动线节奏、gating | T1,T2 |
| T8 | **SYSTEM 玩法** | 移动/战斗/AI/背包/存档/输入映射 | T1 |
| T9 | **UI/UX** | HUD、菜单、焦点导航、安全区、9-slice、可读性 | T1,T8 |
| T10 | **VOICE 配音** | 台词表、TTS/录音、口型、字幕、本地化键 | T11 |
| T11 | **AUDIO 音效音乐** | 总线、SFX 变体、自适应音乐、ducking、响度 | T1 |
| T12 | **NARRATIVE 剧情** | 节拍表、对白图（Ink/Yarn/JSON）、任务、barks | T1 |
| T13 | **BUILD 整合** | 打包、性能预算、稳定性、可玩性验收 | 全部 |

分诊规则：用户只说了「做个 XX 游戏」→ 12 条全开，但 T1 单独先跑一轮；用户点名某几条（「只要建模和动画」）→ 只开那几条 + 必需的 T1 摘要。赛道表写进 `PLAN.md`，每条给 `owner`（子代理名）、`inputs`、`acceptance`、`ledger key`。

细节与每赛道的验收口径见 `references/30-tracks.md`。

---

## 3. 派单：切片 → 波次 → 子代理

**先切片，再派单。** 立项第一步不是开工，是把项目切成 8–20 个「单关/单 part」切片（`slices/PLAN.md`，见 `references/35-slices.md`）。每个切片独立可跑、独立过 98；S01 必须是 vertical slice（能玩的最小完整循环）。

单片内部走波次：

```
W0  T1 单跑（串行，必须先落地 Art Bible，否则后面全在猜）
W1  T2 T3 T8 T12 并行   （骨架、皮、规则、文本，互不阻塞）
W2  T4 T5 T6 T7 T9 T11 并行（吃 W1 产物）
W3  T10 T13            （配音吃台词，整合吃全部）
W4  REVIEW 审核子代理（只读，独立上下文；先判 27 红线再算总分）
W5  返工（自返工一轮 → 重判 → 仍 <98 才报主人）
```

- 一个赛道 = 一个子代理 = 一个 brief。brief 用 `assets/brief-template.md`，**八个字段一个都不能少**：目标 / 输入路径 / 输出路径 / 验收口径 / 禁止项 / 账本键 / 参考图 / 交付格式。
- 同一波并发不超过 4 个；超了排队。子代理名字用 `gf-<track>-<slug>`。
- **不要把不同切片的赛道混在一个波次里**：S02 的建模和 S05 的建模是两个任务，键带切片前缀（`S03:T2:boat:model`）。
- 子代理不许改别人的文件；跨赛道冲突一律回主代理裁决，写进 `PLAN.md` 的 `conflicts`。
- 子代理回来必须带三样：`artifact[]`（真实路径）、`evidence`（截图/渲染/日志）、`ledger` 更新命令。缺一样打回。
- 派单与回收协议见 `references/40-dispatch.md`。

**所有「点编辑器 / 拖节点 / 导资源 / 截图」的操作走 `independent_input`**（不移动主人真实光标、不抢焦点），不可用时按 `references/21-input.md` 降级。绝不用 physical 鼠标键盘硬点。

---

## 4. 防循环（本 skill 的硬机制）

每个任务键 = `<track>:<slug>:<动作>`，例如 `model:hero:retopo`。规则：

1. 动手前 `query`；`done` 就直接 `link`，不再生成。
2. `failed` 只允许换参数/换路径/换工具后重试，且必须把「上次为什么失败」写进新条目的 `parent`。
3. 同一 key 连续失败 3 次 → 标 `blocked`，上报主人，禁止第 4 次盲试。
4. 需要「重新想一遍」时，先 `ledger.py notes --key <key>` 看已有推理；有就接着写，没有才开新链。**允许直接复用旧结论，不必重推。**
5. 会话内已产出过的结论（选型、参数、配色、命名）写进 `build/<slug>/DECISIONS.md`，后续只读不议。

详见 `references/60-ledger.md`。

---

## 5. 资源：先现成，后逆向，再自建

检索顺序（每步都要记 provenance）：

1. **本机**：`memory/inventory.json` → `corpora` / `assets` / `projects`。前作（例如 web ARPG 项目）里能拆的模块优先拆。
2. **开源资产**：PolyHaven（HDRI/材质）、Kenney/Quaternius（低模套件）、ambientCG、Freesound（CC0 音效）、Google Fonts（OFL）。直接下，记许可。
3. **GitHub**：`topic:unity`/`godot`/`blender-addon`/`threejs-game`、`awesome-*` 列表、MIT/Apache 的完整小游戏当骨架。
4. **REA 逆向**：别人已发布的成品（网页游戏包、Unity 资源包、shader、动画曲线）用 `reverse-engineer-anything` 拆结构与参数，**学做法、取参数、不抄整套**。
5. **自建**：以上都没有才建；建完必须回写 inventory（下次就不用再建）。

**复用必须微改**（至少两项 delta，写进 `provenance.json`）：命名空间/前缀、色相或饱和度偏移、texel density 重采样、decimate/retopo、重 UV、重编码、加/减细节层。直接拖进来的原样资产在审核里按「拼贴」扣分。

### 5.0 定 Art Bible 之前：先读 3A 参照

不要凭想象定视觉基准。开工前读 `memory/steam/UE5_RECIPE.md`（从本机已购 UE5 商业 Demo 逆向出的 3A 结构），它是可抄的参数级结论：

- **角色**接 MetaHuman 级 lookdev（毛孔可缩放法线 / 泪膜层 / 发卡三图）
- **光**接一套动态天空 + 13 种天气预设 + 每时段一个 lighting 子关卡
- **场景**接样条 PCG + 8–10 层地形材质 + World Partition 瓦片
- **声**接按时间/天气切换的 sound 子关卡，台词出 3–8 个变体

那 6 条最常被扣的红线（无风/无落叶/无雾/草不摆/碰草不弯/泥土平整）就是靠这四套系统兜住的。新样本逆向进 `memory/steam/`，流水线见 `references/50-resource.md` §7。

### 5.1 把本机素材打包进项目（`scripts/pack_local_assets.py`）

选好素材别手工复制——写一份 `pack.json` 清单，让脚本带变换搬运：缩放/转 webp、重采样 48k + 响度归一 + 变调、sha256 去重、体积预算、自动写 `vendor_local/manifest.json` 与 `provenance.json`。

```bash
"$PY" $SK/scripts/pack_local_assets.py --project D:/proj --manifest pack.json --budget-mb 200
"$PY" $SK/scripts/pack_local_assets.py --list-ops          # 看 ops 与参数
```

op 四种：`copy`（直搬会警告：复用必须改）、`copy_mark`（占位/参考，带 delta_note）、`image_resize`、`audio_norm`。清单示例：

```json
{"items":[
 {"src":"C:/素材/audio/skill","glob":"**/*.mp3","as":"audio/sfx/skill","op":"audio_norm","limit":300,
  "transform":{"lufs":-16,"sr":48000,"out_format":"ogg","pitch":4}},
 {"src":"C:/素材/image/character","glob":"*.png","as":"ui/portraits","op":"image_resize","limit":120,
  "transform":{"max_w":512,"max_h":512,"format":"webp","quality":88}}
]}
```

本机已实测：3 个技能音效 → ogg（lufs=-16, 48kHz, +4% 变调，403KB→228KB）；2 张立绘 → 512 webp；字体 `copy_mark` 带备注；预算超限会列出最大的 8 个文件。

见 `references/50-resource.md`。

---

## 6. 硬质量线（违反直接判 FAIL，不进评分）

| 项 | 阈值 | 检查 |
|---|---|---|
| 大片空白 | 单帧平坦区占比 > 42%，或九宫格任一格 > 75% | `check_frame.py` |
| 糊 / 无细节 | 边缘密度 < 0.012 | 同上 |
| 粗糙建模 | 只有 primitive、无 UV、无材质、法线缺失、三角数低于屏幕预算 | `check_mesh.py` |
| 穿模/破面 | 非流形边 > 0 且出现在可见件 | `check_mesh.py` |
| 贴图糊 | texel density < 目标值 60% | `check_mesh.py --texel-min` |
| 黑屏/静止 | 连续 1.2s 无变化、或整帧亮度 < 0.03 | `check_frame.py --seq` |

「避免大片空白」不是美学建议，是**构图与内容密度**问题：远山要有层次、天空要有渐变+云/星、地面要有材质变化、UI 边角要有信息。检查不过就加层，不许靠加暗角糊弄。

参数与判定细节见 `references/70-quality.md`。

---

## 7. 审核：27 条红线 + 3A 百分制，98 是门

审核子代理**独立上下文、只读、不许改文件**。顺序不能反：**先判 27 条红线，再算加权总分**。

### 7.1 先判红线（`references/82-defects.md`，P01–P27）

任何一条 HIT → 本次直接不通过，不进加权计算（-4 已超过 98 分的 2 分余量）。审核报告必须逐条给出 27 行判定：
`P07 过快移动 — HIT/EXEMPT/PASS — 证据(帧号或命令输出) — 例外依据`。缺表视为审核无效。

速记：颜色突兀 · 穿模/无碰撞 · 空气墙 · 有限地图 · 可见棱角 · 不合时宜的声音 · 移动过快 · 控制反了 · 动画不丝滑 · 无空气扰动 · 劣质水面反射 · 劣质流体 · 水不流动 · 世界观异物 · 无发光 · 无碰撞动画音效 · NPC 不因玩家改态度 · 突然出现 · 脏话 · 台词与语域不符 · 风格不统一 · 无风 · 无落叶 · 无烟雾 · 草不摆 · 碰草不弯 · 泥土平整。

### 7.2 再算总分（`assets/scorecard.json` 十二维）

视觉完成度 15 · 建模 12 · 动画与手感 12 · 材质光照 8 · 特效氛围 7 · 关卡空间 8 · 玩法系统 8 · UI/UX 7 · 音频 10 · 叙事 6 · 性能稳定 4 · 整合交付 3 = **100**

- 每维必须给「证据 + 扣分理由」，无证据的分不算；施工方自评不作数。
- 总分 ≥ 98 且红线全清 → 交付。
- **< 98 或任一红线 HIT → 自己返工一轮**（只改被扣分项，列 3 条最高性价比修复，改完重判）。返工后仍 <98 → 才报主人，附最小改动清单与四选项（最小改动返工 / 整条赛道重做 / 缩范围再评 / 接受现状）。
- 返工轮次与结论写进 `ledger`（`S03:review:round2`），下轮不许重复论证。

评分卡、话术、审核 brief 见 `references/80-review.md`；红线判定与例外条款见 `references/82-defects.md`。

---

## 8. 产物结构

```
build/<game-slug>/
  PLAN.md              切片表 + 赛道表 + 波次 + conflicts
  DECISIONS.md         已定结论（只增不改：引擎选型、参数、配色、命名）
  ART_BIBLE.md         视觉基准
  slices/
    PLAN.md            切片清单（ID/节拍/新机制/依赖/验收帧）
    SMOKE.md           全片冒烟表（新片不许弄坏旧片）
    S03_dukou/
      build/           独立可跑产物（双击即开 / 单 exe）
      shots/           全景 / 玩法近景 / 交互瞬间（三张，缺一打回）
      clip.mp4         5–10 秒录屏（判 P09/P10/P13 必须有）
      slice.md         目标 / 做法 / 证据 / 遗留 / 复用来源
  parts/<track>/       跨片共享资产 + evidence/
  vendor_local/        从本机打包进来的素材（含 manifest.json）
  provenance.json      每个外部/本机资产的来源、许可、delta、world_fit
  review/scorecard.json + review/report.md（含 27 行红线判定表）
  dist/                可运行包
```

`PLAN.md` 第一行写 `TASK AS OF: <时间> · <一句话目标>`，让后续会话能接上。

---

## 9. 反模式（出现即返工）

- 没查 ledger 就动手，做出已有产物。
- Art Bible 还没定就批量生成模型/贴图（后面必然全废）。
- 用 primitive 拼个人形就交建模。
- 天空一片纯色、地面一块纯色、UI 四角全空。
- 同一资产原样拖进来当「新资源」。
- 分数没到 98 就说「完成了」。
- 子代理回报没有真实路径/截图。
- 用 physical 鼠标键盘去点编辑器，抢主人焦点。

---

## 参考文件

| 文件 | 用途 |
|---|---|
| `references/10-intake.md` | 分诊问句、Art Bible 模板、技术选型决策树（**引擎不预设**） |
| `references/20-engines.md` | 内嵌 gamedev 路由：12 引擎指纹 + 任务→技能 + 缺失兜底 |
| `references/21-input.md` | independent_input 能力表与降级链 |
| `references/30-tracks.md` | 12 赛道施工规范与验收口径 |
| `references/35-slices.md` | **切片制**：怎么把项目拆成单关/单 part 小项目，粒度、清单、回归、评分 |
| `references/40-dispatch.md` | 子代理 brief / 波次 / 回收 / 合并 / **推理强度分派** |
| `references/50-resource.md` | 资源检索、REA、微改 delta、许可、**Steam/UE5 逆向流水线** |
| `references/60-ledger.md` | 账本协议与去循环判定 |
| `references/70-quality.md` | 空白/粗糙硬指标与脚本用法 |
| `references/80-review.md` | 3A 评分卡、98 门禁、返工与话术 |
| `references/82-defects.md` | **27 条红线**：判定法、阈值、例外条款、可脚本化清单 |
| `references/86-patterns.md` | 从成品抄架构的 10 条骨架：表驱动实体 / 演出表 / 分包边界 / 存档四段式 / 2D 七件套 / lookdev 分层 / 天空时段 / 世界分区 / 动画预算 / 帧节奏 |
| `assets/brief-template.md` | 子代理派单模板 |
| `assets/art-bible-template.md` | Art Bible 十一节模板（带数值，复制即填） |
| `assets/scorecard.json` | 十二维评分卡 + 27 条 defects + 返工策略 |
| `scripts/scan_disk.py` | 扫盘 → inventory |
| `scripts/ledger.py` | 账本 CLI |
| `scripts/pack_local_assets.py` | **本机素材打包**：缩放/转码/响度归一/去重/预算/台账 |
| `scripts/check_frame.py` | 单帧/序列的空白与糊度检测 |
| `scripts/check_mesh.py` | Blender 内 mesh 体检 |
| `scripts/gate.py` | 评分聚合与 98 门禁判定 |
| `scripts/steam_ue_inventory.py` | 读 `pakstore.json` → 包清单分类统计（不转换也能看结构） |
| `scripts/steam_ue_params.py` | 读 uadump 的 JSON → 材质/SSP/音频/曲线参数表（md + json） |
| `memory/inventory.json` · `memory/INVENTORY.md` | 本机资源账本（扫盘产物，机读 + 人读） |
| `memory/ledger.json` | 任务账本（做过什么、结果如何） |
| `memory/REUSE.md` | 人工挑出的高价值复用清单（前作/素材库/音频库） |
| `memory/steam/params_lookdev.md` · `.json` | 从 MetaHuman lookdev 抄到的实测参数（皮肤 SSS / 眼球 / 泪膜 / 微细节 / 音频格式 / 天空曲线） |
| `memory/steam/UNITY_MOBILE.md` · `FRAME_PACING_TOOL.md` | 另外两份成品逆向：Unity/IL2CPP 的表驱动与存档四段式；原生 C++ 的帧节奏与上采样 |
| `memory/steam/` | **商业成品逆向账本**：`README.md` 流水线与现状、`school2_inventory.json` 包清单、`UE5_RECIPE.md` 3A 参照配方（MetaHuman lookdev / UDS 天光 / PCG+WorldPartition / 时段声关卡，含与 27 红线的对照） |
| `tools/` | REA 工具链：`retoc.exe`（IoStore 转 legacy + manifest）、`repak.exe`（传统 pak）、`oo2core_9_win64.dll`（Oodle，必须手工放，retoc 自下载会因本机证书链失败）、`pakstore.json`（某 UE5.6 商业 Demo 包清单）。**UAssetGUI / FModel 已删**：前者对 UE5.6 包抛 `OutOfMemoryException`，后者纯 GUI 无 CLI —— 属性级转储一律走 CUE4Parse（见 `references/50-resource.md` §7.9） |
| `memory/provenance.json` | 外部资产来源与 delta 记录 |
| `assets/fixtures/` | 回归样本：`blank_sky.png` / `blank_solid.png`（check_frame 必须判 FAIL）、`test_mesh.blend`（check_mesh 必须判 FAIL）。改脚本后先跑这三个 |

---

## 10. 脚本速查（本机已实测）

```bash
SK="$HOME/.dsh/skills/game-forge"
PY="python"
BL="blender"

# 扫盘（首次 / 超过 7 天）
"$PY" $SK/scripts/scan_disk.py --budget 240 --depth 7

# 账本
"$PY" $SK/scripts/ledger.py query --key model:hero:retopo
"$PY" $SK/scripts/ledger.py add --key model:hero:retopo --track T2 --title "英雄 retopo"
"$PY" $SK/scripts/ledger.py done --key model:hero:retopo --artifact parts/T2/hero.glb --evidence parts/T2/evidence/side.png

# 画面（单帧 / 批量 / 序列 / 先标定）
"$PY" $SK/scripts/check_frame.py shot.png --style stylized
"$PY" $SK/scripts/check_frame.py parts/*/evidence/*.png --json out.json
"$PY" $SK/scripts/check_frame.py --seq frames/ --fps 30 --still 1.2
"$PY" $SK/scripts/check_frame.py --calibrate ref.png

# 模型体检（Blender 内）
"$BL" -b model.blend -P $SK/scripts/check_mesh.py -- \
      --min-tris 8000 --texel-min 512 --json mesh_report.json

# 本机素材打包（缩放 / 转码 / 响度归一 / 去重 / 预算 / 台账）
"$PY" $SK/scripts/pack_local_assets.py --project . --manifest pack.json --dry-run
"$PY" $SK/scripts/pack_local_assets.py --project . --manifest pack.json --budget-mb 120 --zip
"$PY" $SK/scripts/pack_local_assets.py --list-ops

# Steam / UE5 成品逆向（清单 → 转储 → 参数表）
"$SK/tools/retoc.exe" manifest "<Paks>/Xxx-Windows.utoc"        # → pakstore.json
"$PY" $SK/scripts/steam_ue_inventory.py pakstore.json --out memory/steam/xxx_inventory.json
"$SK/tools/retoc.exe" to-legacy --no-shaders "<Paks目录>" "_s2legacy"   # ⚠ 必须传整个 Paks 目录
DOTNET="$HOME/_sdk/dotnet10/dotnet.exe"
"$DOTNET" "$HOME/_gf_dump/bin/Release/net10.0/uadump.dll" \
      "_s2legacy" "Lookdev_UHM" 60 lookdev.json 5.7
"$PY" $SK/scripts/steam_ue_params.py --in lookdev.json --out memory/steam/params_lookdev.md

# 评分门禁（27 条红线先判，再算分数）
"$PY" $SK/scripts/gate.py --list
"$PY" $SK/scripts/gate.py --scores "D1=13,D2=10,D3=11,D4=7,D5=6,D6=7,D7=7,D8=6,D9=8,D10=5,D11=4,D12=3"
"$PY" $SK/scripts/gate.py --scores scores.json --gates "check_frame_fail"
"$PY" $SK/scripts/gate.py --scores scores.json --defects "P07,P19" --defect-table review/defects.md
"$PY" $SK/scripts/gate.py --scores scores.json --defects "none" --defect-table review/defects.md --json out.json
```

退出码：`0` 通过（≥98 且红线全清且无门禁）／`3` 未通过（先自返工一轮，改完仍不过才发 ASK_USER）／`2` 用法错。

**标定结论（本机实测，2026-11-28）**：细节充足的低多边形帧 `blank` 0.17–0.31、`edge` 0.0085–0.0158、`colors` 432–1197 → PASS；纯渐变天空 `blank` 0.95 → FAIL；纯色/黑屏 `blank` 1.00 → FAIL。所以**默认 `--style stylized`**，写实项目加 `--style realistic`，UI 帧加 `--kind ui`。

**环境铁律（本机踩过）**：

- 含中文的 Python **不要用 heredoc 传**（`python - <<'PY'` 会被 cp936 解码成乱码写进文件）。先 `write` 一个 `.py` 文件（UTF-8），再 `python file.py`。
- 六个脚本已统一 `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`；自己新写的脚本也要加，否则 Windows 控制台打 `✗` 直接崩。
- `curl` 必须 `--ssl-no-revoke`（本机吊销链报 `CRYPT_E_NO_REVOCATION_CHECK`）；GitHub 大文件用 `-C -` 断点续传循环。
- `_gf_dump` 的转储器只能用便携 `_sdk/dotnet10/dotnet.exe bin/Release/net10.0/uadump.dll` 跑，直接跑 exe 找不到运行时。
- **retoc 的 `to-legacy` 输入必须是整个 Paks 目录**（含 `global.utoc`）。只传主 `.utoc` → `Error: failed to fill whole buffer` + `Extracted 0 (25457 failed)`。
- **CUE4Parse 读 retoc 产出的 -9 头必须打一行补丁**（`UE4/Objects/UObject/FPackageFileSummary.cs`）：retoc 的 `LEGACY_FILE_VERSION_UE5_6 = -9` 布局不写 `ImportTypeHierarchiesCount/Offset`，CUE4Parse 却照 UE5.5 读，于是整体错位 8 字节、`FString` 长度读出 `1174405120`。改成
  `if ((FileVersionUE >= EUnrealEngineObjectUE5Version.IMPORT_TYPE_HIERARCHIES && legacyFileVersion > -9) || Ar.Game is GAME_DeltaForce)` 即可。升级 CUE4Parse 会覆盖补丁。

---

## 11. 一次真实实跑的路径（S01 望风崖，2026-11-28）

这一节是**可照抄的样板**，不是故事。它证明前面的流程不是纸上制度：

| 阶段 | 实际动作 | 产物 |
|---|---|---|
| 参照 | 逆向本机已购《某 UE5.6 商业 Demo》→ 拿四套系统（lookdev / UDS 天光 / PCG+WorldPartition / 时段声关卡）+ 115 个天空参数 + 皮肤 SSS 实测值 | `memory/steam/UE5_RECIPE.md`、`params_lookdev.md` |
| 底座 | 本机 `Documents/aegis`（纯 WebGL2 + three.js r159）复制成 `slices/S01_stormwatch`，先跑通六机位无头验收 | `tools/verify.mjs` 全绿 |
| 地表 | 世界坐标四尺度细节（14m 土块 / 3.2m 斑块 / 0.8m 颗粒 / 4cm 砂砾）+ 泥斑贴花 + 碎石 + 枯枝 + 细碎石 | `combat` 机位 blank 0.44 → **0.29** |
| 生命感 | 落叶状态机、三层贴地雾（0.085/0.060/0.040）、风向草摆、踩草涡流 | P22–P27 全绿 |
| 边界 | 不要把空气墙留成隐身墙：缓坡 + 巨石环 + 风暴幕（`CylinderGeometry` fbm 幕） | P03 判定为 PASS |
| 战斗 | 石卫十态机 + 态度四态 + 前摇过曝 + 顿帧 + 火花/冲击环 + 双反馈 | P16/P17 绿 |
| 叙事 | 楔子三行 / 目标随状态改写 / 断碑七行 / 胜负两段（古雅短句，无脏话） | D10 从 2 起步 |
| 判分 | `gate.py` 实测 67/100，差 31 分集中在 D9 音频、D1 视觉、D3 手感 | 自返工一轮后再报主人 |

**这一轮暴露的三个真实教训**（都写进了对应参考文件）：

1. 空白检测**不能用"低方差"**：低多边形场景到处低方差。必须用"距最近结构边 > 7px 的面积占比"（`check_frame.py` 已改）。
2. 细节贴图**必须用世界坐标采样**：用地形自身 UV 时，340m 的地表乘 44 也只有 7.7m 一格，近景等于没有细节 —— 这是"大片空白"最常见的真因。
3. UI / 音频**必须注册成 system**：放在 `tick` 包装里会被 `simulate()` 绕过，导致结算面板永远不出现。
