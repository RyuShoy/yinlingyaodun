# -*- coding: utf-8 -*-
"""
银龄药盾 - 应用启动器

职责：
  1. 若服务未运行，后台启动它（无控制台窗口）
  2. 等服务就绪
  3. 以「应用窗口」模式打开界面（Edge/Chrome 的 --app，无地址栏，像桌面软件）

由根目录的「启动银龄药盾.bat」调用。出错时弹窗提示，并尽力写日志。

设计说明：
  - 应用窗口的独立数据目录优先放 %LOCALAPPDATA%\\YinlingYaodun；
    若该位置不可写（受限环境），依次回退到临时目录、项目内 .appdata；
    全都不可写则不带 --user-data-dir 启动（仍能打开应用窗口）。
  - 这样在任何权限环境下都不会因为"写不了目录"而启动失败。
"""

import ctypes
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / "backend" / ".venv" / "Scripts" / "python.exe"
INDEX = ROOT / "frontend" / "dist" / "index.html"
MAIN = ROOT / "backend" / "main.py"

PORT = 8000
URL = f"http://127.0.0.1:{PORT}"
WINDOW_SIZE = "1040,940"

_LOG_FILE = None


# ---------------- 基础设施 ----------------

def _try_dir(path: Path):
    """目录可创建且可写则返回它，否则 None"""
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return path
    except Exception:
        return None


def pick_app_data():
    """挑一个可写的应用数据目录；都不行则 None"""
    candidates = []
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(Path(local) / "YinlingYaodun")
    candidates.append(Path(tempfile.gettempdir()) / "YinlingYaodun")
    candidates.append(ROOT / ".appdata")
    for c in candidates:
        got = _try_dir(c)
        if got:
            return got
    return None


def log(msg: str) -> None:
    global _LOG_FILE
    if _LOG_FILE is None:
        base = pick_app_data()
        _LOG_FILE = (base / "launcher.log") if base else None
    if not _LOG_FILE:
        return
    try:
        with open(_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except Exception:
        pass


def msgbox(text: str, title: str = "银龄药盾") -> None:
    try:
        ctypes.windll.user32.MessageBoxW(None, text, title, 0x40)
    except Exception:
        print(text)


def server_ready(timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(f"{URL}/api/health", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def find_browser():
    """按优先级找一个支持 --app 模式的浏览器"""
    candidates = []
    for env in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if not base:
            continue
        candidates += [
            Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
            Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe",
        ]
    for c in candidates:
        if c.is_file():
            return c
    return None


# ---------------- 主流程 ----------------

def main() -> int:
    log("---- 启动器开始 ----")

    if not PY.is_file():
        msgbox(f"找不到运行环境：\n{PY}\n\n请先在 backend 目录执行：\npip install -r requirements.txt")
        log(f"缺少 python: {PY}")
        return 1

    if not INDEX.is_file():
        msgbox(f"找不到软件界面文件：\n{INDEX}\n\n请先构建前端。")
        log(f"缺少界面文件: {INDEX}")
        return 1

    # ---- 1. 服务未运行则启动 ----
    server_proc = None
    if server_ready():
        log("服务已在运行，跳过启动")
    else:
        log("正在启动服务 ...")
        creation = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        server_proc = subprocess.Popen(
            [str(PY), str(MAIN)],
            cwd=str(ROOT / "backend"),
            creationflags=creation,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for i in range(90):
            if server_ready():
                log(f"服务就绪，用时约 {i} 秒")
                break
            if server_proc.poll() is not None:
                msgbox("服务启动失败，已退出。\n\n请打开命令行执行 backend\\main.py 查看报错。")
                log("服务进程提前退出")
                return 1
            time.sleep(1)
        else:
            msgbox("服务在 90 秒内未能就绪。\n\n请打开命令行执行 backend\\main.py 查看报错。")
            log("等待服务超时")
            return 1

    # ---- 2. 打开应用窗口 ----
    browser = find_browser()
    if not browser:
        log("未找到 Edge/Chrome，改用默认浏览器")
        os.startfile(URL)
        log("---- 启动器结束 ----")
        return 0

    args = [str(browser), f"--app={URL}", f"--window-size={WINDOW_SIZE}", "--no-first-run"]
    app_data = pick_app_data()
    if app_data:
        args.append(f"--user-data-dir={app_data}")
        log(f"应用数据目录: {app_data}")
    else:
        log("无可写应用数据目录，使用浏览器默认配置文件")

    log(f"打开应用窗口: {browser}")
    try:
        ui = subprocess.Popen(args)
    except Exception as exc:
        log(f"启动浏览器失败: {exc!r}，改用默认浏览器")
        os.startfile(URL)
        log("---- 启动器结束 ----")
        return 0

    # ---- 3. 若服务是本启动器拉起的，则随窗口关闭而停止（像正常软件一样）----
    if server_proc is not None:
        log("开始监控应用窗口（关闭窗口即退出软件）")
        try:
            ui.wait()
        except Exception:
            pass
        log("应用窗口已关闭，正在停止服务 ...")
        try:
            server_proc.terminate()
            server_proc.wait(timeout=10)
        except Exception:
            try:
                server_proc.kill()
            except Exception:
                pass
        log("服务已停止")

    log("---- 启动器结束 ----")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # 兜底：任何异常都弹窗，避免静默失败
        log(f"未捕获异常: {exc!r}")
        msgbox(f"启动器出错：\n{exc}")
        sys.exit(1)
