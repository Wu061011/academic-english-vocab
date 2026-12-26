# 给排水学术英语 · 背单词

把 `Acadamic english lessons.pdf` 的 366 页课件蒸馏成一套可在 iPhone 上使用的背单词 PWA。

## 在线使用（iPhone / Mac）

**https://wu061011.github.io/academic-english-vocab/**

- iPhone Safari 打开 → 点底部「分享」→「添加到主屏幕」，之后可以像 App 一样全屏打开，离线也能用。
- 首页「开始全部复习」会一次排入 **全部 477 张**，不设每日上限；中途退出会保存位置，回来点“继续上次复习”。
- 学习进度只保存在当前 iPhone 的 Safari 本地，不跨设备同步。

## 期末模拟卷与答案

- 线上入口：**https://wu061011.github.io/academic-english-vocab/exam/**
- 内容：
  - `期末模拟卷（100 分）`：严格按 7 大题型（词汇配对 20 / 阅读 20 / 语法 15 / 英译汉 10 / 摘要结构 10 / 简答 16 / 图表 9）
  - `答案与解析`：客观题答案 + 主观题得分点 + 阅读证据
  - `考前速记`：3 页卷型策略 + 25 道简答一句话答案 + 摘要模板 + 语法/翻译高频点
  - `Short Answer Questions 答案`：原始 work sheet 25 题英文参考答案与中文得分点
  - `Abstract Reading 答案`：Abstract 1/2 判断 + 填空答案与原文证据，Abstract 3 五句摘要范文
  - `期末复习资料 · 蒸馏速记`：2 页，20 个翻译必会词 + 20 个学术改写规则（hedging / 连接词 / 被动 / 引用）
- App 首页底部已有「100 分期末模拟卷」入口，`exam/` 下共 6 份 PDF。

## 词库规模

- **477 张词卡**
  - **205 个核心词**：来自 105 张 `New Words and Expressions` 课件（100 张双词 + 5 张单词），保留词性、中英文释义、英文例句、中文翻译与 PDF 页码
  - **248 个术语**：来自标准体系、水质指标、水处理工艺、污泥处理、科研写作等课件表格与术语页
  - **24 条短语 / 学术句式**：对比词、顺序标记、数据描述、模糊限制语、摘要与引用表达
- 覆盖第 1–7 章、20 个小节；每张卡都带 `PDF 页码 + 小节` 来源

## 功能

- **卡片学习**：考前模式不设每日上限；首页「开始全部复习」会把全部 477 张按课程顺序一次排好 → 点击翻面 → 中文释义、英文定义、双语例句 → 四档评分（不认识 / 模糊 / 认识 / 熟悉）
- **续做与复习间隔**：退出自动保存当前轮次位置，首页可继续；四档评分仍会计算 10 分钟 / 1 天 / 3 天等间隔作参考，但不再限制每天学多少张
- **选择测验**：英→中 / 中→英 四选一，10 题一轮，即时判分与解析，答错自动进入错词本
- **拼写训练**：听英文发音（iOS 语音）+ 看中文/英文定义写英文；支持逐字母提示、逐字母核对（绿色=拼对）、查看答案；词卡背面与词卡详情都能直接打开“拼写这张”单卡练习，并统计拼写正确率
- **词库检索**：按英文、中文、例句搜索；按核心词 / 术语 / 短语与章节筛选；可只练当前筛选结果
- **错词本与收藏**：动态错词本、星标收藏、一键复习
- **学习统计**：已学、已掌握、错词、收藏、拼写正确率、章节进度、词卡构成、朗读开关、重置进度
- **PWA / iPhone**：可添加到主屏幕；HTTPS 或 localhost 下支持 Service Worker 离线打开；支持 iOS 英文语音朗读
- **本地 / 局域网**：自带 `server.py`，双击 `.command` 即可在 iPhone 扫码打开

## 快速开始

### Mac 上使用

双击 `启动背单词.command`，会自动启动本地服务器并打开浏览器。

### iPhone 使用（同一 Wi‑Fi）

1. 双击 `手机访问.command`。
2. Mac 上会打开一个二维码页面。
3. 用 iPhone 相机扫码 → Safari 打开。
4. 点 Safari 底部「分享」→「添加到主屏幕」。

关闭终端窗口即停止本机服务。若 macOS 弹出防火墙提示，请选择「允许」。

### 直接打开文件

也可以直接双击 `index.html`；但 PWA 离线缓存与添加到主屏幕需要 HTTP(S) 地址。

## 目录

```
academic-english-vocab/
├── index.html / app.js / styles.css
├── manifest.webmanifest / sw.js
├── data/
│   ├── vocab.js              # 应用直接加载的词库
│   ├── vocab.json            # 同一份数据的 JSON
│   ├── nw_entries.json       # 205 个核心词解析结果
│   ├── extra_entries.json    # 248 术语 + 24 短语
│   └── raw_pages.json        # 366 页原始文本
├── assets/icons/             # iOS / PWA 图标
├── exam/                     # 期末模拟卷入口 + 5 份 PDF（卷/答案解析/速记/两份 work sheet 答案）
├── tools/                    # 提取、清洗、生成、图标、测试脚本
├── previews/                 # 手机尺寸界面截图
├── server.py                 # 局域网服务器 + 二维码页
├── 启动背单词.command
├── 手机访问.command
├── README.md
└── 制作方法.md
```

## 验证

```bash
node --check app.js
node --check sw.js
node --check data/vocab.js
python3 -m py_compile server.py
bash -n *.command
python3 tools/test_app.py
```

`tools/test_app.py` 使用 Playwright 在 390×844 的 iPhone 尺寸下验证：首页、卡片翻面与评分、继续上次、词库搜索、词卡详情、单卡拼写弹层（含逐字母核对）、10 题测验、错词本、拼写挑战、拼写统计、统计设置、477 行词库、Service Worker 离线重载。

## 隐私

全部词库与学习进度只保存在当前设备的浏览器里，不上传服务器，不需要账号。

## 发布状态

- GitHub 仓库：`Wu061011/academic-english-vocab`（public）
- GitHub Pages：已发布并验证 HTTPS 可访问
- 线上地址：`https://wu061011.github.io/academic-english-vocab/`
- 线上验证：首页/脚本/样式/词库/图标均 200；考前模式队列 = 477；Service Worker v2 离线重载成功；无 console error。
