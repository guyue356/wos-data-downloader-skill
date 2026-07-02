#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WOS 数据下载 Skill 的前端向导服务器

运行方式：
    python scripts/wos_server.py

然后打开浏览器访问 http://localhost:5000
"""

import atexit
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

# Windows 终端默认 gbk，强制使用 utf-8 输出中文
if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def get_chrome_version():
    """获取 Chrome 主版本号。"""
    if sys.platform == "win32":
        chrome_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        ]
        for path in chrome_paths:
            if Path(path).exists():
                try:
                    # 使用 PowerShell 获取文件版本（更可靠）
                    result = subprocess.run(
                        ["powershell", "-command", f"(Get-Item '{path}').VersionInfo.FileVersion"],
                        capture_output=True, text=True, timeout=10
                    )
                    version = result.stdout.strip()
                    if version and version[0].isdigit():
                        return version.split(".")[0]
                except Exception:
                    pass
                # 备用方案：读取注册表
                try:
                    import winreg
                    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon")
                    version, _ = winreg.QueryValueEx(key, "version")
                    winreg.CloseKey(key)
                    return version.split(".")[0]
                except Exception:
                    pass
    elif sys.platform == "darwin":
        try:
            result = subprocess.run(
                ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--version"],
                capture_output=True, text=True, timeout=10
            )
            version = result.stdout.strip().split()[-1]
            return version.split(".")[0]
        except Exception:
            pass
    else:
        chrome_bin = shutil.which("google-chrome") or shutil.which("chromium")
        if chrome_bin:
            try:
                result = subprocess.run([chrome_bin, "--version"], capture_output=True, text=True, timeout=10)
                version = result.stdout.strip().split()[-1]
                return version.split(".")[0]
            except Exception:
                pass
    return None


def get_chromedriver_version(driver_path):
    """获取 ChromeDriver 主版本号。"""
    try:
        result = subprocess.run(
            [str(driver_path), "--version"], capture_output=True, text=True, timeout=10
        )
        # 输出格式: "ChromeDriver 137.0.7151.69"
        version = result.stdout.strip().split()[1]
        return version.split(".")[0]
    except Exception:
        return None


def check_dependencies():
    """检查运行所需的依赖，返回 (success, errors) 元组。"""
    errors = []
    warnings = []

    # 1. 检查 Python 包
    packages = {
        "selenium": "pip install selenium",
        "flask": "pip install flask",
        "flask_cors": "pip install flask-cors",
    }
    for pkg, install_cmd in packages.items():
        try:
            __import__(pkg)
        except ImportError:
            errors.append(f"❌ 缺少 Python 包: {pkg}  →  安装命令: {install_cmd}")

    # 2. 检查 ChromeDriver
    script_dir = Path(__file__).parent
    default_driver = script_dir / "chromedriver.exe"
    chromedriver_path = None

    if default_driver.exists():
        chromedriver_path = default_driver
        print(f"✅ ChromeDriver: {default_driver}")
    elif shutil.which("chromedriver"):
        chromedriver_path = shutil.which("chromedriver")
        print(f"✅ ChromeDriver: 系统 PATH 中")
    else:
        errors.append(
            "❌ 未找到 ChromeDriver\n"
            "   下载地址: https://googlechromelabs.github.io/chrome-for-testing/\n"
            "   请下载与 Chrome 版本匹配的 chromedriver.exe，放入 scripts/ 目录或系统 PATH"
        )

    # 3. 检查 Chrome 浏览器
    chrome_version = get_chrome_version()
    if chrome_version:
        print(f"✅ Chrome 浏览器已安装 (版本 {chrome_version})")
    else:
        errors.append(
            "❌ 未找到 Google Chrome 浏览器\n"
            "   下载地址: https://www.google.cn/chrome/"
        )

    # 4. 检查版本匹配
    if chromedriver_path and chrome_version:
        driver_version = get_chromedriver_version(chromedriver_path)
        if driver_version:
            print(f"✅ ChromeDriver 版本: {driver_version}")
            if driver_version != chrome_version:
                warnings.append(
                    f"⚠️  ChromeDriver 版本 ({driver_version}) 与 Chrome 版本 ({chrome_version}) 不匹配！\n"
                    f"   可能导致浏览器无法启动。\n"
                    f"   下载匹配版本: https://googlechromelabs.github.io/chrome-for-testing/"
                )
        else:
            warnings.append("⚠️  无法获取 ChromeDriver 版本，跳过版本匹配检查")

    # 显示警告
    for w in warnings:
        print(w)

    return len(errors) == 0, errors


# 启动前检查依赖
_deps_ok, _deps_errors = check_dependencies()
if not _deps_errors:
    print("✅ 所有依赖检查通过\n")

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

# 将当前目录加入路径，以便导入 wos_downloader
sys.path.insert(0, str(Path(__file__).parent))

from wos_downloader import (
    DEFAULT_WOS_URL,
    BATCH_SIZES,
    cleanup_old_file,
    download_loop,
    open_wos,
    setup_driver,
)

# 相对于脚本文件定位资源目录，确保跨机器可移植
_SCRIPT_DIR = Path(__file__).parent
_BASE_DIR = _SCRIPT_DIR.parent
ASSETS_DIR = _BASE_DIR / "assets"

# 设置 Flask 应用根目录为项目根目录，确保 send_from_directory 能找到静态文件
app = Flask(__name__, root_path=str(_BASE_DIR))
CORS(app)

# 全局状态
state = {
    "step": "idle",  # idle, browser_opening, browser_opened, exporting, completed, error
    "message": "点击「打开 Chrome」开始",
    "logs": [],
    "progress": {"current": 0, "total": 0},
    "error": None,
}

_driver = None
_export_thread = None
_stop_flag = [False]  # 可变列表，download_loop 每批检查 [0]


def cleanup_resources():
    """清理所有残留资源：关闭 ChromeDriver 和 Chrome 浏览器。"""
    global _driver
    if _driver is not None:
        try:
            _driver.quit()
            print("✅ ChromeDriver 已关闭")
        except Exception:
            pass
        _driver = None


# 注册退出清理：正常退出、Ctrl+C、kill 信号都会触发
atexit.register(cleanup_resources)

# Windows 下 atexit 对 signal.SIGTERM 不够可靠，额外注册信号处理
def _signal_handler(sig, frame):
    cleanup_resources()
    sys.exit(0)

signal.signal(signal.SIGINT, _signal_handler)
signal.signal(signal.SIGTERM, _signal_handler)


def log(msg):
    """记录日志并更新状态。"""
    timestamp = time.strftime("%H:%M:%S")
    line = f"[{timestamp}] {msg}"
    state["logs"].append(line)
    if len(state["logs"]) > 300:
        state["logs"] = state["logs"][-300:]
    print(line)


def update_step(step, message=None):
    state["step"] = step
    if message:
        state["message"] = message
    log(message or step)


@app.route("/")
def index():
    return send_from_directory(ASSETS_DIR, "index.html")


@app.route("/assets/<path:path>")
def serve_assets(path):
    return send_from_directory(ASSETS_DIR, path)


@app.route("/api/status", methods=["GET"])
def get_status():
    return jsonify(state)


@app.route("/api/open_browser", methods=["POST"])
def open_browser():
    global _driver
    data = request.get_json() or {}
    chromedriver_path = data.get("chromedriver") or None
    headless = data.get("headless", False)

    try:
        update_step("browser_opening", "正在启动 Chrome...")
        _driver = setup_driver(chromedriver_path, headless)
        open_wos(_driver, DEFAULT_WOS_URL)
        update_step(
            "browser_opened",
            "Chrome 已打开。请按页面提示完成人机验证绕过步骤。",
        )
    except Exception as e:
        update_step("error", f"打开 Chrome 失败: {e}")
        state["error"] = str(e)

    return jsonify(state)


@app.route("/api/start_export", methods=["POST"])
def start_export():
    global _export_thread, _stop_flag

    if _driver is None:
        state["step"] = "error"
        state["message"] = "请先打开 Chrome 并完成人机验证"
        return jsonify(state)

    data = request.get_json() or {}
    downloads_path = Path(data.get("downloads", str(Path.home() / "Downloads")))
    save_path = Path(data.get("save", str(_BASE_DIR / "exports")))
    export_format = data.get("format", "full_with_cited")
    start_index = int(data.get("start", 1))

    if export_format not in BATCH_SIZES:
        state["step"] = "error"
        state["message"] = f"不支持的导出格式: {export_format}"
        return jsonify(state)

    if not downloads_path.is_dir():
        state["step"] = "error"
        state["message"] = f"下载目录不存在: {downloads_path}"
        return jsonify(state)

    save_path.mkdir(parents=True, exist_ok=True)
    cleanup_old_file(downloads_path)

    _stop_flag[0] = False

    def run():
        try:
            update_step(
                "exporting",
                f"开始导出：格式={export_format}，起始={start_index}，保存={save_path}",
            )
            # 直接使用全局 state 的 progress 和 logs，实现前端实时更新
            state["progress"] = {"logs": [], "current": 0, "total": 0}
            download_loop(
                _driver,
                downloads_path,
                save_path,
                export_format,
                start_index,
                status_dict=state["progress"],
                stop_flag=_stop_flag,
            )
            update_step("completed", "所有数据导出完成。")
        except Exception as e:
            state["error"] = str(e)
            update_step("error", f"导出中断: {e}")

    _export_thread = threading.Thread(target=run, daemon=True)
    _export_thread.start()

    return jsonify(state)


@app.route("/api/stop", methods=["POST"])
def stop_export():
    _stop_flag[0] = True
    update_step("idle", "已请求停止导出。")
    return jsonify(state)


@app.route("/api/scan_progress", methods=["POST"])
def scan_progress():
    """扫描导出保存目录，根据已下载文件推断当前进度。"""
    import re

    data = request.get_json() or {}
    save_path = Path(data.get("save", str(_BASE_DIR / "exports")))
    export_format = data.get("format", "full_with_cited")

    if not save_path.is_dir():
        return jsonify({"found": False, "message": f"目录不存在: {save_path}", "next_start": 1})

    # 文件名格式: {prefix}_{folder_name}_{start}_{end}.txt
    prefix = "全记录与引用" if export_format == "full_with_cited" else "全记录"
    pattern = re.compile(rf"^{re.escape(prefix)}_.*?_(\d+)_(\d+)\.txt$")

    max_end = 0
    files_found = []
    for f in save_path.iterdir():
        if f.is_file():
            m = pattern.match(f.name)
            if m:
                start, end = int(m.group(1)), int(m.group(2))
                files_found.append({"name": f.name, "start": start, "end": end})
                if end > max_end:
                    max_end = end

    if not files_found:
        return jsonify({
            "found": False,
            "message": f"未在 {save_path} 中找到已下载的 {prefix} 文件",
            "next_start": 1,
        })

    files_found.sort(key=lambda x: x["start"])
    next_start = max_end + 1
    batch_size = BATCH_SIZES[export_format]
    batch_num = (max_end // batch_size) + 1

    return jsonify({
        "found": True,
        "message": f"已发现 {len(files_found)} 个文件，最后一批结束于第 {max_end} 条，建议从第 {next_start} 条继续",
        "next_start": next_start,
        "max_end": max_end,
        "file_count": len(files_found),
        "batch_num": batch_num,
        "files": files_found[-5:],  # 只返回最后 5 个文件供参考
    })


@app.route("/api/open_folder", methods=["POST"])
def open_folder():
    """打开导出保存目录。"""
    data = request.get_json() or {}
    save_path = data.get("save", "")
    if not save_path:
        # 从上次导出的参数中获取
        save_path = str(_BASE_DIR / "exports")

    save_dir = Path(save_path)
    if not save_dir.exists():
        return jsonify({"error": f"目录不存在: {save_path}"}), 400

    try:
        if sys.platform == "win32":
            os.startfile(str(save_dir))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(save_dir)])
        else:
            subprocess.Popen(["xdg-open", str(save_dir)])
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/cleanup", methods=["POST"])
def api_cleanup():
    """关闭 ChromeDriver 和 Chrome 浏览器，清理残留进程。"""
    cleanup_resources()
    update_step("idle", "已关闭 Chrome 并清理资源。")
    return jsonify(state)


@app.route("/api/shutdown", methods=["POST"])
def api_shutdown():
    """关闭服务器自身（先清理资源，再终止进程）。"""
    cleanup_resources()

    def _shutdown():
        time.sleep(0.3)
        os._exit(0)

    threading.Thread(target=_shutdown, daemon=True).start()
    return jsonify({"message": "服务器正在关闭..."})


def main():
    # 如果有依赖缺失，显示错误并退出
    if _deps_errors:
        print("\n" + "=" * 50)
        print("依赖检查失败，无法启动服务器:")
        print("=" * 50)
        for err in _deps_errors:
            print(err)
        print("=" * 50)
        print("请安装缺失的依赖后重新运行。\n")
        sys.exit(1)

    log("WOS 下载向导已启动。请打开 http://localhost:5007")
    app.run(host="127.0.0.1", port=5007, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
