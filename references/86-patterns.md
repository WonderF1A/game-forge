# 86 · 从成品抄架构（不是抄美术）

> 用途：开始 S01 之前，先把这 10 条骨架过一遍，选 3–5 条进 Art Bible/技术方案。
> 全部来自实测逆向，来源见 `memory/steam/`（某 UE5.6 商业 Demo = UE5 3D；某 Unity IL2CPP 手游 = Unity 2D；某插帧/放大工具 = 原生 C++ 后处理链）。

## A. 内容管线（省两个月返工的地方）

1. **表驱动实体**：一行 = 一个实体，数值 + 成长 + 资源路径 + 对白引用全在同行。程序只写系统不写内容。
   - 抄法：宽表拆 `Core/Attributes/Visual/Progression` 四组；字符串引用加**导出期外键校验**；列名当 ABI 对待。
   - 反例：`DeafultWeaponConfigPath`、`MianPropertyID` —— 拼错一次就永久进表。
2. **演出 = 一行数据**：`对白表` 同时持有 `背景/音乐/音效/语音/CG/动画/语速`，演出层只做解释器。
   - 抄法：事件命名用命名空间 `event:/char/<id>/voice/<line>`，不用口语名；对白行加**语音时长 + 字幕时间轴**列（否则口型只能运行时猜）。
3. **分包边界 = part 边界**：`part → 三类（角色/特效/UI）→ 一功能一包`，manifest 带依赖，切 part 卸载。
   - 抄法：8–20MB/包（别学 7 资源/包 → 322 包）；包名带语义前缀 `part01_char_<hash>`；加完整性校验与回滚。
4. **存档四段式**：`Encoder → Cryptor → Compressor → Persistent` 可插拔；进度与设置分文件；槽位摘要单独存（存档列表不反序列化全档）；备份槽 + 槽位缩略图。
   - 抄法：AES-GCM（别用 XXTEA）、MessagePack/CBOR（别用 BSON）、**必须有 schema 版本号 + 迁移链**。

## B. 2D / UI

5. **角色七件套命名**：`<name>.json` 骨架 + `<name>.png` 图集 + `_atlas` + `.atlas.txt` + `_controller` + `_material` + `_skeletondata`，工具按前缀自动装配。
   - 抄法：统一运行时版本；**加 LOD**（远距降骨架/切静帧）；图集按"打开哪个界面加载哪个"切，卸载边界 = 界面边界。
   - 贴图规格红线：4096² 上限、RGB/A 分通道而不是整张 RGBA、**必须有 mip**（本例 84% 无 mip，缩放必闪）。

## C. 3A 3D 的成色来自这四套系统（UE5 实测）

6. **Lookdev 分层**：皮肤走 SSS（MeanFreePath #A06753 / distance 0.3 / Extinction 18.6）+ 微细节贴图分区域毛孔（tiling 44）；
   眼 = 眼球（IoR 1.41、limbal ring 0.78）+ 泪膜（translucent、opacity 0.015、depth offset 0.1）两层，缺一层就是"死眼"。
7. **天空/时段**：115 个参数的天空系统 + 每个时段一个 lighting 子关卡 + 一个 sound 子关卡。
   自己实现时按 `memory/steam/UE5_RECIPE.md` §6.6 的清单逐项对，最容易漏 `Mie Anisotropy`、`Volumetric Cloud Max Trace Distance`、`Exposure Bias`。
8. **世界分区**：5×5 map tile + 每个 tile 一个 `_NP_Final_<date>` 数据层 + 地形 10 层 LayerInfo。
   这条直接治 P27 泥土平整（单一平铺地面 = 一眼假）。
9. **一骨架 + 海量 Montage**（本例 `SK` 42 / `AM` 1429）：动画预算花在剪辑上，不在骨架上。

## D. 表现层工程（不限引擎）

10. **帧节奏优先于帧率**：p99 帧时间 < 16.6ms > 平均 60fps；动态分辨率 0.70–1.00 带滞回；CAS 两 pass 上采样；**HUD 独立全分辨率通道**。
    详见 `references/30-tracks.md` T13.1（配方来自 某插帧/放大工具 逆向）。

## 使用方式

- 开工前：从这 10 条里勾 3–5 条，写进 `slice.md` 的"架构决定"段，并在 ledger 记 `ARCH:<id>`。
- 不要 10 条全上：S01 是 vertical slice，架构只上**会被后面每一片复用**的那几条（表驱动、存档、分包）。
- 抄架构不算 delta：抄的是做法，产物仍须自己写；抄来的**资产**才需要 §4 的 ≥2 项微改 + provenance。
