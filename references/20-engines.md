# 20 · 内嵌 gamedev 路由（awesome-gamedev-agent-skills）

本文件是 `gamedev-skills/awesome-gamedev-agent-skills`（Apache-2.0，79 skills / 12 引擎）的**自足精简路由**。上游 skill 已安装时优先读真文件；没装时按本表执行，不联网也能开工。

## 1. 先探测上游

```bash
ls ~/.dsh/skills | grep -E '^(router|godot-|unity-|unreal-|phaser-|pixijs-|threejs-|ebitengine|bevy-|pygame-|love2d-|defold-|roblox-|create-game-assets|game-ai|game-ui-ux|game-feel|level-design|input-systems|audio-design|save-systems|dialogue-systems|procedural-gen|shader-programming|physics-tuning|camera-systems|performance-optimization|platformer|roguelike|rpg|fps-shooter|tower-defense|card-game|visual-novel|survival-crafting|puzzle|game-jam|prototype-fast|steam-publish|itch-publish|game-docs)'
```

- **命中 ≥ 3 个** → 走真 skill。只读选中的那 2–3 个 `SKILL.md`，`references/` 按需再读，**不要批量读 79 个**（context 会被吃光）。
- **未命中** → 用下面第 2、3 节的表。表里的做法都是可在本机直接执行的等价方案。
- 需要完整安装（可选）：`npx skills add gamedev-skills/awesome-gamedev-agent-skills`（需 Node ≥ 22.20，本机 Node 已装）；或只装 router + 单引擎包。

## 2. 引擎指纹（选且只选一个）

| 引擎 | 指纹文件 | 基线版本 | 本机状态 |
|---|---|---|---|
| Unity | `Assets/` + `ProjectSettings/ProjectVersion.txt` | 6.3 LTS（本机 2022.3.62f3c1） | 已装 2022.3 |
| Unreal | `*.uproject` | 5.8 | 未装 |
| Godot | `project.godot` | 4.7 | 未装 |
| three.js | `package.json` 依赖 `three` | r187 | 可用（npm） |
| Phaser | `package.json` 依赖 `phaser` | 4.2 | 可用（npm） |
| PixiJS | `package.json` 依赖 `pixi.js` 且是游戏 | 8.22 | 可用（npm） |
| Bevy | `Cargo.toml` 有 `bevy` | 0.20 | 需 Rust |
| Ebitengine | `go.mod` 含 `hajimehoshi/ebiten/v2` | 2.10 | 需 Go |
| pygame | `*.py` 含 `import pygame` | pygame-ce 2.5.8 | 可用（pip） |
| LÖVE | `conf.lua` / `main.lua` 调 `love.*` | 11.5 | 未装 |
| Defold | `game.project` | 1.14 | 未装 |
| Roblox | `*.rbxl(x)` / Rojo `*.project.json` | — | 需 Studio |

**读 pin 的版本再选 API**：老项目按它 pin 的版本写，不要用新版 API；新项目用基线版本。

## 3. 赛道 → 上游技能 → 本机兜底

| 赛道 | 上游技能（有则读） | 没装时的等价做法（直接执行） |
|---|---|---|
| T2 MODEL | `create-game-assets`、`blender-modeling`、`reference-to-3d`、`contour-to-mesh` | `blender -b -P` 脚本建模；先 blockout 白模定比例 → 中模 → 高模细节 → retopo；导出 GLB/FBX 给引擎 |
| T3 MATERIAL | `blender-materials`、`shader-programming`、`blender-uv-texturing` | Principled BSDF 按 ART_BIBLE 的 rough/metal 区间；UV 用 Smart UV + 手动切缝；texel density 脚本核对 |
| T4 ANIM | `blender-animation`、`godot-animation`/`unity-animation`、`animation-quality-gate` | 关键帧 + F-Curve 缓动；循环动画首末帧一致；用 contact sheet 逐帧验 |
| T5 VFX | `shader-programming`、`unreal-niagara`（UE）、`caozhi-3a-fx`（Web） | Three.js：Points/自定义 ShaderMaterial + 后处理（Bloom/DOF）；Unity：VFX Graph/ParticleSystem |
| T6 LIGHT | `blender-lighting`、`reference-look-calibration` | 三点光 + HDRI（PolyHaven）+ 雾；AgX/Filmic 色调映射；用像素统计对齐参考图 |
| T7 LEVEL | `level-design`、`godot-tilemap`/`unity-tilemap-2d` | 先灰盒跑通动线（时间轴写清玩家每 10 秒做什么），再 art pass |
| T8 SYSTEM | `game-ai`、`input-systems`、`save-systems`、`physics-tuning`、`game-feel` | 状态机 + 输入映射表 + 固定步长；手感三件套：coyote time / 输入缓冲 / 命中停顿 |
| T9 UI | `game-ui-ux`、引擎 UI 技能 | 安全区 + 9-slice + 焦点环；字号下限 16px@1080p；对比度 ≥ 4.5:1 |
| T10 VOICE | `audio-design`（旁白部分） | edge-tts / 本机 TTS → wav → 时间轴对齐字幕；口型按音素幅度近似 |
| T11 AUDIO | `audio-design` + `sound` skill | 总线：Master/Music/SFX/VO；SFX 三变体随机音高 ±5%；ducking -8dB |
| T12 NARRATIVE | `dialogue-systems`、`visual-novel` | Ink/Yarn 或 JSON 图；节点含 id/speaker/text/choices/condition |
| T13 BUILD | `unity-build-pipeline`、`godot-export`、`steam-publish`/`itch-publish`、`performance-optimization` | 本机 Unity 批处理打包（见 `unity-win-batch-build` skill）；Web 用 `vite build` + 单文件打包 |

## 4. 组合顺序（上游规则，照用）

**引擎基础 → 概念（discipline）→ 品类（genre）→ 流程（workflow）**。一次只选一个引擎；disciplines/genres 可叠加；genres 不再教基础 API。

例：`做个第三人称 ARPG 战斗 demo` → `threejs-scene-setup`（引擎）+ `game-feel` + `camera-systems`（概念）+ `rpg`（品类）+ `prototype-fast`（流程）。

## 5. 缺口处理

上游没有的能力（例：Unity VFX Graph、React Three Fiber、Defold GUI）→ 明写「gap」并给替代：自写 shader / 用 ParticleSystem / 用 DOM UI。**不许假装有 skill，也不许因为没 skill 就停。**
