# 子代理 BRIEF 模板（八字段，缺一不派）

复制下面整段，只替换 `{}` 内容。字段缺失 = 子代理会自由发挥 = 返工。

---

```markdown
# ROLE
你是 game-forge 的 {TRACK_NAME} 施工子代理（赛道 {TRACK_ID}）。只做这一条赛道，不碰其他赛道。

# PROJECT
- 项目：{PROJECT_NAME}（{ONE_LINE_PITCH}）
- 引擎：{ENGINE} {VERSION}，路径 {ENGINE_PATH}
- 工程根：{PROJECT_ROOT}
- Art Bible：{PROJECT_ROOT}/ART_BIBLE.md（**必读**，颜色/字体/尺寸/材质风格以此为准）
- 你的输出目录：{PROJECT_ROOT}/parts/{TRACK_ID}/

# TASK
{一段话讲清这一条赛道要交什么，含数量：例如「3 个角色：主角/精英兵/Boss，各含 body + 2 套武器」}

# CONSTRAINTS（硬性）
- 尺寸单位：1 unit = 1 m；角色身高 {x} m
- 三角预算：{角色 ≤ N / 道具 ≤ M / 场景单件 ≤ K}
- 贴图：{2048 / 1024}，PBR Metallic-Roughness，共享 {N} 个材质槽
- 命名：`T{NN}_{类别}_{名字}_{变体}`，例 `T2_chr_hero_base`
- 不动：{不能改的目录/文件}
- 不引入新依赖；不放临时文件到工程根

# PRIOR ART（先查，别重复造）
1. 账本：`python ~/.dsh/skills/game-forge/scripts/ledger.py query --key {TRACK_KEY}`
2. 本机资源：`{PROJECT_ROOT}/../GAME_FORGE_MEMORY/inventory.json`（按 tags 搜）
3. 外部：按 references/50-resource.md 的检索矩阵找 CC0/开源件，找到就微改（≥2 处改动）并记 provenance
4. 已有 `parts/` 里的东西能复用就复用，但必须改到不撞脸

# DELIVERABLES
- {文件清单，具体路径}
- `{parts/T{NN}/REPORT.md`：做了什么、参数、遗留问题

# ACCEPTANCE（自检通过才回传）
- [ ] `check_frame.py` 全 PASS（渲染类）或 `check_mesh.py` 全 PASS（模型类）
- [ ] {赛道专属验收条目 2–5 条，取自 references/30-tracks.md}
- [ ] 无 TODO / 无 placeholder 资产 / 无 default 材质
- [ ] 文件能被子代理之外的人直接打开

# EVIDENCE（必须给）
- 截图/渲染：`{parts/T{NN}/evidence/*.png`，至少 {3} 张，含 1 张全景 1 张特写
- 指标 json：`.../evidence/metrics.json`
- 若做了动画：{2} 张关键帧接触表

# RETURN FORMAT（严格，缺段视为未完成）
ARTIFACTS: 路径列表
EVIDENCE: 路径列表
CHECKS: 通过的检查 + 关键数值
LEDGER: 你登记/更新了哪些 key（用 ledger.py 实际执行过的）
NOTES: ≤5 行，讲坑与后续建议

# 禁止
- 禁止改其他赛道目录
- 禁止把「差不多」写进 REPORT
- 禁止跳过 evidence 直接说完成
- 禁止问「要不要我继续」——一次做完再回传
```

---

## 派发检查清单（主控用）

1. 八字段是否都填了？`{` 残留 = 没填完。
2. 输出目录是否互不重叠？（同目录两个子代理 = 必然冲突）
3. 是否给了「先查账」的 key？（没给就会重做）
4. 预算是否写了数字？（没数字 = 子代理自己定 = 超标）
5. 验收是否可机器判定？（「好看」不合格，「flat_ratio < 0.32」合格）
