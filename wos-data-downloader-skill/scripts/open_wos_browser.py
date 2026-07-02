#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
仅打开 Chrome 并导航到 WOS 高级检索页，用于手动操作。
浏览器会保持打开（detach=True）。
"""

import sys
from pathlib import Path

# Windows 终端默认 gbk，强制使用 utf-8 输出中文
if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).parent))

from wos_downloader import DEFAULT_WOS_URL, setup_driver, open_wos


def main():
    driver = setup_driver()
    open_wos(driver, DEFAULT_WOS_URL)
    print("\n[OK] Chrome 已打开并导航到 WOS 高级检索页。")
    print("请完成以下反爬绕过步骤：")
    print("1. 在当前 Chrome 窗口中手动新建一个标签页。")
    print(f"2. 在新标签页中访问: {DEFAULT_WOS_URL}")
    print("3. 手动完成人机验证，直到成功进入 WOS 数据库。")
    print("4. 回到第一个标签页，刷新或重新进入目标检索结果页面。")
    print("5. 之后可在浏览器中手动导出，或运行 wos_downloader.py 继续自动化。")
    print("\n脚本已退出，浏览器窗口会保持打开。")


if __name__ == "__main__":
    main()
