#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web of Science (WOS) 数据自动化导出核心模块

功能：
- 启动反检测 Chrome 浏览器并打开 WOS 高级检索页
- 按批次导出检索结果（全记录与引用参考文献，或仅全记录）
- 自动将下载文件重命名并移动到保存目录
- 支持中断后从指定起点续传

此模块由 wos_server.py 导入使用，提供 Web 向导界面。
"""

import os
import random
import sys
import time
from pathlib import Path

# Windows 终端默认 gbk，强制使用 utf-8 输出中文
if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


DEFAULT_WOS_URL = "https://webofscience.clarivate.cn/wos/alldb/advanced-search"

# 导出格式对应的批次大小上限
BATCH_SIZES = {
    "full_with_cited": 500,
    "full_record": 1000,
}

# XPath 选择器（如 WOS 页面改版，需要同步更新）
SELECTORS = {
    "export_menu_button": '//*[@id="export-trigger-btn"]/span[2]/span',
    "export_field_tagged": '//*[@id="exportToFieldTaggedButton"]',
    "records_from_radio": '//*[@id="radio3"]/div/label',
    "mark_from_input": '//*[@name="markFrom"]',
    "mark_to_input": '//*[@name="markTo"]',
    "format_dropdown": '//*[@id="primary-content"]/div/div[2]/app-input-route[1]/app-export-overlay/div/div[3]/div[2]/app-export-out-details/div/div[2]/form/div/div[1]/wos-select/button/span[1]',
    "format_full_record": '//*[@id="global-select"]/div/div/div[3]/span[1]',
    "format_full_with_cited": '//*[@id="global-select"]/div/div/div[4]/span[1]',
    "export_button": '//*[@id="exportButton"]',
    "total_count": 'div[data-ta-search-info-count]',
}


def setup_driver(chromedriver_path: str = None, headless: bool = False):
    """启动 Chrome 并返回 driver，已做基础反检测配置。"""
    opts = Options()
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    )
    # 保持浏览器窗口打开，方便用户手动操作
    opts.add_experimental_option("detach", True)

    if headless:
        opts.add_argument("--headless=new")

    service = Service(chromedriver_path) if chromedriver_path else Service()
    driver = webdriver.Chrome(service=service, options=opts)

    # 隐藏 navigator.webdriver 标志
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                window.navigator.chrome = undefined;
                Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
                Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3]});
            """
        },
    )
    return driver


def open_wos(driver, url: str = DEFAULT_WOS_URL):
    """打开 WOS 页面并模拟简单的人类鼠标移动。"""
    driver.get(url)
    time.sleep(random.uniform(2, 5))
    ActionChains(driver).move_by_offset(10, 10).perform()


def get_total_count(driver):
    """从页面读取检索结果总数。"""
    try:
        count_element = driver.find_element(By.CSS_SELECTOR, SELECTORS["total_count"])
        total = int(count_element.get_attribute("data-ta-search-info-count"))
        return total
    except Exception as e:
        raise RuntimeError(
            "无法读取检索结果总数。请确认当前页面已处于 WOS 检索结果列表。"
        ) from e


def click_with_retry(driver, xpath, timeout=10, retries=3):
    """尝试点击元素，失败时重试。"""
    last_exc = None
    for _ in range(retries):
        try:
            elem = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            elem.click()
            return
        except Exception as e:
            last_exc = e
            time.sleep(1)
    raise RuntimeError(f"点击元素失败: {xpath}") from last_exc


def export_batch(driver, start: int, end: int, export_format: str):
    """执行单批次导出。"""
    # 1. 点击导出菜单
    click_with_retry(driver, SELECTORS["export_menu_button"])
    time.sleep(random.uniform(0.5, 1.5))

    # 2. 选择 Plain Text File（原文本文件）
    click_with_retry(driver, SELECTORS["export_field_tagged"])
    time.sleep(random.uniform(0.5, 1.5))

    # 3. 选择 Records from
    click_with_retry(driver, SELECTORS["records_from_radio"])
    time.sleep(random.uniform(0.5, 1.5))

    # 4. 输入开始和结束条数
    mark_from = driver.find_element(By.XPATH, SELECTORS["mark_from_input"])
    mark_from.clear()
    time.sleep(random.uniform(0.3, 0.8))
    mark_from.send_keys(str(start))
    time.sleep(random.uniform(0.3, 0.8))

    mark_to = driver.find_element(By.XPATH, SELECTORS["mark_to_input"])
    mark_to.clear()
    time.sleep(random.uniform(0.3, 0.8))
    mark_to.send_keys(str(end))
    time.sleep(random.uniform(0.3, 0.8))

    # 5. 打开格式下拉框
    click_with_retry(driver, SELECTORS["format_dropdown"])
    time.sleep(random.uniform(0.5, 1.0))

    # 6. 选择导出格式
    if export_format == "full_record":
        click_with_retry(driver, SELECTORS["format_full_record"])
    else:
        click_with_retry(driver, SELECTORS["format_full_with_cited"])
    time.sleep(random.uniform(1.0, 2.0))

    # 7. 点击导出按钮
    click_with_retry(driver, SELECTORS["export_button"])

    # 8. 等待导出按钮消失（最多 300 秒）
    try:
        WebDriverWait(driver, 300).until_not(
            EC.presence_of_element_located((By.XPATH, SELECTORS["export_button"]))
        )
    except TimeoutException:
        raise RuntimeError("导出等待超时，可能遇到人机验证或网络问题。")

    # 每 4000 条额外休息，降低被封概率
    if start % 4000 == 0:
        time.sleep(random.uniform(30, 60))

    time.sleep(random.uniform(1, 2))


def cleanup_old_file(downloads_path: Path):
    """启动前清理可能残留的 savedrecs.txt。"""
    old_file = downloads_path / "savedrecs.txt"
    if old_file.exists():
        try:
            old_file.unlink()
            print("发现旧的 savedrecs.txt 残留文件，已清理")
        except PermissionError:
            print("⚠ savedrecs.txt 正在被占用，请关闭相关文件或下载窗口后重试。")
            sys.exit(1)


def move_downloaded_file(downloads_path: Path, save_path: Path, folder_name: str, start: int, end: int, export_format: str):
    """将下载好的 savedrecs.txt 重命名并移动到保存目录。"""
    old_file = downloads_path / "savedrecs.txt"
    if not old_file.exists():
        raise FileNotFoundError(
            f"未找到下载文件: {old_file}。请检查下载路径和浏览器设置。"
        )

    prefix = "全记录与引用" if export_format == "full_with_cited" else "全记录"
    new_file = save_path / f"{prefix}_{folder_name}_{start}_{end}.txt"
    old_file.rename(new_file)
    print(f"✓ 文件已保存: {new_file}")


def download_loop(
    driver,
    downloads_path: Path,
    save_path: Path,
    export_format: str = "full_with_cited",
    start_index: int = 1,
    status_dict: dict = None,
    stop_flag: list = None,
):
    """主循环：分批导出所有检索结果。

    当传入 status_dict 时，会把进度写入该字典，便于前端轮询。
    当传入 stop_flag（可变列表）时，每批导出前检查 stop_flag[0]，为 True 则提前终止。
    """
    folder_name = save_path.name
    batch_size = BATCH_SIZES[export_format]

    def log(msg):
        if status_dict is not None:
            status_dict.setdefault("logs", []).append(msg)
            status_dict["logs"] = status_dict["logs"][-200:]
        else:
            print(msg)

    total = get_total_count(driver)
    log(f"共有 {total} 条文献数据，开始导出（格式：{export_format}，批次：{batch_size}）...")
    if status_dict is not None:
        status_dict["total"] = total
        status_dict["current"] = start_index - 1

    for start in range(start_index, total + 1, batch_size):
        # 检查停止标志
        if stop_flag is not None and stop_flag[0]:
            log(f"[STOP] 用户请求停止，当前进度: {start - 1}/{total}")
            break

        end = min(start + batch_size - 1, total)

        # 导出前确保没有残留文件
        cleanup_old_file(downloads_path)

        try:
            export_batch(driver, start, end, export_format)
            move_downloaded_file(downloads_path, save_path, folder_name, start, end, export_format)
            log(f"[OK] 成功导出 {start}-{end} 条数据")
            if status_dict is not None:
                status_dict["current"] = end
        except Exception as e:
            log(f"[ERROR] 导出 {start}-{end} 条数据时出错。")
            log(f"  错误信息: {e}")
            log(f"  建议: 检查残留文件，更新起始索引为 {start} 后重新导出。")
            raise
