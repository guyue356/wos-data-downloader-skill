# WOS Data Downloader

基于 Selenium 的 Web of Science (WOS) 文献数据批量自动化导出工具，支持反检测浏览器配置、分批导出、中断续传，提供 Web 向导界面。

---

## 项目简介

Web of Science 是全球最权威的学术文献数据库之一，科研人员经常需要批量导出大量检索结果用于文献计量分析、系统综述或数据挖掘。然而 WOS 官方并未提供便捷的批量导出 API，手动逐批导出效率极低且容易出错。

本项目通过 Selenium 浏览器自动化技术，实现了 WOS 检索结果的全自动批量导出。核心解决了以下问题：

- **反检测绕过**：WOS 对自动化浏览器有严格的检测机制，本项目通过多层反检测配置（隐藏 `navigator.webdriver`、伪造 User-Agent、禁用自动化标志等）降低被识别概率
- **人机验证协作**：设计了「手动新建标签页绕过」策略，让用户在独立标签页完成 CAPTCHA，避免 Selenium 控制的页面被封锁
- **大批量分批导出**：根据导出格式自动计算批次大小（全记录 1000 条/批，含引用 500 条/批），循环执行导出-重命名-保存
- **中断续传**：记录每批次的起始索引，失败后可从断点恢复，避免重复导出

## 核心能力

### 反检测浏览器自动化

**功能**：启动经过反检测配置的 Chrome 浏览器，隐藏 `navigator.webdriver` 等自动化特征。

**解决的问题**：普通 Selenium 启动的浏览器会被 WOS 识别为自动化工具并直接封锁。

**价值**：降低被检测概率，保障导出任务的稳定性。

### 半自动化人机验证绕过

**功能**：通过"新建标签页 → 手动验证 → 返回刷新"的方式绕过 WOS 反爬机制。

**解决的问题**：纯自动化方案无法通过人机验证，纯手动方案效率太低。

**价值**：结合人类的验证能力和机器的自动化能力，实现 100% 通过率的高效方案。

### 批次导出与自动重命名

**功能**：按 500/1000 条一批自动循环导出，下载完成后自动重命名并移动到指定目录。

**解决的问题**：手动导出需要反复点击、等待、重命名，极其繁琐。

**价值**：一键启动，全程自动，支持长时间无人值守导出（人机验证除外）。

### 中断续传机制

**功能**：记录导出进度，支持从任意记录编号重新开始，自动扫描已下载文件推断续传位置。

**解决的问题**：网络中断、浏览器崩溃或人机验证失败后，不必从头开始。

**价值**：最大程度保留已完成的工作，节省重复导出的时间和流量。

### Web 向导界面

**功能**：提供基于 Flask 的 Web UI，可视化配置参数、实时查看进度和日志。

**解决的问题**：命令行操作门槛高，状态不直观，新手容易出错。

**价值**：降低使用门槛，提供清晰的操作指引和实时反馈。

### 资源自动清理

**功能**：注册 `atexit` 和信号处理函数，确保浏览器和驱动进程在退出时被正确关闭。

**解决的问题**：Selenium 进程残留导致端口占用、内存泄漏。

**价值**：即使异常退出也能自动清理，避免系统资源浪费。

## 应用场景

- **文献计量分析**：批量导出特定领域全部文献的元数据，用于 CiteSpace、VOSviewer 等工具分析
- **系统综述 / Meta 分析**：导出完整检索结果及引用关系，构建文献引用网络
- **数据挖掘研究**：获取大规模文献数据集用于文本挖掘、主题建模等
- **课题组数据归档**：定期批量备份课题相关文献数据

## 效果展示

### 导出文件示例

导出完成后，文件按照统一格式命名并保存到指定目录：

```
全记录与引用_检索结果_1_500.txt
全记录与引用_检索结果_501_1000.txt
全记录与引用_检索结果_1001_1500.txt
...
```

### Web UI 界面

工具提供直观的 Web 向导界面，包含：

- **四步操作引导**：打开 Chrome → 人机验证 → 返回刷新 → 开始导出
- **实时进度条**：显示当前导出进度（已导出条数 / 总条数）
- **运行日志**：实时滚动显示导出状态和错误信息
- **智能扫描**：一键检测已下载进度，自动填充续传位置

<!-- TODO: 添加 Web UI 界面截图 -->

---

## 系统架构

```mermaid
flowchart TD
    subgraph 用户层
        UI[Web UI 浏览器]
    end

    subgraph 服务层["服务层 (Flask :5007)"]
        API[REST API]
        State[全局状态管理]
        Thread[导出后台线程]
    end

    subgraph 自动化层["自动化层 (Selenium)"]
        Driver[ChromeDriver]
        Chrome[Chrome 浏览器]
        AntiDetect[反检测配置]
    end

    subgraph 数据层
        WOS[WOS 网站]
        Downloads[下载目录]
        Exports[导出保存目录]
    end

    UI -->|HTTP 请求| API
    API --> State
    API --> Thread
    Thread --> Driver
    AntiDetect -.->|配置注入| Driver
    Driver --> Chrome
    Chrome -->|网页自动化操作| WOS
    WOS -->|下载文件| Downloads
    Downloads -->|重命名移动| Exports
```

**各层职责**：

| 层级 | 核心组件 | 职责 |
|------|---------|------|
| 用户层 | Web UI | 提供操作界面、实时反馈、参数配置 |
| 服务层 | Flask API + 后台线程 | 处理请求、管理状态、调度导出任务 |
| 自动化层 | Selenium + ChromeDriver | 执行网页操作、反检测配置 |
| 数据层 | WOS + 本地文件系统 | 数据源、文件存储 |

## 核心工作流程

```mermaid
flowchart TD
    A[启动 Web 向导] --> B[启动 Flask 服务器]
    B --> C[打开 Chrome 浏览器]
    C --> D[导航到 WOS 高级检索页]
    D --> E[用户手动新建标签页]
    E --> F[在新标签页完成人机验证]
    F --> G[返回 Selenium 标签页刷新]

    G --> H[读取检索结果总数]
    H --> I{计算批次}

    I --> J[循环: 每批次执行导出]
    J --> K[点击导出菜单]
    K --> L[选择 Plain Text File]
    L --> M[选择记录范围]
    M --> N[选择导出格式]
    N --> O[点击导出按钮]
    O --> P[等待下载完成]
    P --> Q[重命名并移动文件]
    Q --> R{是否还有下一批?}

    R -->|是| S{每 10 批左右}
    S --> T[提示用户手动完成人机验证]
    T --> J

    R -->|否| U[导出完成]

    J -->|异常| V[记录失败批次索引]
    V --> W[用户更新起始索引]
    W --> J
```

## 技术栈

| 层级 | 技术 | 用途 | 选型理由 |
|------|------|------|---------|
| 浏览器自动化 | Selenium WebDriver | 控制 Chrome 执行页面操作 | 成熟稳定、XPath/CSS 选择器支持完善、社区活跃 |
| 反检测 | Chrome DevTools Protocol (CDP) | 注入脚本隐藏自动化特征 | 底层协议，可精确控制浏览器行为 |
| Web 服务器 | Flask | 提供 Web 向导界面和 REST API | 轻量级、易部署、Python 生态标准选择 |
| 跨域支持 | Flask-CORS | 处理跨域请求 | 与 Flask 无缝集成、配置简单 |
| 前端界面 | 原生 HTML/CSS/JavaScript | 单页向导应用 | 零依赖、加载快、易于维护、无构建步骤 |
| 运行环境 | Python 3.8+ | 跨平台脚本执行 | Selenium 原生支持、生态丰富、语法简洁 |
| 浏览器 | Google Chrome + ChromeDriver | Selenium 驱动的浏览器实例 | 市场份额最高、ChromeDriver 官方维护 |

## 项目结构

```
wos-data-downloader-skill/
├── SKILL.md                          # Skill 元数据与完整使用文档
├── README.md                         # 项目说明文档
├── assets/
│   └── index.html                    # Web 向导界面（单页应用）
├── references/
│   └── wos_xpaths_and_config.md      # WOS 页面选择器与配置参考
├── scripts/
│   ├── wos_server.py                 # Flask Web 服务器（入口）
│   ├── wos_downloader.py             # 核心导出逻辑
│   ├── open_wos_browser.py           # 仅打开浏览器的辅助脚本
│   ├── download_chromedriver.py      # 自动下载匹配版本 ChromeDriver
│   ├── get_chrome_version.py         # 获取本机 Chrome 版本号
│   └── chromedriver.exe              # ChromeDriver 可执行文件
└── __pycache__/
```

| 文件 | 职责 |
|------|------|
| `wos_server.py` | Flask 后端，提供 REST API（状态查询、浏览器控制、导出管理、资源清理），管理全局状态和导出线程，注册 `atexit` 和信号处理器确保退出时清理残留 |
| `wos_downloader.py` | 核心模块，包含 `setup_driver()` 反检测配置、`export_batch()` 单批次导出、`download_loop()` 主循环（支持 `stop_flag` 中断） |
| `open_wos_browser.py` | 轻量辅助脚本，仅启动浏览器并导航到 WOS，不执行自动导出 |
| `download_chromedriver.py` | 通过 Chrome for Testing API 自动下载与本机 Chrome 版本匹配的 ChromeDriver |
| `get_chrome_version.py` | 通过 Windows API 读取 `chrome.exe` 的文件版本号 |
| `wos_xpaths_and_config.md` | 记录 WOS 页面元素的 XPath/CSS 选择器，页面改版时需同步更新 |

## 安装部署

### 环境要求

- **Python 3.8+**
- **Google Chrome** 浏览器
- **ChromeDriver**（需与 Chrome 主版本一致）
- **WOS 订阅权限**（通过机构网络或 VPN 访问）

### 安装步骤

```bash
# 1. 克隆项目
git clone <repository-url>
cd wos-data-downloader-skill

# 2. 安装 Python 依赖
pip install selenium flask flask-cors

# 3. 下载 ChromeDriver（方式一：使用内置脚本自动下载）
python scripts/download_chromedriver.py

# 3. 下载 ChromeDriver（方式二：手动下载）
#    访问 https://googlechromelabs.github.io/chrome-for-testing/
#    下载与 Chrome 主版本一致的 chromedriver，放入 scripts/ 目录或系统 PATH
```

### 验证安装

```bash
# 检查 Chrome 版本
python scripts/get_chrome_version.py

# 确认 chromedriver 可用
chromedriver --version
```

## 快速开始

```bash
python scripts/wos_server.py
```

打开浏览器访问 [http://localhost:5007](http://localhost:5007)，按向导步骤操作：

1. 点击「打开 Chrome」→ 浏览器自动启动并导航到 WOS
2. 手动新建标签页 → 完成人机验证 → 搜索目标文献
3. 返回脚本控制的标签页 → 刷新页面 → 确认显示检索结果
4. 点击「开始导出」→ 自动分批导出，实时查看进度
5. 导出完成或需要停止时，关闭页面或点击「关闭 Chrome」自动清理资源

## 使用说明

### 导出格式

| 格式 | 参数值 | 每批上限 | 适用场景 |
|------|--------|---------|---------|
| 全记录与引用参考文献 | `full_with_cited` | 500 条 | 需要引用关系的文献计量分析 |
| 全记录 | `full_record` | 1000 条 | 仅需元数据的快速导出 |

### 中断续传

导出过程中如遇中断：

1. 从日志中找到失败批次的起始编号（如 `导出 5001-5500 条数据时出错`）
2. 删除下载目录中残留的 `savedrecs.txt`
3. 在 Web UI 中更新「起始索引」为失败批次的起始编号，重新点击「开始导出」

### Web UI API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/status` | GET | 获取当前状态、进度、日志 |
| `/api/open_browser` | POST | 启动 Chrome 并打开 WOS |
| `/api/start_export` | POST | 开始批量导出（后台线程） |
| `/api/stop` | POST | 请求停止导出（每批次开头检查，当前批次完成后停止） |
| `/api/cleanup` | POST | 关闭 ChromeDriver 和 Chrome 浏览器，清理残留进程 |
| `/api/shutdown` | POST | 关闭服务器自身（先清理资源再终止进程） |
| `/api/scan_progress` | POST | 扫描保存目录，推断已下载进度并建议续传起始索引 |
| `/api/open_folder` | POST | 在文件管理器中打开保存目录 |

## 配置说明

### 反检测参数

`setup_driver()` 函数配置了以下反检测措施：

- 移除 `navigator.webdriver` 标志
- 禁用 Chrome 自动化开关 (`--disable-blink-features=AutomationControlled`)
- 伪造 User-Agent 为标准 Chrome 浏览器
- 通过 CDP 注入脚本覆盖 `navigator.languages`、`navigator.plugins` 等属性
- 设置 `detach=True` 保持浏览器窗口打开

### 页面选择器

WOS 页面的 XPath 选择器定义在 `wos_downloader.py` 的 `SELECTORS` 字典中。如 WOS 页面改版导致脚本失败，需同步更新：

- `scripts/wos_downloader.py` → `SELECTORS` 字典
- `references/wos_xpaths_and_config.md` → 选择器参考文档

## 性能与扩展性

- **单批次耗时**：约 30-60 秒（含随机延迟，降低被检测风险）
- **每 4000 条额外休息**：30-60 秒，进一步降低封禁概率
- **导出超时**：单批次最长等待 300 秒，超时自动报错
- **日志限制**：Web UI 最多保留 300 条日志，防止内存溢出

## 安全设计

- **不存储凭据**：工具本身不涉及 WOS 账号密码，依赖用户已登录的浏览器会话
- **人工验证协作**：CAPTCHA 由用户手动完成，不尝试自动化绕过验证码
- **随机延迟**：所有操作间加入随机等待，模拟人类行为模式
- **本地运行**：Flask 服务器仅监听 `127.0.0.1:5007`，不暴露到网络

## 资源清理机制

本工具通过三重保障确保关闭时不留残留进程（ChromeDriver、Chrome）：

| 触发场景 | 机制 | 实现 |
|----------|------|------|
| 关闭/刷新 Web 页面 | `beforeunload` 事件 | 浏览器发送 `navigator.sendBeacon('/api/cleanup')`，服务器调用 `driver.quit()` |
| 服务器进程退出 | `atexit` 注册 | Python 正常退出时自动调用 `cleanup_resources()` |
| Ctrl+C / kill 信号 | 信号处理器 | `signal.SIGINT` / `signal.SIGTERM` 触发清理后退出 |
| 手动点击「关闭 Chrome」 | API 调用 | 前端调用 `/api/cleanup`，立即关闭浏览器和驱动 |

## 项目亮点

1. **「双标签页」反检测策略**：通过让用户在独立标签页完成人机验证，巧妙规避了 Selenium 控制页面被 WOS 封锁的问题
2. **Web 向导界面**：直观的分步引导 UI，降低使用门槛，实时显示进度和日志
3. **完善的中断续传**：基于记录索引的断点恢复机制，万级文献导出不怕中断
4. **实时进度反馈**：Web UI 通过轮询实现进度条和日志的实时更新
5. **自动化 ChromeDriver 管理**：内置脚本自动匹配并下载正确版本的 ChromeDriver
6. **三重资源清理保障**：`beforeunload` + `atexit` + 信号处理器，关闭页面或服务器时自动清理 ChromeDriver 和 Chrome，杜绝端口和进程残留

## 参考资料

- [WOS 页面选择器与配置参考](references/wos_xpaths_and_config.md)
- [Chrome for Testing 下载](https://googlechromelabs.github.io/chrome-for-testing/)
- [Selenium 官方文档](https://www.selenium.dev/documentation/)

## 贡献指南

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/your-feature`)
3. 提交更改 (`git commit -m 'feat: add your feature'`)
4. 推送到远程 (`git push origin feature/your-feature`)
5. 创建 Pull Request

如遇 WOS 页面改版导致脚本失效，请优先更新 `references/wos_xpaths_and_config.md` 中的选择器文档。

## FAQ

**Q: 导出按钮点不了怎么办？**

A: 检查 XPath 是否已过时。打开浏览器开发者工具（F12），定位导出按钮元素，更新 `SELECTORS` 字典中的对应选择器。

**Q: 文件没有自动重命名？**

A: 确认下载目录和保存目录在同一磁盘（Windows `rename` 跨盘限制）。检查浏览器默认下载路径是否正确。

**Q: 导出过程中频繁弹出人机验证？**

A: 这是正常现象。WOS 约每 10 次导出会触发一次验证。保持浏览器窗口可见，出现验证时手动完成即可。

**Q: 支持哪些 WOS 数据库？**

A: 默认 URL 指向所有数据库的高级检索页 (`alldb/advanced-search`)。可在 Web UI 中配置特定数据库的检索结果页面。

**Q: 关闭页面后 Chrome 还在怎么办？**

A: 正常情况下关闭页面会自动清理。如果仍有残留，可以：(1) 重新打开 Web UI 点击「关闭 Chrome」按钮；(2) 在终端按 Ctrl+C 终止服务器，会自动清理；(3) 手动在任务管理器中结束 `chromedriver.exe` 和 `chrome.exe` 进程。

**Q: 停止按钮点了没反应？**

A: 「停止」按钮会在当前批次导出完成后生效（每批次开头检查停止标志）。如果当前批次正在等待下载（最长 300 秒），需等待该批次结束才会停止。

## License

本项目仅供合法学术研究使用。用户需遵守所在机构的 Web of Science 订阅条款和使用规范。

---

## 致谢

- [Selenium](https://www.selenium.dev/) — 浏览器自动化框架
- [Flask](https://flask.palletsprojects.com/) — Python Web 框架
- [Web of Science](https://www.webofscience.com/) — 学术文献数据库
- [Chrome for Testing](https://googlechromelabs.github.io/chrome-for-testing/) — ChromeDriver 下载

---

**最后更新**：2026-07-03
