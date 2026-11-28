# game-forge 的记忆（三本账）

| 文件 | 记什么 | 谁写 | 什么时候读 |
|---|---|---|---|
| `inventory.json` · `INVENTORY.md` | **本机有什么**：引擎、工具链、前作工程、可复用资产（模型/贴图/音频/字体） | `scripts/scan_disk.py` | 每次激活（超过 7 天就重扫） |
| `ledger.json` | **做过什么、结果如何**：任务键 → 状态 / 产物 / 证据 / 失败原因 | `scripts/ledger.py` | 每步动手前 `query` |
| `provenance.json` | **外部资产的来源与改动**：URL/路径、许可、delta | 施工子代理 | 审核时逐条核对 |

外加 `REUSE.md`：人工从 inventory 里挑出的高价值清单（前作、素材库、音频库、字体），带「能干什么 / 怎么改」。

规则：

1. 这三本账缺任何一本，下一次会话就会重做已经做过的事。
2. `inventory` 只读自动生成，不许手改；要补就把结论写进 `REUSE.md`。
3. `ledger` 只增不改（除状态迁移）；失败条目必须带 `note` 写清原因，那是给下一次的自己看的。
4. 会话交接只带 `PLAN.md` + `DECISIONS.md` + `ledger stats` 摘要，不带历史推理。
