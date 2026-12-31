"""YAAGL Linux desktop entry point."""
import json
import logging
from http.client import HTTPException
import os
import queue
import subprocess
import sys
import threading
import time
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path
# Load an explicitly selected, ABI-compatible Tk before importing _tkinter.
# Keep the library override local to this process, away from Wine children.
if os.environ.get("YAAGL_TK_ROOT"):
    import ctypes

    tk_root = Path(os.environ["YAAGL_TK_ROOT"]).resolve()
    os.environ["TK_LIBRARY"] = str(tk_root / "usr/share/tcltk/tk8.6")
    ctypes.CDLL(str(tk_root / "usr/lib/x86_64-linux-gnu/libtk8.6.so"),
                mode=ctypes.RTLD_GLOBAL)

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import game
import desktop
import releases
import runtime as rt

CONFIG = rt.DATA / "settings.json"


def report(kind, error, trace):
    logging.error("Failure", exc_info=(kind, error, trace))
    messagebox.showerror("YAAGL", f"{error}\n{rt.DATA}/launcher.log")


class Launcher:
    def __init__(self, root):
        self.root = root
        root.title("YAAGL   /   Linux")
        root.report_callback_exception = report
        self.results = queue.Queue()
        self.busy = False
        self.release = None
        self.checking = False
        self.verification = None
        try:
            saved = json.loads(CONFIG.read_text())
        except (OSError, ValueError):
            saved = {}
        if not isinstance(saved, dict):
            saved = {}
        defaults = dict(wine=next(iter(rt.runners()), ""), game="", hub="", gpu="",
                        icd="", size="", fullscreen=True, dxvk=False, hdr=False, fps="", wow64=False,
                        zh=os.getenv("LANG", "").startswith("zh"))
        self.values = {k: (tk.BooleanVar if isinstance(v, bool) else tk.StringVar)(
            value=saved.get(k, v)) for k, v in defaults.items()}
        self.status = tk.StringVar()
        self.monitor = game.LaunchMonitor(rt.DATA / "wine.log")
        self.watch_since = time.time_ns()
        self.code_window = None
        self.game_code = None
        self.failure = tk.StringVar()
        self.last_error = game.protection_driver_failed(self.monitor.path)
        self.apps = desktop.ActiveApps()
        self.pending_notice = False
        self.notice = None
        self.diagnostics = ""
        self.gpus = {}
        self.draw()
        self.watch_apps()
        self.refresh()
        root.after(100, self.poll)
        root.after(750, self.watch_launch)

    def tr(self, en, zh):
        return zh if self.values["zh"].get() else en

    def save(self):
        settings = {k: v.get() for k, v in self.values.items()}
        tmp = CONFIG.with_suffix(".tmp")
        tmp.write_text(json.dumps(settings, indent=2))
        tmp.replace(CONFIG)
        return settings

    def run(self, fn, *args):
        if self.busy:
            self.root.bell()
            return
        self.busy = True
        self.status.set(self.tr("Running…", "运行中…"))

        def worker():
            try:
                self.results.put((fn(*args), None))
            except Exception:
                self.results.put((None, sys.exc_info()))
        threading.Thread(target=worker, daemon=False).start()

    def watch_launch(self):
        self.root.after(750, self.watch_launch)
        since, self.watch_since = self.watch_since, time.time_ns()
        error = self.monitor.poll()
        if error:
            self.game_code = None
            # Another profile may use the same installation. Only correlate
            # fresh client errors with this profile's new Wine failure.
            self.code_window = (self.values["game"].get(), since, time.monotonic() + 3)
        if self.code_window:
            exe, start, deadline = self.code_window
            if time.monotonic() > deadline or exe != self.values["game"].get():
                self.code_window = None
            elif code := game.fresh_driver_code(exe, start):
                self.game_code = code
                self.code_window = None
                if not error:
                    self.update_failure()
        if not error:
            return
        logging.warning("Game launch failure: %s", error)
        self.last_error = error
        self.update_failure()
        # Direct launches already report the exception on exit. An official
        # launcher session can outlive a failed game process for hours.
        self.pending_notice = True
        self.sync_apps()

    def check_notice(self):
        if not self.pending_notice or self.apps.game:
            return
        self.pending_notice = False
        if self.apps.hub:
            self.show_failure()

    def show_failure(self):
        # HoYoPlay can cover the launcher's inline message. Do not grab input.
        if self.notice and self.notice.winfo_exists():
            self.notice.lift()
            return
        window = self.notice = tk.Toplevel(self.root)
        window.title("YAAGL")
        window.transient(self.root)
        panel = ttk.Frame(window, padding=18)
        panel.pack()
        ttk.Label(panel, textvariable=self.failure, wraplength=420).pack()
        ttk.Button(panel, text=self.tr("Dismiss", "知道了"), command=window.destroy).pack(pady=(12, 0))
        window.after(15000, window.destroy)

    def watch_apps(self):
        self.root.after(2000, self.watch_apps)
        self.sync_apps()

    def sync_apps(self):
        self.apps = desktop.active_apps(rt.PREFIX)
        self.app_controls()
        self.check_notice()

    def app_controls(self):
        if self.apps.game:
            text = self.tr("Game process running", "游戏进程正在运行")
        elif self.apps.hub:
            text = self.tr("HoYoPlay is running. Use Start Game there.",
                           "HoYoPlay 正在运行，请在官方启动器中点击「开始游戏」。")
        else:
            text = ""
        self.activity.set(text)
        self.play_button.configure(state="disabled" if text else "normal")
        self.hub_button.configure(
            state="disabled" if self.apps.game and not self.apps.hub else "normal",
            text=self.tr("Show HoYoPlay", "显示 HoYoPlay") if self.apps.hub
            else self.tr("Install / Update", "安装 / 更新"))

    def show_hub(self):
        outcome = desktop.show_hub(self.apps.hub)
        messages = {
            "hidden": ("Open HoYoPlay from the system tray. In Wine, double-click its tray icon.",
                       "请双击 Wine 托盘小白框中的 HoYoPlay 图标，恢复窗口。"),
            "requested": ("Requested HoYoPlay window", "已请求显示 HoYoPlay 窗口"),
            "unavailable": ("Switch to HoYoPlay or open its tray icon.",
                            "请切换到 HoYoPlay，或双击它的托盘图标。"),
        }
        self.status.set(self.tr(*messages[outcome]))

    def update_failure(self):
        if not self.last_error:
            self.failure.set("")
            return
        message = game.driver_message(self.last_error, self.values["zh"].get(), self.game_code)
        self.failure.set(self.tr("Last launch error · ", "最近启动错误 · ") + message)

    def refresh(self):
        self.run(self.scan, self.values["icd"].get())

    def check_updates(self):
        if self.busy:
            return
        self.checking = True
        self.release = None
        self.update_version()
        self.run(releases.fetch_release)
        self.status.set(self.tr("Checking HoYoPlay Global…", "正在检查官方国际服版本…"))

    def verify(self):
        if self.verification:
            self.verification.cancel.set()
            self.status.set(self.tr("Stopping verification…", "正在停止校验…"))
            return
        if self.busy:
            return
        path = Path(self.values["game"].get())
        if not path.is_absolute() or path.name.casefold() != game.GAME.casefold():
            self.status.set(self.tr("Select GenshinImpact.exe first", "请先选择 GenshinImpact.exe"))
            return
        self.verification = game.Verification()
        self.verification_controls()
        self.run(self.verification.run, path.parent)
        self.status.set(self.tr("Reading local manifests…", "正在读取本地文件清单…"))

    def verification_controls(self):
        if self.verification:
            self.verify_button.configure(text=self.tr("Cancel check", "取消校验"))
            self.progress.grid()
            self.fields["game"].configure(state="disabled")
        else:
            self.verify_button.configure(text=self.tr("Verify files", "校验文件"))
            self.progress.grid_remove()
            self.progress["value"] = 0
            self.fields["game"].configure(state="normal")

    def update_progress(self):
        done, count, processed, total = self.verification.progress
        if count and not self.verification.cancel.is_set():
            percent = 100 * (processed / total if total else done / count)
            self.progress["value"] = percent
            message = (self.tr("Verifying files", "正在校验文件") +
                       f" · {done:,} / {count:,} · {percent:.1f}%")
            if estimate := self.verification.estimate(total - processed):
                rate, eta = estimate
                message += f" · {rate:.1f} MiB/s · " + self.tr("ETA ", "预计剩余 ") + eta
            self.status.set(message)

    def close(self):
        if self.verification:
            self.verification.cancel.set()
        self.save()
        self.root.destroy()

    @staticmethod
    def scan(icd):
        devices, details = rt.inventory(icd)
        if error := game.protection_driver_failed(rt.DATA / "wine.log"):
            details += "\nLast run: " + game.driver_message(error, False)
        return (devices, details), game.discover()

    def poll(self):
        self.root.after(100, self.poll)
        if self.verification:
            self.update_progress()
        if self.results.empty():
            return
        result, error = self.results.get()
        self.busy = False
        if self.verification:
            cancelled = self.verification.cancel.is_set()
            self.verification = None
            self.verification_controls()
            if not error:
                checked, problems = result
                if cancelled:
                    self.status.set(self.tr("Verification cancelled", "校验已取消"))
                elif problems:
                    self.status.set(self.tr(
                        f"{problems:,} issues in {checked:,} files. Use HoYoPlay to repair.",
                        f"已校验 {checked:,} 项，发现 {problems:,} 项异常。请在 HoYoPlay 中修复。"))
                else:
                    self.status.set(self.tr(f"All {checked:,} entries match local manifests.",
                                            f"全部 {checked:,} 项与本地清单一致。"))
                return
        if self.checking:
            self.checking = False
            if error and isinstance(error[1], (HTTPException, OSError, ValueError)):
                logging.warning("Global version check failed: %s", error[0].__name__)
                self.status.set(self.tr("Version check unavailable. Local scan still works.",
                                        "暂时无法查询官方版本，仍可扫描本地文件。"))
                return
            if not error:
                self.release = result
                self.update_version()
                self.status.set(self.tr("Version check complete", "版本检查完成"))
                return
        if error:
            if isinstance(error[1], game.ProtectionDriverError):
                self.status.set(self.tr("Game protection driver unavailable", "游戏保护驱动不可用"))
            else:
                self.status.set(self.tr("Failed · see logs", "失败 · 请查看日志"))
            return report(*error)
        if result:
            (self.gpus, self.diagnostics), found = result
            logging.info("%s", self.diagnostics)
            for key, target in (("game", game.GAME), ("hub", game.HUB)):
                self.fields[key]["values"] = found[target]
                if not self.values[key].get() and found[target]:
                    self.values[key].set(found[target][0])
            self.update_version()
            self.fields["gpu"]["values"] = ["", *self.gpus]
            runners = rt.runners()
            self.fields["wine"]["values"] = runners
            if runners and not self.values["wine"].get():
                self.values["wine"].set(runners[0])
            self.status.set(self.tr("Scan complete", "扫描完成") if self.gpus else
                            self.tr("NVIDIA Vulkan unavailable · see diagnostics",
                                    "未检测到 NVIDIA Vulkan 设备 · 请查看诊断"))
            self.save()
        else:
            self.refresh()

    def show_diagnostics(self):
        messagebox.showinfo("YAAGL", "\n".join(filter(None, (self.failure.get(), self.diagnostics))))

    def choose(self, key):
        if key == "game" and self.verification:
            return
        path = filedialog.askopenfilename()
        if path:
            self.values[key].set(path)
            self.update_version()
            self.save()

    def start(self, action):
        if action in ("game", "hub"):
            self.sync_apps()
            if self.apps.hub:
                return self.show_hub()
            if self.apps.game:
                return
        if self.busy:
            return
        settings = self.save()
        if action == "setup":
            settings["setup"] = filedialog.askopenfilename(filetypes=[("Windows", "*.exe")])
            if not settings["setup"]:
                return
        if action == "game":
            if settings["gpu"] and settings["gpu"] not in self.gpus:
                raise ValueError(self.tr("Reselect GPU", "请重新选择显卡"))
            if not messagebox.askokcancel("YAAGL", self.tr(
                    "Wine compatibility and account safety are unverified. Continue?",
                    "Wine 兼容性及账号安全尚未验证。继续启动？")):
                return
        if action in ("game", "hub"):
            self.last_error = None
            self.game_code = self.code_window = None
            self.watch_since = time.time_ns()
            self.update_failure()
        self.pending_notice = False
        self.run(game.launch, action, settings)

    def draw(self):
        tr = self.tr
        for widget in self.root.winfo_children():
            widget.destroy()
        panel = ttk.Frame(self.root, padding=22)
        panel.pack(fill="both", expand=True)
        panel.columnconfigure(1, weight=1)
        ttk.Label(panel, text="YAAGL   /   " + tr("Genshin Impact · Global", "原神 · 国际服"),
                  font=("Sans", 17, "bold")).grid(row=0, columnspan=2, sticky="w")
        self.language = ttk.Button(panel, text=tr("Language: 中文 (Chinese)", "语言: English"),
                                   command=self.translate)
        self.language.grid(row=0, column=2, sticky="e")
        self.version = tk.StringVar()
        ttk.Label(panel, textvariable=self.version, wraplength=520).grid(
            row=1, columnspan=2, sticky="w", pady=10)
        self.check_button = ttk.Button(panel, text=tr("Check updates", "检查更新"),
                                       command=self.check_updates)
        self.check_button.grid(row=1, column=2, sticky="e")
        self.fields = {}
        labels = {"game": tr("Game", "游戏"), "hub": "HoYoPlay", "wine": "Wine",
                  "icd": "Vulkan ICD", "gpu": "DXVK GPU UUID", "size": tr("Resolution", "分辨率")}
        for row, (key, label) in enumerate(labels.items(), 2):
            ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12))
            box = ttk.Combobox(panel, textvariable=self.values[key], width=54)
            box.grid(row=row, column=1, sticky="ew", pady=4)
            self.fields[key] = box
            if key not in ("gpu", "size"):
                ttk.Button(panel, text=tr("Browse", "浏览"), command=lambda k=key:
                           self.choose(k)).grid(row=row, column=2, padx=(10, 0))
        self.fields["size"]["values"] = ["", "1920x1080", "2560x1440", "3840x2160"]
        options = ttk.Frame(panel)
        options.grid(row=8, columnspan=3, sticky="w", pady=6)
        for key, label in [("wow64", tr("New WoW64", "新版 WoW64")), ("dxvk", "DXVK"),
                           ("fullscreen", tr("Fullscreen", "全屏")), ("hdr", "HDR")]:
            ttk.Checkbutton(options, text=label, variable=self.values[key]).pack(side="left", padx=6)
        ttk.Label(options, text=tr("DXVK FPS limit", "DXVK 帧率上限")).pack(side="left", padx=6)
        ttk.Combobox(options, textvariable=self.values["fps"], width=6,
                     values=["", "30", "60", "90", "120", "144"]).pack(side="left")
        script = Path(__file__).with_name("install-ge.sh")
        groups = [
            [(tr("Official site", "官网下载"), lambda: webbrowser.open("https://hoyoplay.hoyoverse.com/")),
             (tr("Run installer", "运行安装包"), lambda: self.start("setup")),
             (tr("Install Wine-GE", "安装 Wine-GE"), lambda: self.run(subprocess.check_call, ["sh", str(script)])),
             (tr("Install DXVK", "安装 DXVK"), lambda: self.start("dxvk"))],
            [(tr("Scan", "扫描"), lambda: self.refresh()),
             (tr("Diagnostics", "诊断"), self.show_diagnostics),
             (tr("Logs", "日志"), lambda: subprocess.Popen(["xdg-open", str(rt.DATA)]))]]
        for row, actions in enumerate(groups, 9):
            bar = ttk.Frame(panel)
            bar.grid(row=row, columnspan=3, sticky="ew", pady=7)
            if row == 9:
                self.verify_button = ttk.Button(bar, command=self.verify)
                self.verify_button.pack(side="left", expand=True, fill="x")
            for title, fn in actions:
                ttk.Button(bar, text=title, command=fn).pack(side="left", expand=True, fill="x")
        self.hub_button = ttk.Button(bar, command=lambda: self.start("hub"))
        self.hub_button.pack(side="left", expand=True, fill="x")
        self.play_button = ttk.Button(bar, text=tr("Play", "启动"), command=lambda: self.start("game"))
        self.play_button.pack(side="left", expand=True, fill="x")
        self.activity = tk.StringVar()
        ttk.Label(panel, textvariable=self.activity).grid(row=14, columnspan=3, sticky="w", pady=6)
        self.app_controls()
        ttk.Label(panel, textvariable=self.status).grid(row=11, columnspan=3, sticky="w")
        ttk.Label(panel, textvariable=self.failure, foreground="#b63222",
                  wraplength=580).grid(row=12, columnspan=3, sticky="w")
        self.progress = ttk.Progressbar(panel, maximum=100)
        self.progress.grid(row=13, columnspan=3, sticky="ew", pady=6)
        self.verification_controls()
        self.update_failure()
        self.update_version()
        self.fields["game"].bind("<<ComboboxSelected>>", self.update_version)
        self.fields["game"].bind("<FocusOut>", self.update_version)
        self.fields["game"].bind("<Return>", self.update_version)

    def update_version(self, event=None):
        path = self.values["game"].get()
        local = game.version(path) if path and Path(path).is_file() else "?"
        parts = [self.tr("Choose America in-game", "请在游戏内选择 America"),
                 self.tr("Local ", "本地 ") + local]
        if self.release:
            labels = {
                "unselected": ("Select game", "请选择客户端"),
                "missing": ("Check game path", "请检查游戏路径"),
                "unknown": ("Local version unknown", "本地版本未知"),
                "current": ("Versions match", "版本一致"),
                "ahead": ("Local version is newer", "本地版本较新"),
                "incremental": ("Delta update available via HoYoPlay", "HoYoPlay 提供增量更新"),
                "update": ("Update via HoYoPlay", "请用 HoYoPlay 更新"),
            }
            parts.extend([self.tr("Live ", "正式版 ") + self.release.live,
                          self.tr(*labels[self.release.status(path)])])
            if self.release.upcoming:
                parts.append(self.tr("Preload ", "预下载 ") + self.release.upcoming)
        self.version.set("   ·   ".join(parts))

    def translate(self):
        self.values["zh"].set(not self.values["zh"].get())
        self.save()
        self.draw()
        if not self.busy:
            self.refresh()


def verify_installation(folder):
    problems = 0
    try:
        for count, (name, problem) in enumerate(game.verify_files(folder), 1):
            if problem:
                print(f"{problem}: {name}", file=sys.stderr)
                problems += 1
            if count % 500 == 0:
                print(f"Checked {count} entries…", flush=True)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Verification incomplete: {exc}", file=sys.stderr)
        return 2
    print(f"Checked {count} manifest entries. Problems: {problems}")
    return int(bool(problems))


def main():
    os.umask(0o077)
    if sys.argv[1:2] == ["--check-updates"]:
        if len(sys.argv) != 3:
            raise SystemExit("Usage: yaagl --check-updates GAME_DIRECTORY")
        path = Path(sys.argv[2]) / game.GAME
        try:
            release = releases.fetch_release()
        except (HTTPException, OSError, ValueError) as exc:
            raise SystemExit(f"Global version check unavailable ({type(exc).__name__})")
        print(json.dumps(dict(installed=game.version(path) if path.is_file() else None,
                              live=release.live, preload=release.upcoming or None,
                              status=release.status(path))))
        return
    if sys.argv[1:2] == ["--verify"]:
        if len(sys.argv) != 3:
            raise SystemExit("Usage: yaagl --verify GAME_DIRECTORY")
        raise SystemExit(verify_installation(sys.argv[2]))
    rt.DATA.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        handlers=[RotatingFileHandler(rt.DATA / "launcher.log",
                                                      maxBytes=1000000, backupCount=2)])
    if "--diagnose" in sys.argv:
        print(rt.inventory()[1])
        return
    if "--hoyoplay" in sys.argv:
        settings = json.loads(CONFIG.read_text()) if CONFIG.is_file() else {}
        if not settings.get("wine"):
            settings["wine"] = next(iter(rt.runners()), "")
        if not Path(settings.get("hub", "")).is_file():
            hubs = game.discover(rt.PREFIX / "drive_c")[game.HUB]
            if not hubs:
                raise SystemExit("Install HoYoPlay in the selected Wine prefix first.")
            settings["hub"] = hubs[0]
        game.launch("hub", settings)
        return
    root = tk.Tk()
    app = Launcher(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()


if __name__ == "__main__":
    main()
