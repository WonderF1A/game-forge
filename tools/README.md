# tools/ · REA 工具链

> 全部是从 GitHub release 落的单文件 exe，**不装、不注册、不留服务**。用完可以整个目录删掉，下次按需重下。

| 文件 | 版本 | 干什么 | 关键注意 |
|---|---|---|---|
| `retoc.exe` | 0.1.5 (trumank/retoc) | IoStore：`manifest` 出包清单、`to-legacy` 把 utoc/ucas 转成传统 `.uasset/.uexp/.ubulk` | ① `to-legacy` 的输入**必须是整个 Paks 目录**（含 `global.utoc`），只传主 utoc 会 `failed to fill whole buffer` + `Extracted 0`；② 首次跑要 Oodle DLL，见下 |
| `repak.exe` | 0.2.3 | 传统 `.pak`（UE4/UE5 `<5.4` 常用）列表/解包 | 对 IoStore 无效，别拿它怼 `.utoc` |
| `oo2core_9_win64.dll` | Oodle 2.9.10 | Oodle 解压运行库，必须与 `retoc.exe` 同目录 | retoc 自下载走 ureq，本机证书链会报 `InvalidCertificate(UnknownIssuer)` → 手工从 `WorkingRobot/OodleUE` 下 `Engine/Source/Programs/Shared/EpicGames.Oodle/Sdk/2.9.10/win/redist/oo2core_9_win64.dll`（637,952 字节） |
| `pakstore.json` | — | 某 UE5.6 商业 Demo 的包清单缓存（25457 包 / `/Game` 20090） | 结构分析的入口，`scripts/steam_ue_inventory.py` 读它 |

**已删除且不要再用**：`UAssetGUI.exe`（对 UE5.6 包抛 `System.OutOfMemoryException`，且异常只写剪贴板不弹窗）、`FModel`（纯 GUI，二进制里 `--cli/--help/Usage:` 全为 -1）。属性级转储走 CUE4Parse，见 `references/50-resource.md` §7.9。

**下载姿势**：`curl --ssl-no-revoke -L -C - --max-time 120 <url> -o out.zip`（本机不加 `--ssl-no-revoke` 会 `CRYPTIC_E_NO_REVOCATION_CHECK`；GitHub 限速时用 `-C -` 循环续传）。
