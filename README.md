# omo-switch

一键在 **OMO 编排模式**（Sisyphus/Atlas 多代理）与 **opencode 原生模式**（build/plan）之间切换，**不卸载、不删除任何组件**。

## 问题

安装 `oh-my-openagent` 插件后，opencode 的内置 `build`/`plan` agent 消失，按 `Tab` 只能看到 OMO 的 Sisyphus/Atlas。有些场景（日常问答、轻量编辑）不需要重型编排，但 OMO 的系统提示词占 ~11k tokens，每轮对话都要付这个税。

## 方案

只在配置层面摘除/恢复 `plugin` 数组中的 `oh-my-openagent` 条目：
- **LITE 模式**：移除 plugin → build/plan 回归，首轮 ~8-12k tokens
- **FULL 模式**：恢复 plugin → Sisyphus/Atlas 编排，首轮 ~28-32k tokens

切换 = 双击 bat 或运行一行命令 → 重启 opencode 生效。**绝不触碰** mcp、provider、agent、skills、commands 或任何其它配置段。

## 快速开始

```bash
# 1. 克隆或下载本仓库
git clone https://github.com/CeliaVelezbgf/Open-close-the-opencodeOMO-OMO-SWITCH.git
cd omo-switch

# 2. 首次运行（创建模板 + 桌面快捷方式）
python omo_switch.py setup

# 3. 切换模式（显式命令，推荐：不会切反）
python omo_switch.py on     # 打开 OMO（FULL 编排模式）
python omo_switch.py off    # 关闭 OMO（LITE build/plan 模式）
python omo_switch.py status # 查看当前状态
# 或双击 omo-toggle.bat，按提示输入 off / on

# 4. 重启 opencode
```

## 文件结构

```
omo-switch/
├── omo_switch.py        # 核心引擎（跨平台）
├── omo-toggle.bat       # Windows 双击切换（输入 off/on，防误判）
├── omo-toggle.sh        # macOS/Linux 切换
├── README.md            # 本文件
└── OMO_SWITCH_GUIDE.md  # 详细指南（供任意 AI 助手执行）
```

## 如何让任意 AI 助手帮你执行

把 `OMO_SWITCH_GUIDE.md` 的完整内容粘贴给任意 AI（Claude、GPT、Gemini、Qwen 等），说"按这个指南帮我配置 OMO 开关"即可。指南包含：
- 精确的配置路径检测逻辑
- 文本级剥离正则（保留 JSONC 注释）
- 模板创建 + 切换脚本完整代码
- 验证清单 + 回滚步骤
- 反模式禁令（防止 AI 误操作）

## 原理

```mermaid
flowchart LR
  A[OMO FULL<br/>Sisyphus/Atlas] -->|toggle| B[LITE<br/>build/plan]
  B -->|toggle| A
```

opencode 启动时读取全局配置文件的 `plugin` 数组。OMO 插件在启动钩子里重写 agent 注册表并设置 primary agent。移除 plugin 条目 → 插件不加载 → 内置 agent 回归。

## 安全保证

- ✅ 只编辑 `plugin` 键
- ✅ 模板 = 原件副本，随时可回滚
- ✅ 保留 JSONC 注释和格式（文本级编辑，不用 json.load 重写）
- ✅ 不碰 mcp、provider、agent、skills、commands
- ✅ 不删除插件包本体（切换 = 配置层面，不是卸载）

## FAQ

**Q: 切换后没生效？**  
A: 必须重启 opencode。配置改动在启动时加载。

**Q: 我改了配置，切换后改动丢了？**  
A: 切换逻辑会先同步当前配置到对应模板，再恢复另一模板。两侧的自定义修改都保留。

**Q: 我的 plugin 数组里还有其它插件？**  
A: 只移除 `oh-my-openagent` 条目，其它插件保留。

**Q: 配置文件里没有 plugin 键？**  
A: 本就 LITE 模式，切换为无操作。

**Q: 为什么用 on/off 而不是 toggle？**  
A: toggle 是双向翻转，不知道当前状态时容易点反（已经 OFF 时再 toggle 会变 ON）。显式 on/off 幂等，重复执行不改变状态，防误判。

## License

MIT（或用户自选）
