#!/usr/bin/env python3
"""
Universal Windows cursor installer generator.

Usage:
    python make_inf.py [folder] [--name "Scheme name"]

* folder with .ani/.cur files  -> writes Install.inf + Uninstall.inf into it
* folder with subfolders       -> does it for every subfolder that has cursors
Files are matched to cursor roles by name (normal, help, busy, text, ...) or,
if there are exactly 15 files ending in a number (name_01 ... name_15),
by the standard Windows order.
"""
import re, sys, argparse
from pathlib import Path

# Standard Windows scheme order
ROLES = ["Arrow", "Help", "AppStarting", "Wait", "Crosshair", "IBeam", "NWPen",
         "No", "SizeNS", "SizeWE", "SizeNWSE", "SizeNESW", "SizeAll", "UpArrow", "Hand"]

# Keyword matching, checked in this order (specific before generic)
KEYWORDS = [
    ("NWPen",       ["handwriting", "writing", "pen"]),
    ("UpArrow",     ["alternate", "uparrow"]),
    ("AppStarting", ["appstarting", "workinginbackground", "background", "working", "work"]),
    ("Wait",        ["busy", "wait"]),
    ("Help",        ["help"]),
    ("Crosshair",   ["precision", "crosshair", "cross"]),
    ("IBeam",       ["ibeam", "text"]),
    ("No",          ["unavailable", "notallowed", "nodrop", "forbidden"]),
    ("SizeNWSE",    ["diagonal1", "diagonalresize1", "diag1", "dgn1", "nwse"]),
    ("SizeNESW",    ["diagonal2", "diagonalresize2", "diag2", "dgn2", "nesw"]),
    ("SizeNS",      ["vertical", "sizens", "nsresize"]),
    ("SizeWE",      ["horizontal", "sizewe", "weresize"]),
    ("SizeAll",     ["sizeall", "move"]),
    ("Hand",        ["link", "hand"]),
    ("Arrow",       ["normal", "arrow", "pointer", "default"]),
]

def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

def map_files(files):
    """Return {role: filename}."""
    numbered = [(re.search(r"(\d+)$", f.stem), f) for f in files]
    if len(files) == 15 and all(m for m, _ in numbered):
        ordered = sorted(numbered, key=lambda t: int(t[0].group(1)))
        return {r: f.name for r, (_, f) in zip(ROLES, ordered)}
    result, used = {}, set()
    for role, kws in KEYWORDS:
        for f in files:
            if f.name in used:
                continue
            n = norm(f.stem)
            if any(k in n for k in kws):
                result[role] = f.name
                used.add(f.name)
                break
    return result

def build(name, cur_dir, mapping):
    paths = lambda r: f"%10%\\%CUR_DIR%\\%{r}%"
    scheme = ",".join(paths(r) if r in mapping else "" for r in ROLES)
    copy = "\n".join(f'"%{r}%"' for r in ROLES if r in mapping)
    reg = "\n".join(
        f'HKCU,"Control Panel\\Cursors",{r},0x00020000,"{paths(r) if r in mapping else ""}"'
        for r in ROLES)
    reset = "\n".join(
        f'HKCU,"Control Panel\\Cursors",{r},0x00020000,""' for r in ROLES)
    strings = "\n".join(f'{r} = "{mapping[r]}"' for r in ROLES if r in mapping)
    head = f'''[Version]
signature="$CHICAGO$"
Class=Mouse
'''
    install = head + f'''; {name} - cursor installer. Right-click -> Install

[DefaultInstall]
CopyFiles = Scheme.Cur
AddReg    = Scheme.Reg, Wreg
RunPostSetupCommands = Refresh.Cmd

[Refresh.Cmd]
"rundll32.exe user32.dll,UpdatePerUserSystemParameters 1, True"

[DestinationDirs]
Scheme.Cur = 10,"%CUR_DIR%"

[Scheme.Reg]
HKCU,"Control Panel\\Cursors\\Schemes","%SCHEME_NAME%",0x00020000,"{scheme}"

[Wreg]
HKCU,"Control Panel\\Cursors",,0x00020000,"%SCHEME_NAME%"
HKCU,"Control Panel\\Cursors","Scheme Source",0x00010001,1
{reg}

[Scheme.Cur]
{copy}

[Strings]
CUR_DIR     = "{cur_dir}"
SCHEME_NAME = "{name}"
{strings}
'''
    uninstall = head + f'''; {name} - uninstaller. Right-click -> Install

[DefaultInstall]
DelFiles = Scheme.Cur
DelReg   = Scheme.Del
AddReg   = Reset.Reg
RunPostSetupCommands = Refresh.Cmd

[Refresh.Cmd]
"rundll32.exe user32.dll,UpdatePerUserSystemParameters 1, True"

[DestinationDirs]
Scheme.Cur = 10,"%CUR_DIR%"

[Scheme.Del]
HKCU,"Control Panel\\Cursors\\Schemes","%SCHEME_NAME%"

[Reset.Reg]
HKCU,"Control Panel\\Cursors",,0x00020000,"Windows Default"
HKCU,"Control Panel\\Cursors","Scheme Source",0x00010001,2
{reset}

[Scheme.Cur]
{copy}

[Strings]
CUR_DIR     = "{cur_dir}"
SCHEME_NAME = "{name}"
{strings}
'''
    return install, uninstall

def write_inf(path, text):
    text = text.replace("\r\n", "\n").replace("\n", "\r\n")
    if text.isascii():
        path.write_bytes(text.encode("ascii"))
    else:  # non-ASCII names/scheme: INF supports UTF-16 LE with BOM
        path.write_bytes(b"\xff\xfe" + text.encode("utf-16-le"))

def process(folder, name=None):
    files = sorted(p for p in folder.iterdir()
                   if p.suffix.lower() in (".ani", ".cur"))
    if not files:
        return False
    name = name or folder.name.replace("_", " ").strip()
    cur_dir = "Cursors\\" + re.sub(r'[\\/:*?"<>|]', "", folder.name)
    mapping = map_files(files)
    install, uninstall = build(name, cur_dir, mapping)
    write_inf(folder / "Install.inf", install)
    write_inf(folder / "Uninstall.inf", uninstall)
    print(f"[{name}] {folder}")
    for r in ROLES:
        print(f"  {r:12} -> {mapping.get(r, '(not set, Windows default)')}")
    unused = [f.name for f in files if f.name not in mapping.values()]
    if unused:
        print("  not used:", ", ".join(unused))
    return True

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?", default=".")
    ap.add_argument("--name")
    a = ap.parse_args()
    root = Path(a.folder).resolve()
    if process(root, a.name):
        return
    found = False
    for sub in sorted(p for p in root.iterdir() if p.is_dir()):
        found |= process(sub)
    if not found:
        sys.exit("No .ani/.cur files found.")

if __name__ == "__main__":
    main()
