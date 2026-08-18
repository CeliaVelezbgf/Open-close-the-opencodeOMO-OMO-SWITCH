#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OMO Plugin Switcher for opencode
Toggle oh-my-openagent ON/OFF without touching anything else.
Only edits the "plugin" key; never touches mcp/provider/agent/skills.
"""
import os, re, shutil, sys, time

OMO_MARK = "oh-my-openagent"

# Multi-line: "oh-my-openagent@latest" on its own line
ENTRY_RE = re.compile(r'^[ \s]*"oh-my-openagent[^"]*"[ \s]*,?[ \s]*\r?\n', re.M)

# Multi-line empty array after removal
EMPTY_ARRAY_RE = re.compile(r'^[ \s]*"plugin"[ \s]*:[ \s]*\[[ \s\r\n]*\][ \s]*,?[ \s]*\r?\n', re.M)

# Single-line: "plugin": ["oh-my-openagent@latest"],
SINGLE_LINE_PLUGIN_RE = re.compile(r'^[ \s]*"plugin"[ \s]*:[ \s]*\[[^\]]*"oh-my-openagent[^"]*"[^\]]*\][ \s]*,?[ \s]*\r?\n', re.M)

def config_location():
    env_file = os.environ.get("OPENCODE_CONFIG")
    if env_file:
        p = os.path.abspath(env_file)
        return os.path.dirname(p), os.path.basename(p)
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        d = os.path.join(xdg, "opencode")
    elif os.name == "nt":
        home = os.environ.get("USERPROFILE") or os.path.expanduser("~")
        d = os.path.join(home, ".config", "opencode")
    else:
        d = os.path.join(os.path.expanduser("~"), ".config", "opencode")
    for name in ("opencode.jsonc", "opencode.json"):
        if os.path.isfile(os.path.join(d, name)):
            return d, name
    return d, "opencode.jsonc"

def template_names(filename):
    stem, ext = filename, ""
    if filename.endswith(".jsonc"):
        stem, ext = filename[:-6], ".jsonc"
    elif filename.endswith(".json"):
        stem, ext = filename[:-5], ".json"
    return stem + ".omo-on" + ext, stem + ".omo-off" + ext

def strip_omo(text):
    text = ENTRY_RE.sub("", text)
    text = EMPTY_ARRAY_RE.sub("", text)
    text = SINGLE_LINE_PLUGIN_RE.sub("", text)
    return text

def read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)

def has_omo(path):
    return os.path.isfile(path) and OMO_MARK in read_text(path)

def ensure_templates(d, cfg_file):
    cfg = os.path.join(d, cfg_file)
    if not os.path.isfile(cfg):
        print("[ERROR] config not found:", cfg)
        sys.exit(1)
    on_t, off_t = template_names(cfg_file)
    on_path = os.path.join(d, on_t)
    off_path = os.path.join(d, off_t)
    if not os.path.isfile(on_path):
        shutil.copyfile(cfg, on_path)
        print("[setup] ON  template saved:", on_path)
    if not os.path.isfile(off_path):
        write_text(off_path, strip_omo(read_text(cfg)))
        print("[setup] OFF template saved:", off_path)
    tui = os.path.join(d, "tui.json")
    if os.path.isfile(tui):
        tui_on = os.path.join(d, "tui.omo-on.json")
        tui_off = os.path.join(d, "tui.omo-off.json")
        if not os.path.isfile(tui_on):
            shutil.copyfile(tui, tui_on)
            print("[setup] ON  template saved:", tui_on)
        if not os.path.isfile(tui_off):
            write_text(tui_off, strip_omo(read_text(tui)))
            print("[setup] OFF template saved:", tui_off)
    return on_path, off_path

def swap_pair(active, current_on, current_off):
    if has_omo(active):
        shutil.copyfile(active, current_on)
        shutil.copyfile(current_off, active)
        return "OFF"
    else:
        shutil.copyfile(active, current_off)
        shutil.copyfile(current_on, active)
        return "ON"


def set_pair(active, current_on, current_off, want_on):
    """Force the active file to ON (want_on=True) or OFF (want_on=False).
    Idempotent: returns False if it is already in the wanted state."""
    if has_omo(active) == want_on:
        return False
    if want_on:
        shutil.copyfile(active, current_off)
        shutil.copyfile(current_on, active)
    else:
        shutil.copyfile(active, current_on)
        shutil.copyfile(current_off, active)
    return True


def force_omo(want_on):
    """Apply ON/OFF to the config file and tui.json. Returns True if changed."""
    d, cfg_file = config_location()
    ensure_templates(d, cfg_file)
    cfg = os.path.join(d, cfg_file)
    changed = set_pair(cfg, os.path.join(d, template_names(cfg_file)[0]),
                       os.path.join(d, template_names(cfg_file)[1]), want_on)
    tui = os.path.join(d, "tui.json")
    if os.path.isfile(tui):
        set_pair(tui, os.path.join(d, "tui.omo-on.json"),
                 os.path.join(d, "tui.omo-off.json"), want_on)
    return changed

def cmd_setup():
    d, cfg_file = config_location()
    print("[setup] config dir :", d)
    print("[setup] config file:", cfg_file)
    ensure_templates(d, cfg_file)
    cfg = os.path.join(d, cfg_file)
    b = cfg + ".omo-backup-" + time.strftime("%Y%m%d-%H%M%S")
    if not os.path.isfile(b):
        shutil.copyfile(cfg, b)
        print("[setup] backup saved:", b)
    print("[setup] done. Next: python omo_switch.py on  (or)  python omo_switch.py off")
    if os.name == "nt":
        make_shortcut()
    return 0

def cmd_toggle():
    d, cfg_file = config_location()
    ensure_templates(d, cfg_file)
    cfg = os.path.join(d, cfg_file)
    mode = swap_pair(cfg, os.path.join(d, template_names(cfg_file)[0]),
                     os.path.join(d, template_names(cfg_file)[1]))
    tui = os.path.join(d, "tui.json")
    if os.path.isfile(tui):
        swap_pair(tui, os.path.join(d, "tui.omo-on.json"),
                  os.path.join(d, "tui.omo-off.json"))
    if mode == "ON":
        print("[toggle] OMO is now ON  (Sisyphus/Atlas orchestrators)")
    else:
        print("[toggle] OMO is now OFF (build/plan agents restored)")
    print("[toggle] Restart opencode for the change to take effect.")
    return 0


def cmd_on():
    changed = force_omo(True)
    if changed:
        print("[on] OMO enabled (Sisyphus/Atlas orchestrators). Restart opencode.")
    else:
        print("[on] OMO is already ON.")
    return 0


def cmd_off():
    changed = force_omo(False)
    if changed:
        print("[off] OMO disabled (build/plan restored). Restart opencode.")
    else:
        print("[off] OMO is already OFF.")
    return 0


def cmd_status():
    d, cfg_file = config_location()
    cfg = os.path.join(d, cfg_file)
    print("[status] config :", cfg)
    print("[status] mode   :", "OMO ON" if has_omo(cfg) else "OMO OFF (build/plan)")
    return 0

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

if __name__ == "__main__":
    cmds = {"setup": cmd_setup, "toggle": cmd_toggle, "on": cmd_on,
            "off": cmd_off, "status": cmd_status}
    cmd = (sys.argv[1] if len(sys.argv) > 1 else "status").lower()
    if cmd in cmds:
        cmds[cmd]()
    else:
        print("usage: python omo_switch.py [setup|on|off|toggle|status]")
