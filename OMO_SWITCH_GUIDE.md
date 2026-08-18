# OMO 开关指南（供任意 AI 助手执行）

> **给 AI 的提示**：把本文件完整内容粘贴给任意 AI 助手，说"按这个指南帮我配置 OMO 开关"即可。指南包含精确的检测逻辑、正则、代码和验证步骤。

## 0. 目标与背景

### 现象
安装 `oh-my-openagent` 插件后，opencode 按 `Tab` 循环 primary agent 时只剩 OMO 的 Sisyphus/Atlas，内置 `build`/`plan` 消失。

### 根因
OMO 插件在启动钩子里重写 agent 注册表并设置 primary agent。插件声明在全局配置文件的 `"plugin"` 数组里；同一目录的 `tui.json` 里可能也有一份（OMO 用于 TUI 集成）。

### 方案
只在配置层面摘除/恢复 `plugin` 数组中的 `oh-my-openagent` 条目，重启 opencode 生效。插件包本体、`~/.omo/omo.jsonc`、skills、mcp 一律不动。

## 1. 关键事实（执行前必读）

### 配置目录判定顺序（与 opencode 源码一致）

1. 环境变量 `OPENCODE_CONFIG`（显式指定文件路径）
2. `$XDG_CONFIG_HOME/opencode/`（Windows 若设置同样生效）
3. `~/.config/opencode/`（Windows: `%USERPROFILE%\.config\opencode\`）

### 配置文件名

优先 `opencode.jsonc`，其次 `opencode.json`；两者可同时存在并 deep-merge，`plugin` 可能出现在任一文件中 → 必须都检查。

### tui.json

与配置同目录的 `tui.json` 可能也含 `plugin` 数组（OMO 写入用于 TUI 集成）→ 一并处理。

### 生效方式

重启 opencode；`Tab` 循环 primary agents；插件移除后 build/plan 回归。

### 验证过的版本

opencode 1.18.x + oh-my-openagent 4.19.x

## 2. 安全边界（必须遵守）

- ✅ 只允许编辑 `plugin` 键
- ❌ 禁止触碰 `mcp`、`provider`、`agent`、`$schema` 及其它任何键
- ❌ 禁止 `json.load → json.dump` 重写整个文件（会破坏 JSONC 注释与格式）
- ✅ 必须基于原文件做文本级最小修改
- ✅ 只删 `oh-my-openagent` 条目；若 plugin 数组还有其它插件条目则保留
- ✅ 删除前先备份；所有操作必须可逆（模板即原件副本）

## 3. 手动执行步骤

### Step 1: 定位配置文件

**bash / zsh:**
```bash
echo "OPENCODE_CONFIG=$OPENCODE_CONFIG"
echo "XDG_CONFIG_HOME=$XDG_CONFIG_HOME"
ls -la "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/"
```

**Windows PowerShell:**
```powershell
echo "OPENCODE_CONFIG=$env:OPENCODE_CONFIG"
echo "XDG_CONFIG_HOME=$env:XDG_CONFIG_HOME"
$dir = if ($env:XDG_CONFIG_HOME) { "$env:XDG_CONFIG_HOME\opencode" } else { "$env:USERPROFILE\.config\opencode" }
Get-ChildItem $dir
```

找到 `opencode.jsonc` 或 `opencode.json`，以及 `tui.json`。

### Step 2: 剥离 OMO 条目（文本级正则）

对每个含 `plugin` 的文件执行两遍正则：

**1. 删除 OMO 条目行（多行格式）：**
```
^\s*"oh-my-openagent[^"]*"\s*,?\s*\n
```

**2. 删除因此空掉的 plugin 键（多行空数组）：**
```
^\s*"plugin"\s*:\s*\[\s*\]\s*,?\s*\n
```

**3. 删除单行 plugin 键（如 `"plugin": ["oh-my-openagent@latest"],`）：**
```
^\s*"plugin"\s*:\s*\[[^\]]*"oh-my-openagent[^"]*"[^\]]*\]\s*,?\s*\n
```

**Perl one-liner（macOS/Linux 自带 perl）：**
```bash
perl -i -pe '
  s/^\s*"oh-my-openagent[^"]*"\s*,?\s*\n//;
  s/^\s*"plugin"\s*:\s*\[\s*\]\s*,?\s*\n//;
  s/^\s*"plugin"\s*:\s*\[[^\]]*"oh-my-openagent[^"]*"[^\]]*\]\s*,?\s*\n//;
' opencode.jsonc tui.json
```

**Python 等价实现：**
```python
import re

ENTRY_RE = re.compile(r'^[ \s]*"oh-my-openagent[^"]*"[ \s]*,?[ \s]*\r?\n', re.M)
EMPTY_ARRAY_RE = re.compile(r'^[ \s]*"plugin"[ \s]*:[ \s]*\[[ \s\r\n]*\][ \s]*,?[ \s]*\r?\n', re.M)
SINGLE_LINE_PLUGIN_RE = re.compile(r'^[ \s]*"plugin"[ \s]*:[ \s]*\[[^\]]*"oh-my-openagent[^"]*"[^\]]*\][ \s]*,?[ \s]*\r?\n', re.M)

def strip_omo(text):
    text = ENTRY_RE.sub("", text)
    text = EMPTY_ARRAY_RE.sub("", text)
    text = SINGLE_LINE_PLUGIN_RE.sub("", text)
    return text
```

### Step 3: 创建模板 + 切换脚本

**ON 模板** = 当前文件原样副本  
**OFF 模板** = 剥离后的文件

**切换逻辑** = 双向同步互换：
1. 检测当前配置是否含 `oh-my-openagent`
2. 若含（ON 态）：把当前配置同步到 ON 模板，再把 OFF 模板拷回当前配置
3. 若不含（OFF 态）：把当前配置同步到 OFF 模板，再把 ON 模板拷回当前配置

这样保证两侧的自定义修改都不丢失。

**完整 Python 引擎（omo_switch.py）：**
见本仓库 `omo_switch.py` 文件。

**Windows 双击切换（输入 off/on，防误判）：**
```batch
@echo off
setlocal
set SCRIPT=%~dp0omo_switch.py
where python >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Python not found. Install Python 3.8+ and retry.
  pause
  exit /b 1
)
if not "%1"=="" goto :run
echo ==============================================
echo   OMO Switch - oh-my-openagent control
echo ==============================================
echo   off  = disable OMO (build/plan, LITE mode)
echo   on   = enable  OMO (Sisyphus/Atlas, FULL mode)
echo ==============================================
set /p CMD=Type off or on and press Enter: 
goto :check
:run
set CMD=%1
:check
if /i "%CMD%"=="off" goto :off
if /i "%CMD%"=="on"  goto :on
if /i "%CMD%"=="status" goto :status
if /i "%CMD%"=="toggle" goto :toggle
echo [ERROR] Invalid input: %CMD% (only off / on supported)
goto :end
:off
python "%SCRIPT%" off
goto :end
:on
python "%SCRIPT%" on
goto :end
:status
python "%SCRIPT%" status
goto :end
:toggle
python "%SCRIPT%" toggle
:end
pause
```

**macOS/Linux 切换（omo-toggle.sh）：**
```bash
#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if ! command -v python3 >/dev/null 2>&1; then
  echo "[ERROR] python3 not found. Install Python 3.8+ and retry." >&2
  exit 1
fi
python3 "$SCRIPT_DIR/omo_switch.py" toggle
```

### Step 4: 桌面快捷方式（Windows 可选）

PowerShell + WScript.Shell 创建 `.lnk`。

⚠️ **Windows PowerShell 5.1 读取无 BOM 的 .ps1 时非 ASCII 字符会乱码** → 写 `.ps1` 必须用 UTF-8 with BOM（`encoding='utf-8-sig'`）。

```python
def make_shortcut():
    if os.name != "nt":
        return
    here = os.path.dirname(os.path.abspath(__file__))
    bat = os.path.join(here, "omo-toggle.bat")
    ps1 = r"""$desktop = [Environment]::GetFolderPath('Desktop')
$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut((Join-Path $desktop 'OMO-Switch.lnk'))
$lnk.TargetPath = '@BAT@'
$lnk.WorkingDirectory = '@DIR@'
$lnk.IconLocation = "$env:SystemRoot\System32\cmd.exe,0"
$lnk.Description = 'Toggle oh-my-openagent plugin (restart opencode after)'
$lnk.Save()
Write-Output ('Shortcut created on Desktop: ' + (Test-Path (Join-Path $desktop 'OMO-Switch.lnk')))
"""
    ps1 = ps1.replace('@BAT@', bat).replace('@DIR@', here)
    tmp = os.path.join(here, "_make_shortcut.ps1")
    with open(tmp, "w", encoding="utf-8-sig") as f:
        f.write(ps1)
    import subprocess
    subprocess.call(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", tmp],
        shell=(os.name == "nt"),
    )
    os.remove(tmp)
```

### Step 5: 验证清单

- [ ] `grep -c oh-my-openagent opencode.jsonc` = 0（LITE 态）
- [ ] 除 `plugin` 外所有配置段与原件逐字一致（`diff` 对照模板）
- [ ] 重启后 `Tab` 出现 `build`/`plan`
- [ ] 切回 FULL 后 Sisyphus/Atlas 回归
- [ ] 连续切换 3 次后 `diff` 无漂移

## 4. 回滚

把 `.omo-on` 模板拷贝回配置文件即可（模板就是原件）。

```bash
cp opencode.omo-on.jsonc opencode.jsonc
cp tui.omo-on.json tui.json
# 重启 opencode
```

## 5. 反模式清单（给 AI 的禁令）

1. ❌ 不要卸载/删除 `oh-my-openagent` 包
2. ❌ 不要删整个 `plugin` 数组（可能误伤其它插件）
3. ❌ 不要动 `skills`（`.agents/skills`）、`mcp` 配置、`.omo/omo.jsonc`
4. ❌ 不要用 `json.dump` 重写配置文件
5. ❌ Windows 下不要生成无 BOM 的含中文 `.ps1`/`.lnk`
6. ❌ 不要同时编辑两个模板文件（切换时同步逻辑会覆盖）

## 6. 已知边界

- 识别锚点常量 `OMO_MARK = "oh-my-openagent"`；如用户安装分支名不同，替换该常量
- 项目级 `opencode.json` 一般不含 `plugin`；如含，同法处理
- 若配置文件里根本没有 `plugin` 键（本就 LITE），切换为无操作，属正常

## 7. 自动化版（推荐）

本仓库提供完整自动化脚本：

```bash
# 克隆
git clone https://github.com/CeliaVelezbgf/Open-close-the-opencodeOMO-OMO-SWITCH.git
cd omo-switch

# 首次运行（创建模板 + 桌面快捷方式）
python omo_switch.py setup

# 显式切换（幂等，防误判）
python omo_switch.py off    # 关闭 OMO -> build/plan
python omo_switch.py on     # 打开 OMO -> Sisyphus/Atlas
# 或双击 omo-toggle.bat，按提示输入 off / on

# 双向翻转（兼容保留，谨慎使用）
python omo_switch.py toggle

# 查看当前状态
python omo_switch.py status
```

所有逻辑封装在 `omo_switch.py`，跨平台（Windows/macOS/Linux），Python 3.8+。
