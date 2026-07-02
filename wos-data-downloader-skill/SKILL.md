---
name: wos-data-downloader-skill
description: This skill should be used when the user needs to bulk download records from Web of Science (WOS) using Selenium browser automation. It handles WOS advanced search result export, anti-detection browser setup, batch export, and resume from interruption.
agent_created: true
version: 1.0.0
author: WorkBuddy Agent
tags: ["web-of-science", "selenium", "data-download", "bibliometrics", "automation"]
---

# WOS Data Downloader

## Overview

This skill automates bulk downloading of Web of Science (WOS) search results into plain-text field-tagged files. It wraps a Selenium-based workflow with:

- Anti-detection browser configuration
- Manual CAPTCHA bypass guidance
- Batch export in chunks of 500 or 1000 records
- Resume from interruption via start index
- Automatic cleanup and file renaming

## When to Use This Skill

Use this skill when the user asks for any of the following:

- Downloading WOS records in bulk
- Exporting Web of Science search results to text files
- Automating WOS full-record or cited-reference downloads
- Batch exporting bibliometric data from WOS
- Resuming a failed or interrupted WOS download

The skill is triggered by keywords such as: WOS, Web of Science, 论文采集, 批量导出, 全记录, 引用参考文献.

## Prerequisites

Before running the workflow, the user must confirm the following are ready:

1. **Google Chrome browser installed** and its version known.
2. **ChromeDriver** matching the Chrome major version, downloaded from https://googlechromelabs.github.io/chrome-for-testing/ and placed on the system PATH, or pass its path explicitly.
3. **Python 3.8+** with the `selenium` package installed (`pip install selenium`).
4. **A valid WOS subscription** and network access to https://webofscience.clarivate.cn.
5. **Downloads folder** and **save folder** must be on the same drive (Windows `rename` limitation).

## Workflow

This skill uses a **Web UI wizard** that guides the user through opening Chrome, completing CAPTCHA, and starting the export. Run `scripts/wos_server.py` and open http://localhost:5007.

### Web UI Workflow

1. **Start the server**:
   ```bash
   python scripts/wos_server.py
   ```
2. Open http://localhost:5007 in a browser.
3. Configure the export settings on the page (downloads path, save path, format, start index).
4. Click **Open Chrome**. The wizard will launch Chrome and navigate to WOS.
5. Follow the on-screen instructions to manually bypass the CAPTCHA:
   - Open a new tab in the Chrome window.
   - Navigate to the same WOS URL.
   - Complete the human verification.
   - Return to the Selenium-controlled tab and refresh the target search results page.
6. Click **Start Export**. The server will run the batch export loop in the background and show progress/logs in the web UI.
7. If interrupted, note the failed batch start index, update the **Start index** field, and click **Start Export** again.

### Step 1: Gather Required Parameters

When configuring the web UI, ask the user for:

- `save_path`: directory where the exported files should be saved (required)
- `downloads_path`: browser default download directory, usually `~/Downloads` (required)
- `export_format`: one of `full_with_cited` (default, max 500 per batch) or `full_record` (max 1000 per batch)
- `start_index`: record number to start from, default 1 (useful for resuming after failure)
- `chromedriver_path`: optional path to `chromedriver.exe`; omit if it is on PATH

If the user does not specify, use sensible defaults and confirm them.

### Step 2: Prepare Environment

1. Verify that `save_path` and `downloads_path` exist; create `save_path` if needed.
2. Delete any pre-existing `savedrecs.txt` in `downloads_path` to avoid rename conflicts.
3. Verify that `selenium` and `flask` are importable; if not, instruct the user to install them (`pip install selenium flask flask-cors`).

### Step 3: Launch Browser and Bypass Anti-Bot Detection

Run `scripts/wos_server.py` to:

1. Launch Chrome with anti-detection flags.
2. Navigate to the WOS advanced search URL.
3. Guide the user to manually complete the CAPTCHA/anti-bot flow:
   - Open a new browser tab manually.
   - Navigate to the same WOS URL in the new tab.
   - Complete any human verification challenge.
   - Once inside the WOS database, return to the original Selenium-controlled tab and refresh or navigate to the target search results URL.
   - Click **Start Export** in the web UI.

This manual step is required because WOS detects pure Selenium automation and blocks the database even after a successful CAPTCHA.

### Step 4: Execute Batch Export

After the user confirms access, run the export loop:

1. Read the total result count from `div[data-ta-search-info-count]`.
2. Determine batch size based on `export_format`:
   - `full_with_cited` → 500 records per batch
   - `full_record` → 1000 records per batch
3. For each batch from `start_index` to `total_count`:
   - Open the export menu.
   - Select **Plain Text File**.
   - Choose **Records from** and enter the start/end range.
   - Select the appropriate record content format.
   - Click **Export** and wait up to 300 seconds for the download.
   - Move `savedrecs.txt` from `downloads_path` to `save_path` with a descriptive name.
   - Handle CAPTCHA pauses every ~10 exports by waiting for the user to complete them manually in the browser.

### Step 5: Handle Interruptions

If the export fails or is interrupted:

1. Note the last successful `start_index` from the logs.
2. Ask the user to delete any stale `savedrecs.txt` in `downloads_path` if it exists.
3. In the web UI, update the **Start index** field and click **Start Export** again.

## Usage

Start the web wizard from the skill directory:

```bash
python scripts/wos_server.py
```

Then open http://localhost:5007 in a browser. The web UI provides:

- Step-by-step CAPTCHA bypass instructions.
- Export settings form.
- Live progress bar and log output.
- One-click **Open Chrome** and **Start Export** buttons.

## Reference Materials

- `references/wos_xpaths_and_config.md`: Current WOS page selectors, batch sizes, environment setup, and troubleshooting notes.
- `assets/index.html`: The web UI wizard for the skill.
- `scripts/wos_server.py`: Flask backend that serves the web UI and runs Selenium automation.
- `scripts/wos_downloader.py`: Core export logic used by the web server.
- `scripts/download_chromedriver.py`: Helper to automatically download a matching ChromeDriver.
- `scripts/get_chrome_version.py`: Helper to read the installed Chrome version.

## Important Notes

- WOS page selectors change over time. If a click fails, check `references/wos_xpaths_and_config.md` and update the XPath accordingly.
- This skill is for legitimate academic research. Users must comply with their institution's WOS subscription terms and rate limits.
- The web UI server stores the Selenium driver in memory. If the server is restarted, the browser connection is lost and the user must reopen Chrome.
- **Resource cleanup**: Closing the web page, pressing Ctrl+C in the terminal, or clicking "关闭 Chrome" will automatically close ChromeDriver and Chrome. The server registers `atexit` and signal handlers to prevent orphan processes and ports.
