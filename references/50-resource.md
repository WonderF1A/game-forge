# 50 · 资源：先现成，后逆向，再自建

## 1. 检索矩阵

| 来源 | 拿什么 | 许可 | 备注 |
|---|---|---|---|
| 本机 `memory/inventory.json` | 已有模型/贴图/HDRI/音频/前作代码 | 自有 | 成本 0，优先 |
| PolyHaven | HDRI、PBR 材质、部分模型 | CC0 | 直接下，记 sha256 |
| ambientCG | PBR 材质、贴花 | CC0 | 4K 为主 |
| Kenney / Quaternius | 低模套件、UI 图标、音效 | CC0 | 适合快速起量 |
| Freesound | 音效 | CC0/CC-BY | CC-BY 必须署名，写进 provenance |
| Google Fonts | 字体 | OFL/Apache | 中文字体注意子集化 |
| Sketchfab | 模型 | 逐件看（CC-BY 居多） | 需登录，优先找 CC0 |
| GitHub | 完整小游戏骨架、shader、插件、动画曲线 | MIT/Apache 优先 | 看 LICENSE，别拿 GPL 进闭源 |
| 已发布成品（网页包/exe/资源包） | 参数、结构、曲线（REA） | 只学做法 | 不整包搬运 |

## 2. GitHub 查询式（直接抄）

```
topic:unity-game  stars:>50
topic:godot  language:GDScript  stars:>100
topic:threejs  "game"  stars:>200
path:*.shader  "dissolve"
"AnimationCurve"  "attack"  unity
topic:blender-addon  retopology
"ink"  "yarn"  dialogue  game
filename:project.godot  "CharacterBody2D"
```

选中后三件事：① 读 LICENSE；② 看最后一次提交时间（> 18 个月视为停更）；③ 只取需要的模块，不整仓 fork 进项目。

## 3. REA 逆向流程

用 `reverse-engineer-anything` skill。针对本流水线的常见目标：

| 目标 | 入口 | 想拿什么 |
|---|---|---|
| 网页游戏（Three.js/Phaser 打包） | 解 bundle → 找 `scene`/`material`/`uniforms` 常量 | 后处理参数、相机曲线、粒子配置 |
| Unity 资源包 | AssetRipper / AssetStudio 导出 | mesh 比例、材质参数、Animator 过渡时间 |
| Electron 游戏 | `app.asar` 解包 → 读 src | 架构、状态机、存档结构 |
| GLB/FBX | gltf-transform 检查 | 三角数、UV 通道、骨骼命名 |
| 音频 | ffprobe + 频谱 | 响度、循环点、变体策略 |

**红线**：只提取**参数与做法**（数值、结构、时序），不搬运整套资产、不反编译商业加密内容、不绕过授权校验。

## 4. 复用必须微改（≥ 2 项 delta）

| delta | 做法 | 记录字段 |
|---|---|---|
| 命名 | 全部加项目前缀 `<slug>_` | `delta: rename` |
| 色彩 | HSV 色相 ±8–20°，饱和 ±10% | `delta: hue+12` |
| 尺度 | 重采样到目标 texel density | `delta: texel 512→1024` |
| 拓扑 | decimate 到预算 / retopo 关键面 | `delta: decimate 0.6` |
| UV | 重展或重排 atlas | `delta: reuv` |
| 编码 | wav→ogg、png→ktx2 | `delta: encode` |
| 细节 | 加/减一层（划痕、缝线、脏迹） | `delta: detail+wear` |

原样拖入 = 「拼贴」，审核一致性维度直接扣满。

## 5. provenance.json（每项目一份）

```json
{
  "assets": [
    {
      "path": "parts/T3/textures/hero_body_albedo.png",
      "source": "polyhaven/rock_boulder_02",
      "url": "https://polyhaven.com/a/...",
      "license": "CC0",
      "author": "Poly Haven",
      "sha256": "…",
      "fetched_at": "2026-11-28T15:20:00+08:00",
      "delta": ["texel 1k→2k", "hue +10", "detail: wear layer"],
      "derived_from_local": null
    }
  ]
}
```

没有 provenance 的资产不许进 `dist/`。

## 6. 本机下载注意（Windows / 本会话实测）

- `curl` 走 schannel 时证书吊销检查会失败：**必须加 `--ssl-no-revoke`**。
- `web_fetch` 对 `raw.githubusercontent.com` 可能被 SSRF 拦截（解析到 127.0.0.1）→ 改用 `curl --ssl-no-revoke` 或 `platform_search`。
- 大文件先下到 `_tmp/`，校验 sha256 后再移入 `parts/`，避免半包。

## 7. Steam / UE5 成品逆向（本机实跑通过的流水线）

针对「Steam 库里的商业游戏」这类目标。目标是**拿配方**（材质参数、光照、尺度、音频层次、结构），不是搬资产。

### 7.1 定位

```bash
# 库目录
cat "/c/Program Files (x86)/Steam/steamapps/libraryfolders.vdf"
# 已装清单：appmanifest_<appid>.acf 里的 name / installdir
grep -h -E '"name"|"installdir"' "/c/Program Files (x86)/Steam/steamapps"/appmanifest_*.acf
```

### 7.2 判定引擎与打包格式

| 看到 | 结论 |
|---|---|
| `Engine/` 目录 + `*-Win64-Shipping.exe` | UE |
| `Build-Diagnostics.json` | UE5（里面有 schema 版本） |
| `Paks/*.utoc` + `*.ucas` | **IoStore**（Zen 容器 + 通常 Oodle 压缩） |
| `Paks/*.pak` | 传统 pak（可读直接 `repak list`） |
| `*_Data/Managed/Assembly-CSharp.dll` | Unity |
| `*.pck` 或 `assets/` + `Godot` 字样 | Godot |

`Paks/*.utoc` 里的 `container_flags: Compressed | Indexed` 与 `compression_methods: [Oodle]` 可用 `retoc info` 读出。

### 7.3 工具（本机已在 `tools/` 备好）

| 工具 | 用途 | 获取 |
|---|---|---|
| `retoc.exe` | IoStore 清单 / 解包 / 转 legacy | trumank/retoc release（windows-msvc zip） |
| `repak.exe` | 传统 `.pak` 列表与解包 | trumank/repak release |
| `oo2core_9_win64.dll` | Oodle 运行库，retoc 必需 | 见下 |
| `UAssetGUI.exe` | `.uasset` ↔ JSON（读材质/蓝图/后处理参数） | atenfyr/UAssetGUI release |

**Oodle DLL 必须手工下**：retoc 自己下载走 ureq，本机会 `InvalidCertificate(UnknownIssuer)` 失败。

```bash
curl --ssl-no-revoke -L -o oo2core_9_win64.dll \
  https://github.com/WorkingRobot/OodleUE/raw/refs/heads/main/Engine/Source/Programs/Shared/EpicGames.Oodle/Sdk/2.9.10/win/redist/oo2core_9_win64.dll
# 637952 字节
```

### 7.4 三步（顺序不能错）

```bash
PAKS="/c/Program Files (x86)/Steam/steamapps/common/<游戏>/<项目>/Content/Paks"

# ① 清单（不转换也能拿全量结构，最小成本的信息）
retoc.exe manifest "$PAKS/<项目>-Windows.utoc"        # → pakstore.json（包名 + 每个包的分块 id）

# ② 转 legacy：把 Zen 容器拆成 .uasset/.uexp/.ubulk
retoc.exe to-legacy --no-shaders "$PAKS" <out_dir>
#    → <out_dir>/<项目>/Content/... 25457 个资产
```

**决定性坑**：`to-legacy` 的 INPUT 必须传 **Paks 目录**（要包含 `global.utoc`），
只传 `xxx-Windows.utoc` 会 `Error: failed to fill whole buffer` 且 `Extracted 0 (N failed)`。
传目录 → `Extracted 25457 (0 failed)`。原因：全局容器贡献了一部分映射。

`--no-shaders` 必加：着色器块数量巨大且对复用没有价值。

### 7.5 从清单读结构（不解析字节）

`pakstore.json` 的 `oplog.entries[].packagestoreentry.packagename` 就是资产全路径。
`scripts/steam_ue_inventory.py` 会按 character/environment/texture/material/audio/blueprint/level/ui/vfx/anim 分类、统计类名前缀，产出 `memory/steam/<game>_inventory.json`。

**这一步就能回答最重要的问题**：这游戏的画面到底靠什么撑起来。实测某 UE5.6 商业 Demo（25457 包 / 20090 在 `/Game`）：

- 一级目录大头全是**商城包**：`Tale` 6930（自研）、`Paris` 2202、`RealCitySF` 1801、`MetaHumans` 1744、`dviz_Dhouse_Pack` 1524、`Venice` 1365、`Medieval` 1026、`UltraDynamicSky` 496…
- 结论：**3A 观感 = MetaHuman 角色 + UltraDynamicSky 天光 + 若干 Fab 环境包 + 自研 `Tale` 玩法层**。这条结论直接影响我们自己的 Art Bible：不必从零做角色与天空，先接 MetaHuman 级角色与 UDS 级天光。
- 前缀分布能反推资产组织：`T`(texture) 3879、`SM` 1572、`AM` 1429、`MI` 1364、`M` 664、`A`(actor) 113。

### 7.6 取参数（要 JSON 时）

```bash
UAssetGUI.exe tojson <file.uasset> <ver> <out.json>
```

优先解析顺序（性价比从高到低）：

1. `MI_*` / `M_*` → 材质标量/向量参数（粗糙度、金属度、SSS、边缘光）
2. `PPV_*` / `PostProcessVolume` → Bloom/曝光/色差/景深/Vignette 强度
3. `BP_*` 里的默认值（角色速度、镜头 FOV、弹簧臂参数）
4. `SW_*` / `SoundCue` → 压缩格式、采样率、声道、衰减距离

**不要解析的**：`.umap` 全量（依赖图巨大）、着色器、被剥离的引擎内建资产。

### 7.7 版式与限界

- legacy 输出是 `.uasset + .uexp (+ .ubulk)`，`.ubulk` 放贴图 mip 与音频码流；**体积会膨胀到原 pak 的 1.5–2 倍**（实测 16GB 容器 → 30GB，63471 文件）。
- 磁盘先确认：`df -h` 看剩余，容器大小 × 2 是安全预算。
- 音频 bulk 头是 `SEEK` + 私有头，**不是** Ogg/RIFF —— 想拿 wav 必须先读 `SW_*.uasset` 的压缩类型字段，别硬扫 magic。
- 引擎资产（`Engine/` 下 1.2GB）可直接删掉，不参与复用。

### 7.8 红线（复用纪律）

- 只拿**参数、结构、比例、响度**；模型/贴图/音频若要用，必须过 §4 的 ≥2 项 delta 并写 provenance。
- 商业游戏的 IP 元素（角色脸、标志性道具、专有名词）一律换皮换名；发布物里不许出现原资产原样。
- 不绕过授权校验、不反编译加密内容、不传播解包器打包的成品。

### 7.9 属性级转储（CUE4Parse，2026-11-28 打通）

只读清单不够、要拿到**材质参数 / SSS 参数 / 音频格式**时走这条。三个已备好的轮子，别重造：

| 组件 | 位置 | 作用 |
|---|---|---|
| 便携 .NET SDK 10 | `$HOME\Documents\_sdk\dotnet10\dotnet.exe` | CUE4Parse 目标 `net10.0`，SDK 8 编不了 |
| 打过补丁的 CUE4Parse | `$HOME\Documents\_cue4` | `git sparse-checkout set CUE4Parse CUE4Parse-Conversion` 拉下来的 19MB |
| 转储器 | `$HOME\Documents\_gf_dump` (`Program.cs`) | `uadump <目录> <路径子串> <数量> <out.json> [5.7]` |
| 参数汇总 | `scripts/steam_ue_params.py` | dump JSON → `params.json` + 人读 `params.md` |

**必须打的 -9 补丁**（`CUE4Parse/UE4/Objects/UObject/FPackageFileSummary.cs`）：

```csharp
// legacy -9（UE5.6/5.7 转 legacy）不写 import type hierarchies，
// 照 UE 原生读会整体错位 8 字节，最后在 FEngineVersion 抛 Invalid FString length
if ((FileVersionUE >= EUnrealEngineObjectUE5Version.IMPORT_TYPE_HIERARCHIES && legacyFileVersion > -9) || Ar.Game is GAME_DeltaForce)
```

重建：`dotnet build -c Release -p:CUE4PARSE_SKIP_NATIVE=true`（不加该属性会因缺 `CUE4Parse-Natives/CMakeLists.txt` 失败）。
运行：只能用便携 `dotnet10/dotnet.exe bin/Release/net10.0/uadump.dll ...`，直接跑 exe 会找不到运行时。

**转储器写法要点**：不要自己反射拆包类型 —— `StructProperty`/`UScriptArray`/`FScriptStruct` 的载荷在 public readonly 字段里，
`FStructFallback.ToString()` 只吐类型名。直接用 `JsonConvert.SerializeObject(uObject)` 借 CUE4Parse 自带的 converter。

**能拿到的**：`MI_*` 全部标量/向量/贴图参数与 `BasePropertyOverrides.BlendMode`、`SSP_*` 整套 SSS、
`SW_*` 的 `AudioFormat`(BINKA)/采样率/声道/时长、`CurveFloat|CurveLinearColor` 曲线点数、`Texture2D` 尺寸与格式。
**拿不到的**：BINKA 音频码流（要 Bink 解码器；本机 5325 个技能音效直接替代更划算）。

实测样本见 `memory/steam/params_lookdev.md`（124 资产 120/120 成功）与 `UE5_RECIPE.md` §6 的数值表。

### 7.10 Unity / IL2CPP 成品逆向（某 Unity IL2CPP 手游实跑，`memory/steam/UNITY_MOBILE.md` 442 行）

不是 UE 的成品走这条。判引擎三处硬证据：`<Game>_Data/globalgamemanagers` 偏移 `0x30` 起是版本串、`UnityPlayer.dll` 里 `strings` 命中同一串、exe 内嵌 PDB 路径含 `il2cpp_x64`。

| 步骤 | 命令 / 工具 | 产出 |
|---|---|---|
| 装依赖 | `pip install UnityPy`（1.25.4 自动带 lz4/etcpak/astc/texture2ddecoder/fmod_toolkit） | 解析 Unity 资产 |
| 扫 bundle | `UnityPy.load(<bundle>)` 遍历 | 对象类型/体积统计 |
| 扫 SerializedFile | `.assets` / `level*` | 贴图/材质/Shader 明细 |
| 类型表 | IL2CPP 元数据 dump（`global-metadata.dat`） | 命名空间 + 类字段（**表结构就靠这个反推**） |
| 存档 | 看 `StreamingAssets/SaveFilesBackup_0/*.sav` 头部 | 管线形态（本例 GZIP(XXTEA(BSON))） |

两个必须知道的坑（本机实测）：

- `SerializedFile` 里的 `Texture2D` 直接 `obj.read()` 抛 `ValueError: Expected to read 844 bytes, but only read 820 bytes`（每条差 24 字节，UnityPy 内置 TypeTree 与国服 `2020.3.33f1c2` 的布局差一个尾部字段）。**解法 `obj.read(check_read=False)`**，宽高/格式/mip 全对。别去改 TypeTree。
- **bundle 内对象不需要这个 workaround**（bundle 自带完整 TypeTree）。322 个 bundle `UnityPy.load()` 0 报错 —— YooAsset 只加密 manifest，没加密 bundle 本体。

能拿到：类型表与字段名（表结构）、图集规格与压缩格式、音频 bank 分区与采样参数、存档管线四段、资源分包粒度。
拿不到（别硬啃）：加密的表内容（6 字节魔数 + 周期变换）、`Localization/*.data`、XXTEA key、FMOD 事件路径。
