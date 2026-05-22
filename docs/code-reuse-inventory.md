# 代码复用清单 — 账号智慧大脑

> 本文档列出虾小构(D:\xiaoying\xiaxiaogou)和岗哥助手(D:\软件开发\公众号自动化项目\wtaszx)两个项目中**所有可直接复用到账号智慧大脑**的代码。
> ⛔ **关键警告：虾小构的"数据库"是假的！**
> 虾小构的博主数据存储用的是 **JSON文件**（每个博主一个 `.json` 文件存在 `~/.xiaxiaogou/bloggers/` 目录下），不是真正的数据库。
> 这些 JSON 文件读写函数（`_read_blogger()`, `_write_blogger()`, `_list_all_bloggers()` 等）**绝对不能搬过来**！
> 新项目必须用 SeekDB 做真正的数据库，存储层代码必须从头写。
> 具体来说，以下函数只能参考业务逻辑，存储实现必须重写：
> - `bloggers.py` 中的 `_read_blogger()`, `_write_blogger()`, `_list_all_bloggers()` → 改为 SeekDB CRUD
> - `douyin.py` 中的 `_write_blogger_manifest()` 等文件操作 → 改为 SeekDB 写入
> - 所有 `Path.home() / ".xiaxiaogou" / ...` 路径 → 改为 SeekDB 数据库路径
>
> 工程师看到这份文档后，知道从哪搬、搬什么、改哪里，不用猜。

---

## 一、虾小构(D:\xiaoying\xiaxiaogou) — 后端 Python

### 1. 浏览器环境模块 `backend/browser_env/` (🟢 整体搬迁)

这是**最核心的复用模块**——反检测浏览器底座，所有采集都依赖它。

| 文件 | 源路径 | 行数 | 核心功能 | 复用方式 | 改造点 |
|------|--------|------|---------|---------|--------|
| `service.py` | `D:\xiaoying\xiaxiaogou\backend\browser_env\service.py` | 566 | 浏览器账号CRUD + 任务管理 + Cookie导出(Netscape格式) | 直接复制 | 路径 `.xiaxiaogou` → `.zhanghaodanao`；账号概念增加"用户账号"关联 |
| `cloak_adapter.py` | `D:\xiaoying\xiaxiaogou\backend\browser_env\cloak_adapter.py` | 724 | **核心！** CloakBrowser反检测浏览器 + 3个JS注入脚本(博主主页/视频详情/作品列表) + Playwright操作 | 直接复制 | 路径前缀；其余逻辑一字不改 |
| `executor.py` | `D:\xiaoying\xiaxiaogou\backend\browser_env\executor.py` | 220 | 任务执行器，9种浏览器动作分发(extract_profile/extract_video_sample等) | 直接复制 | 无需改造 |
| `platforms.py` | `D:\xiaoying\xiaxiaogou\backend\browser_env\platforms.py` | 59 | 5大平台配置(抖音/小红书/视频号/B站/快手) | 直接复制 | 无需改造 |
| `engines.py` | `D:\xiaoying\xiaxiaogou\backend\browser_env\engines.py` | 57 | 浏览器引擎注册 | 直接复制 | 无需改造 |
| `schemas.py` | `D:\xiaoying\xiaxiaogou\backend\browser_env\schemas.py` | 59 | Pydantic请求模型(BrowserActionRequest等) | 直接复制 | 无需改造 |
| `locks.py` | `D:\xiaoying\xiaxiaogou\backend\browser_env\locks.py` | 74 | 文件级账号锁(15分钟TTL)，防并发 | 直接复制 | 路径前缀 |
| `logs.py` | `D:\xiaoying\xiaxiaogou\backend\browser_env\logs.py` | 46 | JSONL追加式任务日志 | 直接复制 | 路径前缀 |
| `__init__.py` | `D:\xiaoying\xiaxiaogou\backend\browser_env\__init__.py` | — | 模块入口 | 直接复制 | 无需改造 |

**搬迁步骤**：
1. 整个 `browser_env/` 目录复制到新项目 `backend/browser_env/`
2. 全局搜索替换 `.xiaxiaogou` → `.zhanghaodanao`
3. 数据目录从 `data/` 改为 `data/accounts/{account_id}/`（账号隔离）

**关键依赖**：`cloakbrowser>=0.3.28`, `playwright`

---

### 2. 抖音博主采集 `backend/api/douyin.py` (🟡 大量复用+改造)

| 内容 | 说明 |
|------|------|
| 源路径 | `D:\xiaoying\xiaxiaogou\backend\api\douyin.py` |
| 行数 | 1752 |
| 核心功能 | 抖音博主信息采集 + 视频列表提取 + 视频下载 + AI技能包生成 + AI脚本生成 |

**可直接复用的函数/逻辑**：

| 函数/类 | 行号范围 | 功能 | 复用方式 |
|---------|---------|------|---------|
| `_extract_json()` | L82-93 | AI返回JSON提取 | 直接复制 |
| `_get_text_model_config()` | L96-118 | 获取文本模型配置 | 直接复制(依赖model_config.py) |
| `_chat()` | L121-159 | 通用AI聊天接口(httpx调用) | 直接复制 |
| `_ffmpeg_path()` / `_ffprobe_path()` | L162-175 | ffmpeg路径查找 | 直接复制 |
| `_ensure_media_dir()` / `_safe_path_part()` | L178-192 | 媒体目录管理 | 直接复制，改路径 |
| `_blogger_media_dir()` / `_video_media_dir()` | L195-205 | 博主/视频媒体路径 | 改造：路径加入account_id |
| `_write_blogger_manifest()` | L208-221 | 博主清单文件 | 直接复制 |
| `_run_ffmpeg()` / `_video_codec()` | L260-282 | ffmpeg操作 | 直接复制 |
| `_ensure_browser_preview()` | L285-313 | H264预览视频转换 | 直接复制 |
| `_browser_cookie_file()` / `_refresh_browser_cookies()` | L316-335 | Cookie文件管理 | 改造：路径加入account_id |
| `_browser_video_sample()` | L346-365 | 浏览器环境提取视频样本 | 直接复制 |
| `_download_direct_media()` | L387-409 | 直接下载视频 | 直接复制 |
| `_download_video_media()` | L412-551 | 视频下载主流程(httpx+yt-dlp) | 直接复制，改路径 |
| `_clean_line()` / `_metric_value()` / `_looks_like_metric()` | L657-672 | 数据清洗工具 | 直接复制 |
| `BloggerCreate` / `BloggerUpdate` | L554-568 | Pydantic模型 | 改造：增加account_id字段 |
| `VideoSampleCreate` | L576-589 | 视频样本模型 | 直接复制 |
| `GenerateSkillRequest` | L611-613 | 技能包生成请求 | 直接复制 |
| `GenerateScriptRequest` | L616-627 | 脚本生成请求 | 直接复制 |

**需要改造的核心部分**：
- ⛔ **博主数据存储**：从JSON文件改为SeekDB数据库（虾小构的JSON存储是假的，不能搬！）
- **路径结构**：`data/douyin_bloggers/` → `data/accounts/{account_id}/bloggers/`
- **Cookie路径**：`.xiaxiaogou/douyin_cookies.txt` → `.zhanghaodanao/accounts/{account_id}/cookies/douyin.txt`
- **视频数据字段**：增加筛选相关字段(用于按点赞数过滤)

**关键依赖**：`httpx>=0.27.0`, `yt-dlp>=2026.3.17`

---

### 3. 博主CRUD+技能包 `backend/api/bloggers.py` (🟡 大量复用+改造)

| 内容 | 说明 |
|------|------|
| 源路径 | `D:\xiaoying\xiaxiaogou\backend\api\bloggers.py` |
| 行数 | 914 |
| 核心功能 | 博主CRUD + 文章库CRUD + URL采集 + 批量导入 + 技能包CRUD + AI生成技能包 |

**可直接复用的函数/逻辑**：

| 函数/类 | 功能 | 复用方式 |
|---------|------|---------|
| `_clean_html()` | HTML清洗提取纯文本 | 直接复制 |
| `_extract_title()` | 多策略提取文章标题(7种策略) | 直接复制 |
| `StylePackCreate` / `StylePackUpdate` | 技能包Pydantic模型(含故事核13字段) | 直接复制 |
| `GenSkillRequest` | 技能包生成请求(5种模板类型) | 直接复制 |
| `CollectUrlRequest` | URL采集请求 | 直接复制 |
| `BatchImportRequest` | 批量导入请求 | 直接复制 |
| 博主CRUD(增删改查) | 基础CRUD逻辑 | 改造：存储从JSON文件改SeekDB |
| 文章CRUD | 增删改查 | 改造：存SeekDB |
| URL采集(collect_article) | httpx抓取+标题提取+正文提取 | 直接复制 |
| 批量导入(batch_import) | URL列表/文章文本批量导入 | 直接复制 |
| 技能包CRUD | 增删改查 | 改造：存SeekDB |

**故事核13字段（已对齐岗哥助手）**：
```
genre_tags, sub_directions, story_template, character_archetypes,
conflict_patterns, emotional_arc, resonance_triggers, keywords,
differentiator, genre_examples, viral_titles, sample_paragraphs,
creative_rules
```

**5种技能包模板**：
```
deep=深度版, quick=快速版, title=标题大师, story=故事核, evolve=进化版
```

**需要改造**：
- ⛔ 存储层：JSON文件 → SeekDB（虾小构的JSON存储是假的占位方案，必须用SeekDB从头重写！）
- 路径：增加account_id维度
- 技能包生成AI调用：集成DeepSeek(已和douyin.py的_chat()统一)

---

### 4. 模型配置 `backend/model_config.py` (🟢 直接复用)

| 内容 | 说明 |
|------|------|
| 源路径 | `D:\xiaoying\xiaxiaogou\backend\model_config.py` |
| 行数 | 272 |
| 核心功能 | 6类AI模型配置管理(text_llm/speech_to_text/vision_analyze/image_gen/voice_gen/video_gen) |

**包含的Provider**：
- text_llm: OpenAI, DeepSeek, 智谱AI, 月之暗面
- speech_to_text: OpenAI Whisper
- vision_analyze: OpenAI GPT-4o
- image_gen: OpenAI DALL-E, SiliconFlow
- voice_gen: SiliconFlow TTS, Fish Audio
- video_gen: SiliconFlow

**关键函数**：
- `load_config()`: 加载模型配置
- `get_model_config(category)`: 获取指定类别的模型配置
- `PROVIDERS`: 所有Provider定义

**复用方式**：直接复制，改造路径即可

---

### 5. 其他可复用后端代码

| 文件 | 源路径 | 行数 | 功能 | 复用方式 |
|------|--------|------|------|---------|
| `main.py` | `D:\xiaoying\xiaxiaogou\backend\main.py` | 57 | FastAPI入口+CORS配置 | 参考结构，重写 |
| `api/browser.py` | `D:\xiaoying\xiaxiaogou\backend\api\browser.py` | 168 | 浏览器环境API路由 | 直接复制 |
| `api/models.py` | `D:\xiaoying\xiaxiaogou\backend\api\models.py` | 87 | 模型管理API路由 | 直接复制 |
| `api/assets.py` | `D:\xiaoying\xiaxiaogou\backend\api\assets.py` | 400 | 素材库API(部分逻辑可参考) | 参考逻辑 |
| `requirements.txt` | `D:\xiaoying\xiaxiaogou\requirements.txt` | 10 | Python依赖 | 基础依赖直接复用 |

---

## 二、虾小构(D:\xiaoying\xiaxiaogou) — 前端 React/JSX

> 虾小构前端使用的是 MUI + React Flow + JSX，新项目改用 Tailwind + TSX。
> 前端代码**不能直接搬**，但**逻辑和交互流程可以直接参考**。

| 文件 | 源路径 | 行数 | 功能 | 复用方式 |
|------|--------|------|------|---------|
| `DouyinBloggerPage.jsx` | `D:\xiaoying\xiaxiaogou\src\pages\DouyinBloggerPage.jsx` | 大 | 抖音博主管理完整页面 | 参考逻辑+交互，用Tailwind重写UI |
| `BloggerDetailPage.jsx` | `D:\xiaoying\xiaxiaogou\src\pages\BloggerDetailPage.jsx` | 大 | 博主详情页 | 参考逻辑，用Tailwind重写 |
| `BloggersPage.jsx` | `D:\xiaoying\xiaxiaogou\src\pages\BloggersPage.jsx` | 中 | 博主列表页 | 参考逻辑 |
| `BrowserAccountsPage.jsx` | `D:\xiaoying\xiaxiaogou\src\pages\BrowserAccountsPage.jsx` | 中 | 浏览器账号管理页 | 参考逻辑 |
| `features/browser-env/api.js` | `D:\xiaoying\xiaxiaogou\src\features\browser-env\api.js` | 小 | 浏览器环境前端API | 参考接口定义 |
| `features/browser-env/BrowserAccountPicker.jsx` | `D:\xiaoying\xiaxiaogou\src\features\browser-env\BrowserAccountPicker.jsx` | 中 | 浏览器账号选择器 | 参考逻辑，用Tailwind重写 |
| `utils/api.js` | `D:\xiaoying\xiaxiaogou\src\utils\api.js` | 中 | 前端API工具函数 | 参考接口定义 |

---

## 三、岗哥助手(D:\软件开发\公众号自动化项目\wtaszx) — 前端 TSX + Tailwind

> 这个项目的前端**可以直接参考UI风格和组件结构**，因为技术栈一致(Tauri2 + React + Tailwind + TSX)。

### 可直接复用的前端代码

| 文件 | 源路径 | 行数 | 功能 | 复用方式 |
|------|--------|------|------|---------|
| `AppLayout.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\components\AppLayout.tsx` | 283 | **侧边栏+布局** — 完整的左侧导航+主内容区 | 🟢 直接复制改造：导航项改成账号智慧大脑的菜单 |
| `WriteContent.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\components\shared\WriteContent.tsx` | 1010 | **AI写文案组件** — 模型选择+风格+平台+字数+生成 | 🟡 改造：增加技能包注入功能 |
| `DeflavorContent.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\components\shared\DeflavorContent.tsx` | 471 | **AI除味组件** — AI味评分+改写 | 🟢 直接复制 |
| `ViolationContent.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\components\shared\ViolationContent.tsx` | 516 | 违规检测组件 | 🟢 直接复制(P1需求) |
| `LayoutContent.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\components\shared\LayoutContent.tsx` | 600 | 排版预览组件 | 参考逻辑 |
| `MaterialModal.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\components\shared\MaterialModal.tsx` | 中 | 素材库弹窗 | 参考逻辑 |
| `PromptTemplateModal.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\components\shared\PromptTemplateModal.tsx` | 481 | 提示词模板弹窗 | 🟢 直接复制 |
| `InspirationPanel.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\components\InspirationPanel.tsx` | 705 | 灵感面板 | 参考逻辑 |
| `BloggerDetailPage.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\pages\BloggerDetailPage.tsx` | 1616 | 博主详情页(含故事核13字段编辑) | 🟡 改造：增加视频Tab+采集功能 |
| `BloggersPage.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\pages\BloggersPage.tsx` | 446 | 博主列表页 | 🟡 改造：增加抖音采集入口 |
| `BloggerWorkflowPage.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\pages\BloggerWorkflowPage.tsx` | 2350 | 博主员工工作流 | 参考逻辑 |
| `ModelsPage.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\pages\ModelsPage.tsx` | 603 | 模型配置页 | 🟢 直接复制 |
| `MaterialsPage.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\pages\MaterialsPage.tsx` | 801 | 素材管理页 | 参考逻辑 |
| `AccountsPage.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\pages\AccountsPage.tsx` | 226 | 发布账号页 | 参考逻辑 |
| `SettingsPage.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\pages\SettingsPage.tsx` | 中 | 设置页 | 🟢 直接复制 |

### 可复用的前端模块/工具

| 文件 | 源路径 | 行数 | 功能 | 复用方式 |
|------|--------|------|------|---------|
| `tauri-ipc.ts` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\lib\tauri-ipc.ts` | 2347 | **Tauri IPC调用层** — 所有后端接口的前端封装 | 🟡 改造：增加账号智慧大脑的API |
| `utils.ts` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\lib\utils.ts` | 小 | cn()等工具函数 | 🟢 直接复制 |
| `markdown.ts` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\lib\markdown.ts` | 1250 | Markdown渲染 | 🟢 直接复制 |
| `useWorkflowRunner.ts` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\hooks\useWorkflowRunner.ts` | 817 | 工作流运行Hook | 参考逻辑 |
| `blocks/` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\blocks\` | — | 工作流积木块(collect/write/deflavor/layout/violation/image/publish) | 🟡 改造：适配账号智慧大脑流程 |
| `adapters/` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\adapters\` | — | 平台适配器(微信公众号) | 参考结构，未来适配抖音 |
| `workflow/engine.ts` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\workflow\engine.ts` | 371 | 工作流引擎 | 参考逻辑 |
| `AuthContext.tsx` | `D:\软件开发\公众号自动化项目\wtaszx\desktop-ui\src\contexts\AuthContext.tsx` | 中 | 认证上下文 | 参考逻辑(账号智慧大脑可能不需要云端登录) |

### UI风格参考

岗哥助手的Tailwind风格是新项目的UI标杆：

- **深色主题**：背景 `bg-gray-50`，侧边栏 `bg-white`，新项目改深色 → `#0F1117`底 + `#1A1D27`卡片
- **圆角+阴影**：`rounded-lg`, `shadow-sm`
- **图标**：`lucide-react` 图标库
- **Toast**：`sonner` 通知库
- **路由**：`react-router-dom` v7
- **样式工具**：`clsx` + `tailwind-merge` 的 `cn()` 函数
- **Tailwind v4**：`@tailwindcss/postcss` + `tailwindcss ^4.1.0`

---

## 四、岗哥助手 — 后端 Tauri IPC

> 岗哥助手的后端是 Tauri 的 Rust 侧，通过 IPC 调用云端API。
> 账号智慧大脑改用 FastAPI 本地后端，所以 Rust 侧只参考结构。

| 可参考内容 | 说明 |
|-----------|------|
| `src-tauri/` 目录结构 | Tauri 2 项目结构参考 |
| IPC 命令定义 | Rust 侧 IPC 函数命名和参数 |
| 权限配置 | Tauri 权限配置 |

### 🔑 技能包生成核心逻辑（CRITICAL — 必须参考）

> ⚠️ **这是最关键的参考代码！** 新项目的技能包生成必须按这个逻辑来写。

岗哥助手的技能包生成函数位于 `src-tauri/src/crud_api.rs` 的 `blogger_generate_skill` 函数（第2919-3174行）：

**核心数据流**：
```
1. 查询博主所有文章（最多50篇，ORDER BY created_at DESC LIMIT 50）
2. 每篇文章取 content 字段（完整文案），截取前3000字符
3. 拼接格式：【文章N：标题】\n内容
4. 选择5种提示词模板之一（basic/deep/title/story/evolve）
5. 拼接最终prompt：模板 + {{BLOGGER_NAME}} + {{ARTICLE_COUNT}} + {{ALL_ARTICLES}}
6. 调用 DeepSeek API（temperature=0.3, max_tokens=16384, timeout=600s）
7. 解析AI返回的JSON（extract_json_from_response + repair_json_from_ai）
8. 返回结果给前端（不直接存库），用户确认后才存入 style_packs 表
```

> ⚠️ **步骤2的截取3000字符在本项目中要改！**
> 岗哥助手截3000字符是受限于当时模型上下文长度。账号智慧大脑改为**全文提取不截断**，因为DeepSeek-V3支持64K-128K上下文，20个短视频文案完全放得下。只有超长视频（>8000字）才截取前3000+结尾1000字符。

**5种提示词模板**（第2648-2913行）：
- `basic` — 标准提炼，文风+故事核兼顾
- `deep` — 字词级别深度剖析，每个用词习惯都标注
- `title` — 标题分析拉满，分析数字/情绪词/悬念结构
- `story` — 故事结构深度提炼
- `evolve` — 最完整版本，含 `sample_paragraphs`（原文样本段落）+ `creative_rules`（三层创作规则）

**账号智慧大脑的改进**：
- ❌ 岗哥助手取全部50篇不筛选 → ✅ 取筛选后点赞最高的20个精品视频
- ❌ 岗哥助手截取3000字符 → ✅ **全文提取不截断**（DeepSeek长上下文够用，不丢失信息）
- ❌ 岗哥助手没有视频转文字 → ✅ 抖音视频需要先语音转文字得到完整文案
- ❌ 岗哥助手的 `is_used_for_extraction` 字段闲置 → ✅ 新项目可用它标记哪些文章参与技能包生成
- ❌ 岗哥助手的 `snippet` 字段闲置 → ✅ 新项目可用于存储碎片/摘要

**⚠️ 关键区别：技能包用完整文案生成，不是碎片！**
- `Article.content`（完整文案）→ 生成技能包（喂给AI提炼风格）
- `Fragment`（碎片）→ 智慧大脑搜索 + 创作台注入（不参与技能包生成）

---

## 五、依赖包复用清单

### Python 后端 (requirements.txt)

从虾小构直接继承的基础依赖：

```
fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.5.0
httpx>=0.27.0
yt-dlp>=2026.3.17
cloakbrowser>=0.3.28
python-multipart>=0.0.6
watchfiles>=0.21.0
```

新增依赖（账号智慧大脑特有）：

```
seekdb           # AI原生混合数据库
contextgem       # AI文档拆解
jieba            # 中文分词(词共现分析)
networkx         # 图计算(词共现关系)
openai           # DeepSeek API兼容调用
```

### 前端 (package.json)

从岗哥助手直接继承：

```json
{
  "dependencies": {
    "@tailwindcss/postcss": "^4.2.2",
    "@tauri-apps/api": "^2",
    "@tauri-apps/plugin-dialog": "^2.7.0",
    "@tauri-apps/plugin-notification": "^2",
    "clsx": "^2.1.1",
    "lucide-react": "^0.503.0",
    "react": "^19.1.0",
    "react-dom": "^19.1.0",
    "react-router-dom": "^7.5.0",
    "sonner": "^2.0.7",
    "tailwind-merge": "^3.2.0"
  },
  "devDependencies": {
    "@tauri-apps/cli": "^2.10.1",
    "@types/react": "^19.1.0",
    "@types/react-dom": "^19.1.0",
    "@vitejs/plugin-react": "^4.4.0",
    "autoprefixer": "^10.4.21",
    "postcss": "^8.5.3",
    "tailwindcss": "^4.1.0",
    "typescript": "^5.8.0",
    "vite": "^6.3.0"
  }
}
```

---

## 六、搬迁优先级和行动指南

### 第一优先级：整目录搬迁（改动最小）

1. **`browser_env/`** — 8个文件整体复制，全局替换 `.xiaxiaogou` → `.zhanghaodanao`
2. **`model_config.py`** — 直接复制，改路径
3. **`api/browser.py`** — 直接复制
4. **`api/models.py`** — 直接复制

### 第二优先级：函数级复用（需适配存储层）

5. **`douyin.py` 的采集逻辑** — 复制核心函数，存储改SeekDB
6. **`bloggers.py` 的CRUD逻辑** — 复制业务逻辑，存储改SeekDB
7. **技能包生成逻辑** — 复制AI调用+模板逻辑

### 第三优先级：前端组件级复用（需改UI风格）

8. **`AppLayout.tsx`** — 复制布局结构，改导航项
9. **`WriteContent.tsx`** — 复制写文案逻辑，加技能包注入
10. **`DeflavorContent.tsx`** — 直接复制
11. **`BloggerDetailPage.tsx`** — 参考故事核13字段编辑，改造加视频Tab

### 改造汇总表

| 改造类型 | 涉及范围 | 具体操作 |
|---------|---------|---------|
| 路径替换 | browser_env/, douyin.py, bloggers.py | `.xiaxiaogou` → `.zhanghaodanao` |
| 存储层改造 | bloggers.py, douyin.py | ⛔ JSON文件存储(假的！) → SeekDB数据库(从头重写) |
| 账号隔离 | 所有涉及数据路径的模块 | 路径加入 `accounts/{account_id}/` 层级 |
| 前端UI | 虾小构前端全部 | MUI → Tailwind 重写 |
| API层 | 虾小构前端utils/api.js | 改为直接调FastAPI（不走Tauri IPC） |
| AI模型 | douyin.py, bloggers.py | 统一用DeepSeek API |

---

## 七、关键路径对照表

| 虾小构原路径 | 账号智慧大脑新路径 | 说明 |
|-------------|------------------|------|
| `~/.xiaxiaogou/bloggers/` | `~/.zhanghaodanao/accounts/{aid}/bloggers/` | 博主数据 |
| `~/.xiaxiaogou/douyin_cookies.txt` | `~/.zhanghaodanao/accounts/{aid}/cookies/douyin.txt` | Cookie |
| `~/.xiaxiaogou/browser_cookies/` | `~/.zhanghaodanao/accounts/{aid}/browser_cookies/` | 浏览器Cookie |
| `data/douyin_bloggers/` | `data/accounts/{aid}/bloggers/` | 博主JSON |
| `data/douyin_media/` | `data/accounts/{aid}/media/` | 视频媒体 |
| `data/accounts/` (虾小构的浏览器账号) | `data/browser_accounts/` | 浏览器账号(全局共享) |

---

*文档生成时间：2026-05-21*
*适用项目：账号智慧大脑 v1.0*
