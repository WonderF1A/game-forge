# 21 · 独立输入（dsh-independent-input）与降级链

上游插件：`dongcaodeliyu/dsh-independent-input`。它把「操作鼠标键盘」从悬浮球里拆出来，**不移动主人真实光标、不抢焦点**：点击/输入/按键/滚动/拖拽都必须带目标窗口 `hwnd`，只向那个窗口发 UIA / 窗口消息。

## 1. 能力表（工具名 `independent_input`，均以 `action` 区分）

| action | 用途 | 本 skill 里用在哪 |
|---|---|---|
| `status` | 是否暂停 / 主人最近输入 / 前台窗口 / AI 光标 | 开工前确认没被暂停 |
| `windows` | 列可见顶层窗口（hwnd/标题/矩形/进程） | 找 Unity / Blender / 浏览器 hwnd |
| `capture` | 截前台窗口或指定 rect / full | 编辑器状态取证、验收截图 |
| `click` | 单击/双击/右键（UIA → 窗口消息） | 点菜单、点导入、点 Play |
| `type` | 输入文字（WM_SETTEXT / UIA Value / WM_CHAR，不聚焦） | 填路径、填参数、改数值 |
| `key` | 组合键（ctrl+c / alt+tab / enter） | 快捷键、确认对话框 |
| `scroll` | 滚轮 | 长列表、时间轴缩放 |
| `drag` | 拖拽 | 拖资源进场景、拖关键帧 |
| `move` | 只移动 AI 光标覆盖层 | 演示、指向 |
| `pause` / `resume` | 暂停 / 恢复 | 主人要亲自操作时立刻 pause |
| `overlay` | 显示/隐藏光标 | 录制验收时隐藏 |

## 2. 调用约定（照抄）

```
1) independent_input(action="status")                    # 确认未暂停
2) independent_input(action="windows")                   # 取目标 hwnd
3) independent_input(action="capture", hwnd=<hwnd>)      # 先看一眼，别瞎点
4) independent_input(action="click", hwnd=<hwnd>, x=..., y=...)   # 或 target=UIA 名称
5) independent_input(action="capture", hwnd=<hwnd>)      # 点完必须再截一张作为证据
```

- **每次点击后都要截图**，否则审核子代理不认（「无证据的分不算」）。
- 主人正在用时**不要**主动 pause（插件默认就不抢）；只有主人明确说「我来」才 `pause`。
- 全局急停是 **Ctrl+Alt+Q**，不要试图绕过。
- 滑块/拖拽类优先用 `drag` 而不是连点；连续 3 次点不中 → 换 UIA 元素名，别继续点同一坐标。

## 3. 降级链（上游不可用时按序降）

| 级 | 手段 | 适用 | 代价 |
|---|---|---|---|
| L1 | `independent_input` | 所有 Windows GUI | 不抢焦点，首选 |
| L2 | DSH `windows_desktop`（Screenshot / Click / Type / windows） | 需要真实点击时 | 可能动真实光标 |
| L3 | Python `pyautogui` / `ctypes` + `SendMessage(WM_LBUTTONDOWN)` | L1/L2 都不可用 | 容易点错，必须截图验证 |
| L4 | `ego_*`（agent 浏览器）/ `cdp-headless-verify` | Web 游戏、Three.js 页面验收 | 只覆盖浏览器 |
| L5 | `blender_rt_*` / `blender_python`（bpy 直接改场景） | Blender 内部操作 | 不需要鼠标，最稳 |
| L6 | 纯代码生成（不点 UI）：写脚本 → 命令行跑 → 读输出 | CI 式构建 | 需要引擎支持 CLI |

**原则：能用 L5/L6 就不上 GUI。** 点 UI 是最后手段，因为不可复现。

## 4. 抢焦点禁令

- 不用 `physical` 通道；不用 `SetForegroundWindow`；不 `AttachThreadInput`。
- Unity 独立版走 Raw Input，**别人替它点鼠标一律无效**——要验「点过之后」只能加临时自点协程 + 环境变量开关，截完删掉（见 `unity-win-batch-build`）。
- 不修改主人的鼠标灵敏度、不改系统缩放、不隐藏任务栏。

## 5. 失败处理

| 现象 | 处理 |
|---|---|
| `windows` 里找不到目标窗口 | 窗口最小化 → 先 `capture full` 看桌面；仍无 → 用 L6 命令行启动 |
| 点击无效 | 换 UIA 名称 → 换坐标 → 换 L5 脚本；三次即止，别硬点 |
| 输入乱码（中文） | 用 `type` 的 WM_SETTEXT 通道；或先写进剪贴板再 ctrl+v |
| 截图全黑 | 目标用 GPU 独占全屏 → 改窗口化或无边框；或用引擎自带截图 API |
