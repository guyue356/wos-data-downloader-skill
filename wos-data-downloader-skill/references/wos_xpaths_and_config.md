# WOS 页面选择器与配置参考

> 本文件记录当前 WOS 新版页面使用的元素定位方式。当页面改版导致脚本失败时，应首先更新本文件中的 XPath/CSS 选择器，并同步修改 `scripts/wos_downloader.py` 中的 `SELECTORS` 字典。

## 页面元素选择器

| 名称 | 选择器 | 说明 |
|------|--------|------|
| 导出菜单按钮 | `//*[@id="export-trigger-btn"]/span[2]/span` | 检索结果页顶部的 Export |
| 原文本文件选项 | `//*[@id="exportToFieldTaggedButton"]` | Plain Text File |
| Records from 单选 | `//*[@id="radio3"]/div/label` | 自定义范围 |
| 开始条数输入框 | `//*[@name="markFrom"]` | 输入起始记录编号 |
| 结束条数输入框 | `//*[@name="markTo"]` | 输入结束记录编号 |
| 格式下拉框 | `//*[@id="primary-content"]/div/div[2]/app-input-route[1]/app-export-overlay/div/div[3]/div[2]/app-export-out-details/div/div[2]/form/div/div[1]/wos-select/button/span[1]` | 选择导出内容类型 |
| 全记录选项 | `//*[@id="global-select"]/div/div/div[3]/span[1]` | Full Record |
| 全记录与引用参考文献 | `//*[@id="global-select"]/div/div/div[4]/span[1]` | Full Record and Cited References |
| 导出按钮 | `//*[@id="exportButton"]` | 点击后开始导出 |
| 检索结果总数 | `div[data-ta-search-info-count]` | 页面上的结果计数元素 |

## 导出格式与批次限制

| 格式 | 脚本参数 | 每批最大条数 | 导出文件名前缀 |
|------|----------|-------------|----------------|
| 全记录与引用的参考文献 | `full_with_cited` | 500 | `全记录与引用_` |
| 全记录 | `full_record` | 1000 | `全记录_` |

## 环境配置

### 1. Chrome 浏览器

- 下载地址：https://www.google.cn/chrome/
- 查看版本：Chrome 右上角菜单 → 帮助 → 关于 Google Chrome

### 2. ChromeDriver

- 下载地址：https://googlechromelabs.github.io/chrome-for-testing/
- 必须选择**与 Chrome 主版本一致**的驱动
- 可选：将 `chromedriver.exe` 放入系统 PATH，或在运行脚本时通过 `--chromedriver` 指定

### 3. Python 依赖

```bash
pip install selenium
```

测试环境：Python 3.8+ 均兼容。

## 反爬与人工干预要点

1. **不要直接过人机验证**：在脚本控制的第一个标签页中完成人机验证，会大概率被识别并关闭数据库。
2. **手动新建标签页绕过**：
   - 保持脚本打开的标签页不动
   - 手动新建一个标签页，访问同样的 WOS 链接
   - 在新标签页中完成人机验证并进入数据库
   - 回到脚本标签页刷新/进入目标页面，即可绕过
3. **导出 10 次左右可能再次触发人机验证**：脚本不会自动处理，需要用户观察并手动完成。
4. **中断续传**：记录失败时的 `start` 值，删除 `downloads_path` 下的 `savedrecs.txt` 后，重新运行并设置 `--start` 参数。

## 常见问题

| 现象 | 可能原因 | 解决方案 |
|------|---------|----------|
| 导出按钮未出现 | 页面未加载完全或 XPath 已变 | 增加等待时间，或更新 XPath |
| 文件未重命名 | `savedrecs.txt` 未出现在下载目录 | 检查浏览器默认下载路径，确认是否在同一磁盘 |
| 提示权限错误 | 文件被其他程序占用 | 关闭打开的旧 `savedrecs.txt` 或下载窗口 |
| 总数读取失败 | 当前页面不是检索结果页 | 确认已完成人机验证并处于结果列表页 |
| 浏览器被识别 | 反检测参数失效 | 更新 Chrome 版本，检查 `chromedriver` 是否匹配 |

## 版本记录

- v1.0.0 (2026-07-02): 初始版本，适配 WOS 新版页面结构。
