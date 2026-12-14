# -*- coding: utf-8 -*-
"""
Cursor installer (.exe). Pack data is embedded by build_exe.py.
GUI:   double-click.
Silent: installer.exe /S   (install)   |   installer.exe /U   (uninstall)
Installs per-user (no admin needed): %LOCALAPPDATA%\\Cursors\\<pack>.
"""
import os, sys, json, shutil, ctypes

ROLES = ["Arrow", "Help", "AppStarting", "Wait", "Crosshair", "IBeam", "NWPen",
         "No", "SizeNS", "SizeWE", "SizeNWSE", "SizeNESW", "SizeAll", "UpArrow", "Hand"]
CUR_KEY = r"Control Panel\Cursors"
SCHEMES_KEY = r"Control Panel\Cursors\Schemes"


def res(*parts):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


def load_pack():
    with open(res("pack", "pack.json"), encoding="utf-8") as f:
        return json.load(f)


def target_dir(pack):
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "Cursors", pack["folder"])


def apply_cursors():
    # SPI_SETCURSORS, SPIF_UPDATEINIFILE | SPIF_SENDCHANGE
    ctypes.windll.user32.SystemParametersInfoW(0x0057, 0, None, 0x03)


def install(pack):
    import winreg
    dst = target_dir(pack)
    os.makedirs(dst, exist_ok=True)
    paths = []
    for role in ROLES:
        fn = pack["mapping"].get(role)
        if fn:
            shutil.copy2(res("pack", "files", fn), os.path.join(dst, fn))
            paths.append(os.path.join(dst, fn))
        else:
            paths.append("")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, SCHEMES_KEY) as k:
        winreg.SetValueEx(k, pack["name"], 0, winreg.REG_EXPAND_SZ, ",".join(paths))
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CUR_KEY) as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, pack["name"])
        for role, p in zip(ROLES, paths):
            winreg.SetValueEx(k, role, 0, winreg.REG_EXPAND_SZ, p)
        winreg.SetValueEx(k, "Scheme Source", 0, winreg.REG_DWORD, 1)
    apply_cursors()


def uninstall(pack):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, SCHEMES_KEY, 0,
                            winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, pack["name"])
    except FileNotFoundError:
        pass
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CUR_KEY) as k:
        try:
            current = winreg.QueryValueEx(k, "")[0]
        except FileNotFoundError:
            current = ""
        if current == pack["name"]:  # reset only if our scheme is active
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "Windows Default")
            for role in ROLES:
                winreg.SetValueEx(k, role, 0, winreg.REG_EXPAND_SZ, "")
            winreg.SetValueEx(k, "Scheme Source", 0, winreg.REG_DWORD, 2)
    apply_cursors()
    shutil.rmtree(target_dir(pack), ignore_errors=True)


def gui(pack):
    import tkinter as tk
    from tkinter import messagebox

    root = tk.Tk()
    root.title(pack["name"] + " — установщик курсоров")
    root.resizable(False, False)
    pad = {"padx": 16, "pady": 6}

    prev = res("pack", "preview.png")
    if os.path.exists(prev):
        try:
            img = tk.PhotoImage(file=prev)
            f = max(1, max(img.width(), img.height()) // 200)
            if f > 1:
                img = img.subsample(f, f)
            lbl = tk.Label(root, image=img)
            lbl.image = img
            lbl.pack(**pad)
        except Exception:
            pass

    tk.Label(root, text=pack["name"], font=("Segoe UI", 14, "bold")).pack(**pad)
    tk.Label(root, text="Установка выполняется для текущего пользователя.\n"
                        "Права администратора не нужны.").pack(**pad)

    def run(action, ok_msg):
        try:
            action(pack)
            messagebox.showinfo(pack["name"], ok_msg)
        except Exception as e:
            messagebox.showerror(pack["name"], "Ошибка:\n%s" % e)

    row = tk.Frame(root)
    row.pack(padx=16, pady=14)
    tk.Button(row, text="Установить", width=14,
              command=lambda: run(install, "Курсоры установлены и применены.")
              ).grid(row=0, column=0, padx=4)
    tk.Button(row, text="Удалить", width=14,
              command=lambda: run(uninstall, "Курсоры удалены.")
              ).grid(row=0, column=1, padx=4)
    tk.Button(row, text="Выход", width=8, command=root.destroy
              ).grid(row=0, column=2, padx=4)
    root.mainloop()


def main():
    pack = load_pack()
    args = [a.lower() for a in sys.argv[1:]]
    if "/s" in args or "--install" in args:
        install(pack)
    elif "/u" in args or "--uninstall" in args:
        uninstall(pack)
    else:
        gui(pack)


if __name__ == "__main__":
    main()
