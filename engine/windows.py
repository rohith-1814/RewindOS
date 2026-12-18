import os, sys, time, subprocess, re
from pathlib import Path
import psutil

if sys.platform == "win32":
    import win32gui as gui, win32api as api, win32process, win32com.client as com, ctypes

    ctypes.windll.user32.SetProcessDPIAware()


def permitted(x, rules):
    return not any(
        rule.strip().lower() in "\n".join(str(v) for v in x.values()).lower()
        for rule in rules.splitlines()
        if rule.strip()
    )


def fit(rect, old, new):
    a, b, c, d = old
    l, t, r, h = new

    def scale(v, start, end, size):
        return round((v - start) * size / max(1, end - start))

    x, y, u, v = rect
    w = min(r - l, max(100, scale(u, x, x + c - a, r - l)))
    height = min(h - t, max(80, scale(v, y, y + d - b, h - t)))
    left = max(l, min(r - w, l + scale(x, a, c, r - l)))
    top = max(t, min(h - height, t + scale(y, b, d, h - t)))
    return left, top, left + w, top + height


def monitors():
    return [api.GetMonitorInfo(m[0])["Work"] for m in api.EnumDisplayMonitors()]


def windows():
    handles = []
    gui.EnumWindows(lambda h, _: handles.append(h), None)
    for h in handles:
        try:
            if (
                not gui.IsWindowVisible(h)
                or gui.GetWindow(h, 4)
                or not gui.GetWindowTextLength(h)
            ):
                continue
            p = psutil.Process(win32process.GetWindowThreadProcessId(h)[1])
            exe = p.exe()
            if re.match(r"^[A-Za-z]:\\", exe):
                yield h, exe, p
        except Exception:
            continue


def folders():
    result = {}
    try:
        for w in com.Dispatch("Shell.Application").Windows():
            try:
                result[int(w.HWND)] = str(w.Document.Folder.Self.Path)
            except Exception:
                continue
    except Exception:
        pass
    return result


def capture(rules, feeds):
    if sys.platform != "win32":
        raise RuntimeError("Window capture requires Windows 10 or 11")
    dirs = folders()
    screens = monitors()
    result = []
    seen = set()
    for h, exe, p in windows():
        app = Path(exe).stem.lower()
        if app in (
            "electron",
            "rewindos",
            "shellexperiencehost",
            "textinputhost",
            "searchhost",
            "startmenuexperiencehost",
            "brave",
            "firefox",
            "opera",
            "vivaldi",
            "applicationframehost",
        ):
            continue
        try:
            if app in ("chrome", "msedge", "code"):
                if app in seen:
                    continue
                seen.add(app)
                for path in feeds.get(app, []):
                    result.append(
                        dict(
                            app=app,
                            exe=exe,
                            path=path,
                            kind="project" if app == "code" else "tab",
                        )
                    )
                continue
            path = ""
            kind = "app"
            if app == "explorer":
                path = dirs.get(h, "")
                if not re.match(r"^[A-Za-z]:\\", path):
                    continue
                kind = "folder"
            if app in ("cmd", "powershell", "pwsh"):
                path = p.cwd()
                kind = "terminal"
            if app in ("notepad", "sumatrapdf"):
                args = p.cmdline()
                if (
                    len(args) == 2
                    and re.match(r"^[A-Za-z]:\\", args[1])
                    and Path(args[1]).suffix.lower() in (".txt", ".pdf", ".md")
                ):
                    path = args[1]
                    kind = "document"
            _, state, _, _, rect = gui.GetWindowPlacement(h)
            work = api.GetMonitorInfo(api.MonitorFromWindow(h, 2))["Work"]
            result.append(
                dict(
                    app=app,
                    exe=exe,
                    path=path,
                    kind=kind,
                    rect=rect,
                    work=work,
                    screens=screens,
                    state=state,
                )
            )
        except Exception:
            continue
    return [x for x in result if permitted(x, rules)]


def launch(args, cwd=None):
    subprocess.Popen(
        args,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
    )


def restore(x, feeds, used):
    exe, path, kind = x["exe"], x["path"], x["kind"]
    if not Path(exe).is_file() or Path(exe).suffix.lower() != ".exe":
        raise ValueError("Missing executable")
    if path and kind != "tab" and not Path(path).exists():
        raise ValueError("Missing file or directory")
    if kind in ("tab", "project"):
        if path in feeds.get(x["app"], []):
            return "Already open"
        launch([exe, path])
        return "Open requested"

    def match():
        dirs = folders() if kind == "folder" else {}
        for h, e, p in windows():
            if h in used or exe.lower() != e.lower():
                continue
            try:
                if kind == "folder" and dirs.get(h) != path:
                    continue
                if kind == "document" and path not in p.cmdline():
                    continue
                if kind == "terminal" and p.cwd() != path:
                    continue
                return h
            except Exception:
                continue

    h = match()
    if not h:
        if kind == "app" and any(e.lower() == exe.lower() for _, e, _ in windows()):
            return "Running • no additional window opened"
        args = [exe]
        if kind in ("document", "folder"):
            args.append(path)
        if kind == "terminal":
            args += ["/D"] if x["app"] == "cmd" else ["-NoProfile"]
        launch(args, cwd=path if kind == "terminal" else None)
        for _ in range(24):
            time.sleep(0.25)
            h = match()
            if h:
                break
    if not h:
        raise ValueError("Launch requested, window unconfirmed")
    used.add(h)
    screens = monitors()
    work = tuple(x["work"])
    target = (
        work
        if work in screens
        else api.GetMonitorInfo(api.MonitorFromPoint((0, 0), 1))["Work"]
    )
    rect = fit(x["rect"], work, target)
    gui.SetWindowPlacement(
        h, (0, x["state"] if x["state"] in (2, 3) else 1, (-1, -1), (-1, -1), rect)
    )
    return "Layout applied"
