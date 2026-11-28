# 60 · 账本：防循环与复用

目标：**做过的不重做，想过的不重想，失败的不盲试。**

## 1. 任务键

```
<track>:<slug>:<action>[:<variant>]
例：model:hero:retopo
    anim:hero:attack
    ui:hud:layout
    audio:combat:hit-variants
```

规范化：小写、去空白、标点转 `-`、连续 `-` 合一。`scripts/ledger.py` 自动做。

## 2. 状态机

```
open ──done──> done
  │              │
  ├──failed──> failed ──(换参数/换路径)──> open(新条目, parent=旧id)
  │              │
  └──blocked──> blocked（3 次失败后，必须上报主人）
done ──(资产变更)──> superseded
```

## 3. 命令

```bash
L="python ~/.dsh/skills/game-forge/scripts/ledger.py"

$L init                                      # 建 memory/ledger.json
$L query --key model:hero:retopo             # 精确 + 模糊（相似度 > 0.82）
$L query --key anim:hero --all               # 前缀查整条赛道
$L add   --key model:hero:retopo --track T2 --title "英雄 retopo" \
         --artifact parts/T2/hero.blend --note "从 18k 降到 9k"
$L done  --key model:hero:retopo --artifact parts/T2/hero_final.glb --evidence parts/T2/evidence/wire.png
$L fail  --key model:hero:retopo --note "nonmanifold 27，耳部布尔残留" --parent <旧id>
$L blocked --key model:hero:retopo --note "三次失败：布尔/权重/UV 均崩"
$L stats                                     # 各状态计数
$L dump --track T2                           # 整条赛道
$L gc --days 30                              # 归档旧 done
```

## 4. 三条去循环判据（每次动手前跑）

1. **产物存在性**：`artifact` 路径存在且大小 > 0 → 直接 `link`，不重做。
2. **失败原因复用**：同 key 有 `failed` → 读 `note`，**禁止用同样方法**；换实现、换参数、换来源。
3. **推理链复用**：`build/<slug>/notes/<key>.md` 存在 → 读它，接着写；不要从零重推。已有结论记录在 `DECISIONS.md`，只读不议。

## 5. 「略去之前有过的思考链」

- 定过的选型、配色、命名、参数 → 只写结论进 `DECISIONS.md`，**不再重述论证过程**。
- 需要回顾时读 `DECISIONS.md` 那一条，不重新推导。
- 会话被压缩/换人接手时，只交接 `PLAN.md` + `DECISIONS.md` + `ledger` 摘要，不交接长推理。

## 6. 反循环红线

| 症状 | 判定 | 处理 |
|---|---|---|
| 同一个 key 出现 3 条以上 `failed` | 循环 | 标 blocked，换赛道或换方案，上报 |
| 两个子代理做同一件事（key 重复且都 open） | 冲突 | 保留先到者，后者转 patch |
| 反复「再试一次」但没有新信息 | 循环 | 必须写出「这次和上次差在哪」才允许重试 |
| 重读同一文件 3 次以上 | 无效循环 | 结论落 `DECISIONS.md`，后面只读结论 |

## 7. 与 inventory 的关系

- `inventory.json` 记**本机有哪些资源**（扫盘）。
- `ledger.json` 记**做过什么、结果如何**（施工）。
- `provenance.json` 记**每个外部资产的来源与改动**（合规）。
- 三者合起来才是「本 skill 的记忆」。任何一条缺失，下一次会话就会重做。

## 8. 会话交接格式

`PLAN.md` 第一段固定：

```
TASK AS OF: 2026-11-28T15:40+08:00 · 三分之外 ARPG vertical slice
DONE: T1 T2 T3(70%)
OPEN: T3 uv-atlas, T4 attack, T7 artpass
BLOCKED: none
NEXT: 先收 T3 uv-atlas（key material:hero:atlas）
```

新会话读这一段就能接上，不需要读历史对话。
