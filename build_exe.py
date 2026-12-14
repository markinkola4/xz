#!/usr/bin/env python3
"""
Build a standalone installer .exe for one cursor pack (run on Windows).

    pip install pyinstaller pillow
    python build_exe.py packs/Kasane_Teto [--name "Scheme name"]

Result: dist/<Pack>_Installer.exe
"""
import os, re, sys, json, shutil, argparse, subprocess
from pathlib import Path
from make_inf import map_files, ROLES


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--name")
    a = ap.parse_args()

    folder = Path(a.folder).resolve()
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in (".ani", ".cur"))
    if not files:
        sys.exit("No .ani/.cur files in %s" % folder)

    name = a.name or folder.name.replace("_", " ").strip()
    mapping = map_files(files)
    print("[%s]" % name)
    for r in ROLES:
        print("  %-12s -> %s" % (r, mapping.get(r, "(default)")))

    root = Path(__file__).resolve().parent
    stage = root / "build" / folder.name / "pack"
    if stage.parent.exists():
        shutil.rmtree(stage.parent)
    (stage / "files").mkdir(parents=True)
    for f in files:
        if f.name in mapping.values():
            shutil.copy2(f, stage / "files" / f.name)
    preview = folder / "preview.png"
    if preview.exists():
        shutil.copy2(preview, stage / "preview.png")
    safe = re.sub(r'[\\/:*?"<>|]', "", folder.name)
    (stage / "pack.json").write_text(
        json.dumps({"name": name, "folder": safe, "mapping": mapping},
                   ensure_ascii=False, indent=2), encoding="utf-8")

    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
           "--onefile", "--windowed",
           "--name", safe + "_Installer",
           "--distpath", str(root / "dist"),
           "--workpath", str(root / "build" / folder.name / "work"),
           "--specpath", str(root / "build" / folder.name),
           "--add-data", "%s%spack" % (stage, os.pathsep)]
    if preview.exists():
        cmd += ["--icon", str(preview)]
    cmd.append(str(root / "installer.py"))
    subprocess.check_call(cmd)
    print("Done: dist/%s_Installer.exe" % safe)


if __name__ == "__main__":
    main()
