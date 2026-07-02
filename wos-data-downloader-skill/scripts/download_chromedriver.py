import json
import shutil
import urllib.request
import zipfile
from pathlib import Path
import sys

# Windows 终端默认 gbk，强制使用 utf-8 输出中文
if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

CHROME_VERSION = "149.0.7827.115"
API_URL = "https://googlechromelabs.github.io/chrome-for-testing/known-good-versions-with-downloads.json"
DOWNLOAD_DIR = Path(r"C:\Users\guyue\.workbuddy\skills\wos-data-downloader\scripts")

def main():
    print(f"正在查找 Chrome {CHROME_VERSION} 对应的 ChromeDriver...")
    
    with urllib.request.urlopen(API_URL) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    
    target = None
    for v in data.get("versions", []):
        if v["version"] == CHROME_VERSION:
            target = v
            break
    
    if not target:
        # 退而求其次，找主版本 149 的最新版本
        for v in reversed(data.get("versions", [])):
            if v["version"].startswith("149."):
                target = v
                break
    
    if not target:
        print("未找到匹配的 ChromeDriver 版本")
        sys.exit(1)
    
    print(f"使用版本: {target['version']}")
    
    downloads = target.get("downloads", {}).get("chromedriver", [])
    download_url = None
    for d in downloads:
        if d["platform"] == "win64":
            download_url = d["url"]
            break
    
    if not download_url:
        print("未找到 win64 平台 chromedriver 下载链接")
        sys.exit(1)
    
    zip_path = DOWNLOAD_DIR / "chromedriver-win64.zip"
    print(f"下载: {download_url}")
    urllib.request.urlretrieve(download_url, zip_path)
    
    print(f"解压到: {DOWNLOAD_DIR}")
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall(DOWNLOAD_DIR)
    
    zip_path.unlink()
    
    extracted_driver = DOWNLOAD_DIR / "chromedriver-win64" / "chromedriver.exe"
    final_driver = DOWNLOAD_DIR / "chromedriver.exe"
    
    if extracted_driver.exists():
        extracted_driver.replace(final_driver)
        shutil.rmtree(DOWNLOAD_DIR / "chromedriver-win64")
    
    print(f"✓ ChromeDriver 已保存: {final_driver}")

if __name__ == "__main__":
    main()
