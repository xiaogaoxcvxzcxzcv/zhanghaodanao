# 账号智慧大脑 — 系统架构设计 + 任务分解

> 版本：v1.1 | 日期：2026-05-22 | 架构师：高见远（Gao）
> 项目名：zhanghaodanao | 技术栈：Tauri 2 + React 19 + Tailwind CSS v4 + FastAPI + SeekDB

---

## 一、实现方案 + 框架选型

### 1.1 核心技术挑战

| # | 挑战 | 解决方案 |
|---|------|---------|
| C1 | **账号隔离**：每个用户账号独立SeekDB实例，切换账号时数据零串号 | 全局数据库存账号元信息，每个账号一个SeekDB实例（`data/accounts/{aid}/brain.db`），通过 `SeekDBClient` 管理连接池，按 account_id 路由 |
| C2 | **采集反检测**：抖音反爬严格，需要反检测浏览器 | 整体搬迁虾小构 `browser_env/` 模块（CloakBrowser + Playwright + JS注入），8个文件直接复制 |
| C3 | **AI调用限流**：批量拆解视频时DeepSeek API并发限制 | 请求间加300ms间隔，超时30秒重试1次，失败标记跳过，进度追踪 |
| C4 | **碎片向量化+语义检索**：碎片需要向量索引才能语义搜索 | SeekDB内置向量索引，碎片入库时自动embedding，支持混合搜索（向量+全文+结构化） |
| C5 | **词共现分析**：jieba分词+滑动窗口建立词共现关系图 | 自建引擎：jieba分词 → 滑动窗口（窗口大小5）→ 共现计数 → 强度计算 → 存入SeekDB |
| C6 | **Tauri+FastAPI通信**：前端需要与本地FastAPI后端交互 | Tauri前端通过HTTP调用本地FastAPI（localhost:18082），不走Tauri IPC命令（简化架构） |

### 1.2 框架选型

| 层 | 技术 | 版本 | 选型理由 |
|----|------|------|---------|
| 桌面壳 | **Tauri** | 2.10.x | 比Electron轻3倍，Rust底层安全，岗哥助手已验证 |
| 前端框架 | **React** | 19.1.x | 生态最成熟，岗哥助手已验证 |
| 构建工具 | **Vite** | 6.3.x | 极速HMR，Tauri官方推荐 |
| UI样式 | **Tailwind CSS** | 4.1.x | 原子化CSS，浅色主题+语义着色，对齐岗哥助手wtaszx风格 |
| 后端框架 | **FastAPI** | 0.115+ | Python AI生态，虾小构+岗哥助手双验证 |
| 知识引擎 | **SeekDB (pyseekdb)** | latest | AI原生混合数据库，每账号独立实例 |
| 文档拆解 | **ContextGem** | latest | 声明式定义提取目标，自动生成prompt |
| 中文分词 | **jieba** | 0.42.1 | 最成熟的中文分词库 |
| AI模型 | **DeepSeek V4 API** | V4-Pro/V4-Flash | 1M上下文，384K最大输出，OpenAI兼容格式，已有密钥。默认V4-Pro（价格极低效果最好），V4-Flash作设置备选 |
| HTTP客户端 | **httpx** | 0.27+ | 异步支持，虾小构已用 |
| 图标 | **lucide-react** | 0.503+ | 轻量、风格统一，岗哥助手已用 |
| Toast通知 | **sonner** | 2.0+ | 美观简洁，岗哥助手已用 |
| 路由 | **react-router-dom** | 7.5+ | 标准选择，岗哥助手已用 |

### 1.3 架构模式

```
┌─────────────────────────────────────────────────────────┐
│  Tauri 2 桌面壳（Rust）                                   │
│  ┌─────────────────────────────────────────────────────┐│
│  │  React 19 前端（Vite 6 + Tailwind v4）              ││
│  │  架构模式：路由驱动 + 组件化                            ││
│  │  状态管理：React Context + useState（轻量级）          ││
│  │  数据获取：fetch API → localhost:18082                ││
│  └─────────────────────────────────────────────────────┘│
│                         ↕ HTTP (localhost:18082)         │
│  ┌─────────────────────────────────────────────────────┐│
│  │  FastAPI 后端（Python）                                ││
│  │  架构模式：分层架构（API层 → 引擎层 → 数据层）          ││
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌──────────┐  ││
│  │  │采集引擎  │ │拆解引擎  │ │生成引擎  │ │关联引擎   │  ││
│  │  └─────────┘ └─────────┘ └─────────┘ └──────────┘  ││
│  └─────────────────────────────────────────────────────┘│
│                         ↕ pyseekdb                       │
│  ┌─────────────────────────────────────────────────────┐│
│  │  SeekDB 知识引擎（每账号独立实例）                       ││
│  │  结构化表 + 向量索引 + 全文索引 + 共现关系表             ││
│  └─────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────┘
```

**关键设计决策**：
- 前端不通过Tauri IPC调用后端，直接HTTP到localhost:18082（简化架构，避免双语言维护）
- Tauri壳只负责窗口管理+文件系统访问+桌面通知
- 每个账号一个SeekDB实例，通过 `SeekDBClientManager` 统一管理连接

---

## 二、文件列表及相对路径

### 2.1 Tauri 桌面壳

```
src-tauri/
├── Cargo.toml                           # Rust依赖声明
├── tauri.conf.json                      # Tauri配置（窗口、安全、打包）
├── build.rs                             # Tauri构建脚本
├── icons/                               # 应用图标
│   ├── icon.png
│   ├── 32x32.png
│   ├── 128x128.png
│   ├── 128x128@2x.png
│   ├── icon.icns
│   └── icon.ico
└── src/
    ├── main.rs                          # 入口：Windows子系统设置
    └── lib.rs                           # Tauri应用初始化+插件注册
```

### 2.2 React 前端

```
frontend/
├── package.json                         # 前端依赖声明
├── vite.config.ts                       # Vite配置（端口5173、路径别名）
├── tsconfig.json                        # TypeScript配置
├── tsconfig.node.json                   # Node环境TS配置
├── postcss.config.js                    # PostCSS配置（Tailwind v4）
├── index.html                           # HTML入口
└── src/
    ├── main.tsx                         # React入口，挂载根组件
    ├── App.tsx                          # 根组件，路由定义
    ├── index.css                        # 全局样式 + Tailwind指令 + 浅色主题CSS变量
    ├── vite-env.d.ts                    # Vite类型声明
    │
    ├── types/                           # TypeScript类型定义
    │   ├── account.ts                   # 账号相关类型（Account, Platform）
    │   ├── blogger.ts                   # 博主相关类型（Blogger, BloggerCreate）
    │   ├── article.ts                   # 文章/视频类型（Article, ArticleFilter）
    │   ├── fragment.ts                  # 碎片类型（Fragment, FragmentType枚举）
    │   ├── skillpack.ts                 # 技能包类型（SkillPack, TemplateType枚举, 故事核13字段）
    │   ├── knowledge.ts                 # 知识引擎类型（WordNode, CoOccurrence, SearchResult）
    │   └── api.ts                       # API通用类型（ApiResponse, PaginatedResponse, ErrorResponse）
    │
    ├── lib/                             # 工具库
    │   ├── api.ts                       # ⭐ API客户端封装（fetch封装、错误处理、baseURL配置） 参考自: 岗哥助手tauri-ipc.ts，改造点: 改为fetch调FastAPI
    │   ├── utils.ts                     # cn()等工具函数 🟢 复制自: 岗哥助手utils.ts
    │   └── constants.ts                 # 常量定义（API_BASE_URL、碎片类型标签、语义配色方案）
    │
    ├── hooks/                           # 自定义Hooks
    │   ├── useAccounts.ts              # 账号列表CRUD Hook
    │   ├── useBloggers.ts              # 博主列表CRUD Hook
    │   ├── useArticles.ts              # 文章列表+筛选 Hook
    │   ├── useFragments.ts             # 碎片查询 Hook
    │   ├── useSkillPacks.ts            # 技能包CRUD Hook
    │   ├── useCreation.ts             # 创作台生成 Hook
    │   └── useKnowledge.ts            # 知识引擎搜索 Hook
    │
    ├── pages/                           # 页面组件
    │   ├── HomePage.tsx                 # 首页：账号列表（创建/选择账号）
    │   ├── AccountPage.tsx             # 账号内主页（左侧Tab导航框架）
    │   ├── BloggerPage.tsx             # AI员工列表页 🟡 参考自: 岗哥助手BloggersPage.tsx，改造点: 增加抖音采集入口
    │   ├── BloggerDetailPage.tsx       # 博主详情页（视频/技能包/碎片三Tab）🟡 参考自: 岗哥助手BloggerDetailPage.tsx，改造点: 增加视频Tab+采集功能
    │   ├── BrainPage.tsx               # 智慧大脑页（搜索+图谱+碎片结果）
    │   ├── CreatePage.tsx              # 创作台页 🟡 参考自: 岗哥助手WriteContent.tsx，改造点: 增加技能包注入
    │   └── SettingsPage.tsx            # 设置页 🟢 复制自: 岗哥助手SettingsPage.tsx
    │
    └── components/                       # 通用组件
        ├── layout/
        │   ├── AppLayout.tsx            # 应用整体布局 🟢 复制自: 岗哥助手AppLayout.tsx，改造点: 导航项改成账号智慧大脑菜单
        │   ├── Sidebar.tsx              # 左侧Tab导航组件
        │   └── TopBar.tsx               # 顶部导航栏
        │
        ├── account/
        │   ├── AccountCard.tsx          # 账号卡片（平台图标+名称+数据统计）
        │   └── CreateAccountDialog.tsx  # 创建账号弹窗
        │
        ├── blogger/
        │   ├── BloggerCard.tsx          # AI员工卡片（博主信息+技能包状态+碎片数）
        │   ├── AddBloggerDialog.tsx     # 添加对标博主弹窗（3种采集方式+筛选规则）
        │   └── CollectProgressDialog.tsx # 采集进度弹窗
        │
        ├── article/
        │   ├── VideoCard.tsx            # 视频卡片（缩略图+标题+点赞+拆解状态）
        │   ├── VideoFilter.tsx           # 视频筛选栏（全部/已拆解/被过滤/爆款）
        │   └── ArticleList.tsx          # 视频列表组件
        │
        ├── skillpack/
        │   ├── SkillPackCard.tsx         # 技能包卡片（模板类型+故事核状态+操作按钮）
        │   ├── SkillPackEditor.tsx       # 技能包编辑器（侧边抽屉）
        │   └── GenerateSkillPackDialog.tsx # 生成技能包弹窗（5种模板选择）
        │
        ├── brain/
        │   ├── SearchBar.tsx             # 搜索栏（自然语言输入+搜索按钮）
        │   ├── WordGraph.tsx             # 词共现图谱（力导向图可视化）⚠️ 从头编写
        │   ├── FragmentCard.tsx          # 碎片结果卡片（类型标签+内容+来源）
        │   ├── FragmentList.tsx          # 碎片结果列表
        │   ├── WordRanking.tsx           # 高频词排行TOP10
        │   └── BlindSpotCard.tsx         # 盲区发现卡片
        │
        ├── creation/
        │   ├── CreateEditor.tsx         # 创作编辑器（富文本区+碎片注入）🟡 参考自: 岗哥助手WriteContent.tsx
        │   ├── FragmentPanel.tsx         # 碎片注入面板（按类型分组的碎片列表）
        │   └── ScoreCard.tsx             # 内容评分卡
        │
        └── shared/
            ├── LoadingSpinner.tsx        # 加载动画
            ├── EmptyState.tsx            # 空状态占位
            ├── ConfirmDialog.tsx         # 确认弹窗
            └── TagBadge.tsx              # 标签徽章（碎片类型标签等）
```

### 2.3 FastAPI 后端

```
backend/
├── requirements.txt                     # Python依赖声明
├── main.py                             # FastAPI入口+CORS+路由注册 参考自: 虾小构main.py，改造点: 简化路由、增加账号路由
├── config.py                           # 全局配置（端口18082、数据目录、AI配置）
│
├── db/                                 # 数据层 ⛔ 全部从头编写，不可复用虾小构JSON存储
│   ├── __init__.py
│   ├── seekdb_client.py               # ⭐ SeekDB客户端封装（多账号连接管理）⛔ 从头编写
│   ├── models.py                       # 数据模型定义（Pydantic模型+SeekDB表结构）⛔ 从头编写
│   └── global_db.py                    # 全局数据库管理（账号元信息、全局配置）⛔ 从头编写
│
├── api/                                # API路由层
│   ├── __init__.py
│   ├── accounts.py                    # 用户账号CRUD ⛔ 存储层从头写，CRUD逻辑参考虾小构bloggers.py
│   ├── bloggers.py                    # 对标博主CRUD+采集触发 🟡 复制自: 虾小构bloggers.py，改造点: 存储改SeekDB、加account_id
│   ├── articles.py                    # 视频/文章CRUD+筛选 🟡 采集逻辑复用虾小构douyin.py，存储改SeekDB
│   ├── fragments.py                   # 碎片查询+语义搜索 ⛔ 从头编写（SeekDB查询API）
│   ├── skillpacks.py                  # 技能包CRUD+AI生成 🟡 复制自: 虾小构bloggers.py技能包逻辑，改造点: 存储改SeekDB
│   ├── creation.py                    # 创作台API（加载技能包+碎片注入+生成文案）🟡 参考自: 岗哥助手generate.rs，Python重写
│   ├── knowledge.py                   # 知识引擎API（词共现+高频词+盲区发现）⛔ 从头编写
│   ├── monitor.py                     # 监控API（定时采集+爆款检测）⛔ 从头编写（P1）
│   └── browser.py                     # 浏览器环境API 🟢 复制自: 虾小构api/browser.py
│
├── engines/                            # 业务引擎层
│   ├── __init__.py
│   ├── collector/                      # 采集引擎
│   │   ├── __init__.py
│   │   ├── douyin.py                  # 抖音博主采集+视频提取 🟡 复制自: 虾小构douyin.py，改造点: 存储改SeekDB、路径加account_id
│   │   ├── wechat.py                  # 公众号文章采集 🟡 复制自: 虾小构bloggers.py的URL采集逻辑
│   │   └── base.py                    # 采集器基类（统一接口：collect_blogger_info、collect_videos）
│   │
│   ├── extractor/                      # 拆解引擎
│   │   ├── __init__.py
│   │   ├── fragment_extractor.py     # ContextGem碎片提取（10种碎片类型）⛔ 从头编写（新集成ContextGem）
│   │   ├── word_analyzer.py          # jieba词频+共现分析（滑动窗口）⛔ 从头编写
│   │   └── comment_analyzer.py       # 评论痛点提取（P1）⛔ 从头编写
│   │
│   ├── generator/                      # 生成引擎
│   │   ├── __init__.py
│   │   ├── skillpack_generator.py    # 技能包生成（5种模板+DeepSeek调用）🟡 复制自: 虾小构bloggers.py的AI生成逻辑
│   │   ├── content_generator.py      # 文案生成+碎片注入 ⛔ 从头编写
│   │   └── deflavor.py               # 除AI味 🟡 参考自: 岗哥助手deflavor.rs，Python重写
│   │
│   └── monitor/                        # 监控引擎（P1）
│       ├── __init__.py
│       ├── scheduler.py              # 定时任务调度 ⛔ 从头编写
│       └── burst_detector.py         # 爆款检测 ⛔ 从头编写
│
├── browser_env/                        # 反检测浏览器环境 🟢 整体搬迁自虾小构
│   ├── __init__.py                    # 🟢 直接复制
│   ├── service.py                     # 🟢 复制自: 虾小构browser_env/service.py，改造点: .xiaxiaogou→.zhanghaodanao
│   ├── cloak_adapter.py               # 🟢 复制自: 虾小构browser_env/cloak_adapter.py，改造点: 路径前缀
│   ├── executor.py                    # 🟢 直接复制
│   ├── platforms.py                   # 🟢 直接复制
│   ├── engines.py                     # 🟢 直接复制
│   ├── schemas.py                     # 🟢 直接复制
│   ├── locks.py                       # 🟢 复制自: 虾小构browser_env/locks.py，改造点: 路径前缀
│   └── logs.py                       # 🟢 复制自: 虾小构browser_env/logs.py，改造点: 路径前缀
│
└── model_config.py                     # AI模型配置管理 🟢 复制自: 虾小构model_config.py，改造点: 路径
```

### 2.4 数据目录

```
data/
├── global.db                           # 全局SQLite数据库（账号元信息、全局配置）
└── accounts/
    └── {account_id}/
        ├── brain.db                    # 该账号的SeekDB数据库实例（结构化数据：博主/视频/碎片/技能包/共现关系/高频词）
        │
        ├── downloads/                  # 📂 第一套：下载的原始资料（保底备份，原始文件）
        │   ├── videos/                 #   视频文件（.mp4等，可选下载）
        │   ├── audios/                 #   音频文件（.mp3等，语音转文字用）
        │   ├── subtitles/              #   字幕文件（.srt/.vtt，抖音自动字幕）
        │   ├── transcripts/            #   完整文案原文（.txt，语音转文字后的全文备份）
        │   ├── comments/               #   评论原始数据（.json，采集到的原始评论数据）
        │   └── cookies/                #   采集Cookie文件
        │
        └── exports/                    # 导出文件（用户手动导出的文案/技能包等）
```

> **🔑 两套存储说明**：
>
> | 存储 | 内容 | 用途 |
> |------|------|------|
> | **数据库（SeekDB brain.db）** | 结构化数据：博主信息、视频元数据、碎片、技能包、共现关系、高频词、评论区高频词 | AI检索、分析、生成——这是AI的饭碗 |
> | **下载的原始资料（downloads/）** | 原始文件：视频、音频、字幕、完整文案原文、评论原始JSON | 保底备份、视频重新处理、人工查看——这是人的保险 |
>
> **两套的关系**：
> - 采集时，原始数据**同时写入两套**：结构化数据入SeekDB，原始文件存downloads/
> - 数据库里的 `Article.content`（完整文案）和 `downloads/transcripts/` 里的.txt是同一个内容，只是存了两份
> - 为什么存两份？数据库方便AI用，文件方便人用（可以直接打开.txt看完整文案，不用跑数据库查询）
> - 删账号时，brain.db + downloads/ 一起删，干净利落

---

## 三、数据结构和接口（类图）

```mermaid
classDiagram
    direction TB

    class UserAccount {
        +str id
        +str name
        +str platform
        +str description
        +str avatar_url
        +str db_path
        +dict settings
        +datetime created_at
        +datetime updated_at
    }

    class Blogger {
        +str id
        +str account_id
        +str name
        +str platform
        +str avatar_url
        +str description
        +int follower_count
        +int note_count
        +str home_url
        +bool is_active
        +dict monitor_config
        +datetime created_at
        +datetime updated_at
    }

    class Article {
        +str id
        +str blogger_id
        +str account_id
        +str title
        +str content
        +str raw_text
        +str url
        +str platform
        +datetime publish_time
        +int like_count
        +int comment_count
        +int collect_count
        +int share_count
        +bool is_burst
        +bool is_filtered
        +str filter_reason
        +list~str~ comment_keywords
        +str transcript_path
        +datetime created_at
    }

    note for Article "🔑 content字段 = 视频语音转文字后的完整文案\n是技能包生成的核心输入（非碎片！）\n⚠️ 全文提取不截断（岗哥助手截3000字符是它的方案，本项目用DeepSeek-V4 1M上下文全文喂入）\ncomment_keywords = 评论区高频词JSON数组，如[\"好吃\",\"做法简单\",\"想吃\"]\ntranscript_path = 下载的完整文案原文文件路径（downloads/transcripts/xxx.txt）\nraw_text = 视频原始字幕/OCR文本（未清洗版）"

    class Fragment {
        +str id
        +str article_id
        +str blogger_id
        +str account_id
        +FragmentType fragment_type
        +str content
        +str context
        +list~str~ tags
        +datetime created_at
    }

    class FragmentType {
        <<enumeration>>
        GOLDEN_QUOTE
        HOOK
        PAIN_POINT
        ASSOCIATED_WORD
        HIGH_FREQ_WORD
        EMOTION_TRIGGER
        ENDING_HOOK
        CONFLICT_PATTERN
        VIEWPOINT
        ESSENCE_SUMMARY
    }

    class SkillPack {
        +str id
        +str blogger_id
        +str account_id
        +str name
        +TemplateType template_type
        +str prompt_content
        +str format_prompt
        +dict story_core
        +list~str~ viral_titles
        +list~str~ creative_rules
        +datetime created_at
        +datetime updated_at
    }

    class TemplateType {
        <<enumeration>>
        DEEP
        QUICK
        TITLE
        STORY
        EVOLVE
    }

    class StoryCore {
        +list~str~ genre_tags
        +list~str~ sub_directions
        +str story_template
        +list~str~ character_archetypes
        +list~str~ conflict_patterns
        +str emotional_arc
        +list~str~ resonance_triggers
        +list~str~ keywords
        +str differentiator
        +list~str~ genre_examples
        +list~str~ viral_titles
        +list~str~ sample_paragraphs
        +list~str~ creative_rules
    }

    class WordNode {
        +str id
        +str word
        +int frequency
        +str account_id
        +int source_count
        +datetime last_seen_at
    }

    class CoOccurrence {
        +str id
        +str word_a
        +str word_b
        +str account_id
        +int co_count
        +float strength
        +list~str~ platforms
    }

    class FilterRule {
        +str id
        +str account_id
        +str field
        +str operator
        +int value
        +bool is_active
        +datetime created_at
    }

    class SeekDBClient {
        +dict~str_SeekDB~ _instances
        +get_client(account_id: str) SeekDB
        +close_client(account_id: str) void
        +close_all() void
    }

    class SeekDB {
        +insert(table: str, data: dict) str
        +query(sql: str, params: dict) list
        +search(query: str, table: str, limit: int) list
        +vector_search(embedding: list, table: str, limit: int) list
        +hybrid_search(query: str, table: str, limit: int) list
        +update(table: str, id: str, data: dict) bool
        +delete(table: str, id: str) bool
    }

    UserAccount "1" --> "*" Blogger : has
    UserAccount "1" --> "*" FilterRule : has
    UserAccount "1" --> "1" SeekDB : owns
    Blogger "1" --> "*" Article : has
    Blogger "1" --> "*" SkillPack : has
    Article "1" --> "*" Fragment : produces
    Fragment --> FragmentType : typed_as
    SkillPack --> TemplateType : uses
    SkillPack "1" --> "1" StoryCore : contains
    WordNode "*" --> "*" WordNode : co_occurs
    SeekDBClient "1" --> "*" SeekDB : manages
```

### 3.1 RESTful API接口定义

| 方法 | 路径 | 说明 | 请求体 | 响应体 |
|------|------|------|--------|--------|
| **账号管理** | | | | |
| POST | `/api/accounts` | 创建账号 | `{name, platform, description}` | `{code, data: Account}` |
| GET | `/api/accounts` | 账号列表 | — | `{code, data: [Account]}` |
| GET | `/api/accounts/{aid}` | 账号详情 | — | `{code, data: Account}` |
| PUT | `/api/accounts/{aid}` | 更新账号 | `{name?, description?, settings?}` | `{code, data: Account}` |
| DELETE | `/api/accounts/{aid}` | 删除账号（含数据库） | — | `{code, data: null}` |
| **对标博主** | | | | |
| POST | `/api/accounts/{aid}/bloggers` | 添加对标博主+触发采集 | `{home_url, collect_type, filter_rules}` | `{code, data: Blogger, task_id}` |
| GET | `/api/accounts/{aid}/bloggers` | 博主列表 | — | `{code, data: [Blogger]}` |
| GET | `/api/accounts/{aid}/bloggers/{bid}` | 博主详情 | — | `{code, data: Blogger}` |
| PUT | `/api/accounts/{aid}/bloggers/{bid}` | 更新博主 | `{is_active?, monitor_config?}` | `{code, data: Blogger}` |
| DELETE | `/api/accounts/{aid}/bloggers/{bid}` | 删除博主 | — | `{code, data: null}` |
| POST | `/api/accounts/{aid}/bloggers/{bid}/collect` | 触发采集 | `{filter_rules?}` | `{code, data: {task_id}}` |
| **视频/文章** | | | | |
| GET | `/api/accounts/{aid}/articles` | 文章列表（支持筛选） | `?blogger_id=&is_filtered=&is_burst=&page=&size=` | `{code, data: {items, total, page, size}}` |
| GET | `/api/accounts/{aid}/articles/{artid}` | 文章详情 | — | `{code, data: Article}` |
| PUT | `/api/accounts/{aid}/articles/{artid}` | 更新文章 | `{is_filtered?, filter_reason?}` | `{code, data: Article}` |
| DELETE | `/api/accounts/{aid}/articles/{artid}` | 删除文章 | — | `{code, data: null}` |
| POST | `/api/accounts/{aid}/articles/filter` | 批量筛选 | `{rules: [{field, operator, value}]}` | `{code, data: {filtered_count}}` |
| **碎片** | | | | |
| GET | `/api/accounts/{aid}/fragments` | 碎片列表 | `?fragment_type=&blogger_id=&page=&size=` | `{code, data: {items, total}}` |
| GET | `/api/accounts/{aid}/fragments/{fid}` | 碎片详情 | — | `{code, data: Fragment}` |
| POST | `/api/accounts/{aid}/fragments/search` | 语义/混合搜索 | `{query, search_type, limit}` | `{code, data: [Fragment]}` |
| **技能包** | | | | |
| POST | `/api/accounts/{aid}/bloggers/{bid}/skillpacks` | 生成技能包 | `{template_type}` | `{code, data: SkillPack, task_id}` |
| GET | `/api/accounts/{aid}/bloggers/{bid}/skillpacks` | 技能包列表 | — | `{code, data: [SkillPack]}` |
| GET | `/api/accounts/{aid}/skillpacks/{spid}` | 技能包详情 | — | `{code, data: SkillPack}` |
| PUT | `/api/accounts/{aid}/skillpacks/{spid}` | 更新技能包 | `{prompt_content?, format_prompt?, story_core?}` | `{code, data: SkillPack}` |
| DELETE | `/api/accounts/{aid}/skillpacks/{spid}` | 删除技能包 | — | `{code, data: null}` |
| **创作台** | | | | |
| POST | `/api/accounts/{aid}/creation/generate` | AI写文案 | `{blogger_id, skillpack_id, topic, fragment_types?}` | `{code, data: {content, score, injected_fragments}}` |
| POST | `/api/accounts/{aid}/creation/deflavor` | 除AI味 | `{content}` | `{code, data: {original, deflavored, diff}}` |
| POST | `/api/accounts/{aid}/creation/score` | 内容评分 | `{content}` | `{code, data: {score, dimensions}}` |
| **知识引擎** | | | | |
| GET | `/api/accounts/{aid}/knowledge/words` | 高频词排行 | `?limit=&blogger_id=` | `{code, data: [WordNode]}` |
| GET | `/api/accounts/{aid}/knowledge/cooccurrences` | 共现关系 | `?word=&limit=` | `{code, data: [CoOccurrence]}` |
| GET | `/api/accounts/{aid}/knowledge/blindspots` | 盲区发现 | `?limit=` | `{code, data: [{topic, gap_score, reason}]}` |
| **浏览器环境** | | | | |
| GET | `/api/browser/accounts` | 浏览器账号列表 | — | `{code, data: []}` |
| POST | `/api/browser/accounts` | 创建浏览器账号 | `{name, platform}` | `{code, data: {}}` |
| POST | `/api/browser/execute` | 执行浏览器动作 | `{account_id, action, params}` | `{code, data: {}}` |
| **系统** | | | | |
| GET | `/api/health` | 健康检查 | — | `{status: "ok", version}` |
| GET | `/api/settings` | 获取设置 | — | `{code, data: Settings}` |
| PUT | `/api/settings` | 更新设置 | `{deepseek_api_key?, default_filter_rules?}` | `{code, data: Settings}` |

---

## 四、程序调用流程（时序图）

### 4.1 添加对标博主 → 一键提取 → 筛选 → 拆解入库

```mermaid
sequenceDiagram
    actor User as 用户
    participant FE as 前端(BloggerPage)
    participant API as FastAPI
    participant SeekDB as SeekDB
    participant CE as 采集引擎(douyin.py)
    participant FE2 as 筛选引擎
    participant CG as ContextGem
    participant WA as 词共现分析

    User->>FE: 点击"添加对标博主"
    FE->>User: 弹出Dialog(输入链接+筛选规则)
    User->>FE: 输入链接+配置筛选规则→点击"开始采集"
    FE->>API: POST /api/accounts/{aid}/bloggers {home_url, collect_type, filter_rules}
    API->>SeekDB: 创建Blogger记录
    API->>CE: 触发异步采集任务(collect_blogger_info)
    CE->>CE: CloakBrowser打开抖音博主主页
    CE->>CE: JS注入提取博主信息(头像/粉丝/昵称)
    CE-->>API: 返回博主信息
    API->>SeekDB: 更新Blogger(follower_count等)

    CE->>CE: 继续提取视频列表(翻页)
    CE-->>API: 返回视频列表(标题/点赞/评论/...)
    API->>SeekDB: 批量写入Article记录(含content=视频语音转文字后的完整文案)

    Note over API,SeekDB: 🔑 视频转文字流程：\n1. 抖音视频 → 下载音频/提取字幕\n2. 语音转文字(Whisper/抖音字幕) → 完整文案\n3. 存入Article.content字段\n4. 完整文案有两个用途：\n   a. 拆解成碎片(智慧大脑/创作台用)\n   b. 生成技能包(取精品20个喂给AI)

    API-->>FE: 返回{Blogger, task_id}
    FE->>FE: 轮询任务进度
    API->>FE2: 筛选引擎：按filter_rules过滤
    FE2->>SeekDB: 标记is_filtered=true, filter_reason
    SeekDB-->>FE2: 返回筛选结果
    FE2-->>API: 返回{filtered_count, passed_count}

    API->>CG: 对合格视频逐一拆解(ContextGem)
    loop 每个合格视频
        CG->>CG: 声明式定义10种碎片提取目标
        CG->>CG: DeepSeek API调用提取碎片
        CG-->>API: 返回碎片列表(金句/钩子/痛点...)
        API->>SeekDB: 写入Fragment记录(含向量)
    end

    API->>WA: 词共现分析(jieba分词+滑动窗口)
    WA->>WA: jieba分词→去停用词→统计词频
    WA->>WA: 滑动窗口(窗口5)→共现计数
    WA->>SeekDB: 写入WordNode + CoOccurrence记录

    API-->>FE: 任务完成通知
    FE->>User: 显示采集结果(博主卡片+视频数+碎片数)
```

### 4.2 生成AI员工技能包

> **🔑 关键数据流：技能包用完整文案生成，不是碎片！**
>
> 岗哥助手(wtaszx)的实际做法：
> - 从 `blogger_articles` 表查询该博主的所有文章
> - 取每篇的 `content` 字段（完整文案全文），截取前3000字符
> - 最多50篇，拼成一坨喂给DeepSeek
> - 5种模板（basic/deep/title/story/evolve），每种都要让用户看了觉得"AI真的吃透了这个博主"
> - deep模板最全：文风7维（语言DNA/句式指纹/段落骨架/情感引擎/开篇密码/收尾签名/论证武器库）+故事核13字段+爆款标题套路+格式提示词
> - 其他模板各有侧重但粒度一致：title侧重标题、story侧重故事、basic精简但够用、evolve在deep上加差异化
> - 关键原则：技能包是给用户看的信任凭证，内容越详细用户越信任越放心
> - 用户确认后才存入 `style_packs` 表
>
> 账号智慧大脑的改进：
> - **视频需要先转文字**（抖音视频 → 语音转文字 → 完整文案）
> - **不是取全部50篇**，而是取筛选后**点赞最高的20个精品视频**
> - **⚠️ 全文提取不截断！** 岗哥助手截3000字符是受限于当时模型上下文长度，本项目用DeepSeek-V4（1M上下文），20个短视频文案完全放得下，全文喂入不丢失信息。只有超长视频（>8000字）才截取前3000+结尾1000字符
> - 完整文案存在 `Article.content` 字段
> - 碎片是给"智慧大脑"搜索和"创作台"注入用的，不参与技能包生成

```mermaid
sequenceDiagram
    actor User as 用户
    participant FE as 前端(BloggerDetailPage)
    participant API as FastAPI
    participant SeekDB as SeekDB
    participant SPG as 技能包生成器
    participant DS as DeepSeek API

    User->>FE: 点击"生成技能包"
    FE->>User: 弹出Dialog(选择模板类型)
    User->>FE: 选择"深度版"→点击"开始生成"
    FE->>API: POST /api/accounts/{aid}/bloggers/{bid}/skillpacks {template_type: "deep"}
    API->>SeekDB: 查询该博主筛选后的精品视频(Article, is_filtered=false, ORDER BY like_count DESC, LIMIT 20)
    SeekDB-->>API: 返回精品视频列表(20个)

    Note over API,SPG: 🔑 关键：用Article.content（完整文案），不是Fragment（碎片）

    API->>SPG: 生成技能包(blogger, articles[20], template_type)
    SPG->>SPG: 拼接文案：全文提取不截断，格式【文章N：标题】\n内容（超长视频>8000字才截取前3000+结尾1000字符）
    SPG->>SPG: 选择提示词模板(5种之一)

    SPG->>DS: DeepSeek chat(模板prompt + 拼接文案), model=deepseek-v4-pro, temperature=0.3, max_tokens=16384
    DS-->>SPG: 返回生成结果(JSON)

    SPG->>SPG: 解析JSON → extract_json_from_response + repair_json_from_ai
    SPG->>SPG: 提取文风7维度(prompt_content含语言DNA/句式指纹/段落骨架/情感引擎/开篇密码/收尾签名/论证武器库, format_prompt, format_style)
    SPG->>SPG: 提取故事核13字段(genre_tags...creative_rules) + 爆款标题套路(标题模板+生成规则)

    SPG-->>API: 返回SkillPack数据（未存库，等用户确认）
    API-->>FE: 返回{SkillPack预览}
    FE->>User: 展示技能包预览（各字段可编辑）

    User->>FE: 确认保存
    FE->>API: PUT /api/accounts/{aid}/skillpacks/{spid}
    API->>SeekDB: 写入SkillPack记录
    SeekDB-->>API: 返回写入成功
    API-->>FE: 返回{SkillPack}
    FE->>User: 技能包卡片出现在列表中
```

### 4.3 创作台写文案

```mermaid
sequenceDiagram
    actor User as 用户
    participant FE as 前端(CreatePage)
    participant API as FastAPI
    participant SeekDB as SeekDB
    participant CG as 内容生成器
    participant DS as DeepSeek API
    participant DF as 除AI味引擎

    User->>FE: 选择AI员工+模板+输入主题
    FE->>API: POST /api/accounts/{aid}/creation/generate {blogger_id, skillpack_id, topic}
    API->>SeekDB: 查询SkillPack
    SeekDB-->>API: 返回SkillPack(prompt_content, format_prompt)

    API->>SeekDB: 混合搜索碎片(topic关键词)
    SeekDB-->>API: 返回相关碎片(金句/钩子/痛点)

    API->>CG: 生成文案(skillpack, fragments, topic)
    CG->>CG: 构建prompt: 系统提示(技能包) + 碎片注入 + 用户主题
    CG->>DS: DeepSeek chat(prompt)
    DS-->>CG: 返回生成文案
    CG-->>API: 返回{content, injected_fragments}

    API->>DF: 除AI味检测(content)
    DF->>DF: 检测AI常见模式
    DF-->>API: 返回{ai_score, suggestions}

    API-->>FE: 返回{content, score, injected_fragments, ai_score}
    FE->>User: 编辑器显示生成内容
    FE->>User: 右侧碎片面板显示注入的碎片

    User->>FE: 点击碎片→插入到编辑器
    User->>FE: 点击"除AI味"
    FE->>API: POST /api/accounts/{aid}/creation/deflavor {content}
    API->>DF: 执行除AI味
    DF->>DS: DeepSeek chat(重写prompt)
    DS-->>DF: 返回去AI味版本
    DF-->>API: 返回{original, deflavored, diff}
    API-->>FE: 返回对比结果
    FE->>User: 显示修改前后对比
```

---

## 五、任务列表

### 依赖包列表

**Python 后端 (requirements.txt)**

```
fastapi==0.115.6
uvicorn[standard]==0.34.2
pydantic==2.10.6
httpx==0.28.1
python-multipart==0.0.20
watchfiles==1.0.5
yt-dlp>=2026.3.17
cloakbrowser>=0.3.28
pyseekdb>=0.1.0
contextgem>=1.0.0
jieba==0.42.1
networkx==3.4.2
openai==1.82.0
```

**前端 (package.json)**

```
dependencies:
  @tailwindcss/postcss: ^4.2.2
  @tauri-apps/api: ^2
  @tauri-apps/plugin-dialog: ^2.7.0
  @tauri-apps/plugin-notification: ^2
  clsx: ^2.1.1
  lucide-react: ^0.503.0
  react: ^19.1.0
  react-dom: ^19.1.0
  react-router-dom: ^7.5.0
  sonner: ^2.0.7
  tailwind-merge: ^3.2.0

devDependencies:
  @tauri-apps/cli: ^2.10.1
  @types/react: ^19.1.0
  @types/react-dom: ^19.1.0
  @vitejs/plugin-react: ^4.4.0
  autoprefixer: ^10.4.21
  postcss: ^8.5.3
  tailwindcss: ^4.1.0
  typescript: ^5.8.0
  vite: ^6.3.0
```

**Rust (Cargo.toml)**

```toml
tauri = { version = "2.10.3", features = ["protocol-asset", "tray-icon"] }
tauri-build = { version = "2.5.6" }
tauri-plugin-log = "2"
tauri-plugin-notification = "2"
tauri-plugin-dialog = "2"
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"
log = "0.4"
tokio = { version = "1", features = ["full"] }
uuid = { version = "1", features = ["v4"] }
chrono = { version = "0.4", features = ["serde"] }
```

---

### 任务列表（按实现顺序）

---

#### T01: 项目基础设施搭建

**任务ID**: T01
**任务名称**: 项目基础设施（Tauri + Vite + FastAPI 骨架 + 依赖声明）
**优先级**: P0
**预估复杂度**: M
**依赖**: 无

**涉及文件**:
- `src-tauri/Cargo.toml` — Rust依赖声明
- `src-tauri/tauri.conf.json` — Tauri配置（窗口1280×800、端口5173→18082）
- `src-tauri/build.rs` — Tauri构建脚本
- `src-tauri/src/main.rs` — Rust入口
- `src-tauri/src/lib.rs` — Tauri应用初始化+插件注册
- `frontend/package.json` — 前端依赖声明
- `frontend/vite.config.ts` — Vite配置（端口5173、@路径别名）
- `frontend/tsconfig.json` — TypeScript配置
- `frontend/tsconfig.node.json` — Node环境TS配置
- `frontend/postcss.config.js` — PostCSS配置（Tailwind v4）
- `frontend/index.html` — HTML入口
- `frontend/src/main.tsx` — React入口
- `frontend/src/App.tsx` — 根组件（空壳路由）
- `frontend/src/index.css` — 全局样式+Tailwind指令+浅色主题CSS变量
- `frontend/src/vite-env.d.ts` — Vite类型声明
- `backend/requirements.txt` — Python依赖声明
- `backend/main.py` — FastAPI入口+CORS+健康检查
- `backend/config.py` — 全局配置（端口18082、数据目录）
- `data/.gitkeep` — 数据目录占位

**详细描述**:
1. 创建 `src-tauri/` 目录，配置 Cargo.toml 和 tauri.conf.json（productName="账号智慧大脑"，identifier="com.zhanghaodanao.app"，devUrl指向localhost:5173，beforeDevCommand启动前端dev server，beforeBuildCommand构建前端），编写 main.rs 和 lib.rs（注册dialog/notification插件，启动时spawn FastAPI子进程）
2. 创建 `frontend/` 目录，npm init + 安装所有依赖，配置 vite.config.ts（端口5173、@路径别名、Tauri HMR），配置 Tailwind v4（postcss.config.js使用@tailwindcss/postcss），编写 index.css 定义浅色主题CSS变量（--bg-primary: #F9FAFB, --bg-card: #FFFFFF, --accent-blue: #2563EB, --accent-purple: #9333EA, --text-primary: #1F2937），编写 App.tsx 空壳路由（HomePage占位）
3. 创建 `backend/` 目录，pip install所有依赖，编写 main.py（FastAPI实例、CORS允许localhost:5173、/api/health健康检查、路由注册占位），编写 config.py（BACKEND_PORT=18082、DATA_DIR、BASE_URL等常量）
4. 创建 `data/` 目录和 `.gitkeep`
5. 验证：`npm run dev` 前端启动5173，`python main.py` 后端启动18082，Tauri dev 模式整体启动

**复用标注**:
- `tauri.conf.json` 参考自岗哥助手，改造：端口改5173、产品名改账号智慧大脑
- `main.py` 参考自虾小构main.py，改造：简化路由、去掉节点加载器
- `vite.config.ts` 参考自岗哥助手，改造：端口改5173

---

#### T02: 数据层 + 账号管理（SeekDB客户端 + 数据模型 + 全局DB + 账号CRUD API + 账号前端页）

**任务ID**: T02
**任务名称**: 数据层 + 账号管理
**优先级**: P0
**预估复杂度**: L
**依赖**: T01

**涉及文件**:
- `backend/db/__init__.py` — 数据层模块入口
- `backend/db/seekdb_client.py` — ⛔ SeekDB客户端封装（多账号连接管理）
- `backend/db/models.py` — ⛔ 数据模型定义（Pydantic模型+SeekDB表结构）
- `backend/db/global_db.py` — ⛔ 全局SQLite数据库管理
- `backend/api/__init__.py` — API模块入口
- `backend/api/accounts.py` — 用户账号CRUD API
- `frontend/src/types/account.ts` — 账号相关TypeScript类型
- `frontend/src/types/api.ts` — API通用类型（ApiResponse、PaginatedResponse）
- `frontend/src/lib/api.ts` — ⭐ API客户端封装（fetch封装、错误处理）
- `frontend/src/lib/utils.ts` — cn()工具函数 🟢
- `frontend/src/lib/constants.ts` — 常量定义
- `frontend/src/hooks/useAccounts.ts` — 账号CRUD Hook
- `frontend/src/pages/HomePage.tsx` — 首页：账号列表
- `frontend/src/components/layout/AppLayout.tsx` — 应用布局 🟢
- `frontend/src/components/layout/TopBar.tsx` — 顶部导航栏
- `frontend/src/components/account/AccountCard.tsx` — 账号卡片
- `frontend/src/components/account/CreateAccountDialog.tsx` — 创建账号弹窗
- `frontend/src/components/shared/LoadingSpinner.tsx` — 加载动画
- `frontend/src/components/shared/EmptyState.tsx` — 空状态
- `frontend/src/components/shared/ConfirmDialog.tsx` — 确认弹窗

**详细描述**:

**数据层（⛔ 全部从头编写）**:
1. `seekdb_client.py`: 实现 `SeekDBClientManager` 类，核心方法：
   - `get_client(account_id: str) -> SeekDB`: 获取指定账号的SeekDB实例，不存在则创建（路径：data/accounts/{aid}/brain.db）
   - `close_client(account_id: str)`: 关闭指定账号的SeekDB连接
   - `close_all()`: 关闭所有连接
   - 内部维护 `dict[str, SeekDB]` 实例字典，线程安全加锁
2. `models.py`: 定义所有Pydantic模型（AccountCreate/Update/Response, BloggerCreate/Update/Response, ArticleCreate/Response, FragmentCreate/Response, SkillPackCreate/Update/Response, FilterRule等），以及SeekDB表结构初始化函数 `init_account_db(seekdb)` — 在每个账号的SeekDB实例上创建bloggers/articles/fragments/skillpacks/word_nodes/co_occurrences/filter_rules表
3. `global_db.py`: 使用SQLite管理全局数据（账号元信息表、全局配置表），路径 data/global.db

**账号CRUD API**:
4. `accounts.py`:
   - POST /api/accounts → 创建账号（生成UUID、创建data/accounts/{aid}/目录、初始化SeekDB brain.db、写入global_db）
   - GET /api/accounts → 从global_db读取账号列表
   - GET /api/accounts/{aid} → 读取账号详情
   - PUT /api/accounts/{aid} → 更新账号名称/描述/设置
   - DELETE /api/accounts/{aid} → 删除账号（关闭SeekDB连接、删除brain.db文件、从global_db删除记录）

**前端**:
5. `lib/api.ts`: 封装fetch客户端，baseURL=http://localhost:18082，统一错误处理（非200抛Error），统一响应格式 `{code, data, message}`
6. `types/account.ts`: Account接口、Platform枚举、AccountCreate/Update类型
7. `types/api.ts`: ApiResponse<T>、PaginatedResponse<T>、ErrorResponse
8. `hooks/useAccounts.ts`: useAccounts() Hook（封装CRUD调用+loading/error状态）
9. `HomePage.tsx`: 首页布局（顶部导航栏+账号卡片网格+新建按钮+空状态引导），浅色主题配色（bg-gray-50底+bg-white卡片+蓝色主操作）
10. `AccountCard.tsx`: 卡片组件（平台图标+账号名+平台标签+AI员工数+碎片数+进入按钮+...菜单删除）
11. `CreateAccountDialog.tsx`: 创建账号弹窗（输入名称+选择平台→确认→调用API→刷新列表）
12. `AppLayout.tsx`: 应用整体布局框架（参考岗哥助手，改造导航项）

**复用标注**:
- ⛔ seekdb_client.py: 从头编写，不可复用虾小构JSON存储
- ⛔ models.py: 从头编写，数据结构参考产品框架文档
- ⛔ global_db.py: 从头编写
- 🟢 AppLayout.tsx: 复制自岗哥助手，改造导航项
- 🟢 utils.ts: 复制自岗哥助手
- 🟡 api.ts: 参考岗哥助手tauri-ipc.ts，改造为fetch调FastAPI

---

#### T03: 对标博主管理 + 视频筛选 + 自动拆解 + 词共现分析（采集引擎 + CRUD + 筛选 + ContextGem + jieba + 前端页面）

**任务ID**: T03
**任务名称**: 对标博主管理 + 采集 + 拆解 + 分析
**优先级**: P0
**预估复杂度**: XL
**依赖**: T01, T02

**涉及文件**:
- `backend/browser_env/` — 🟢 整体搬迁自虾小构（8个文件，全局替换.xiaxiaogou→.zhanghaodanao）
- `backend/model_config.py` — 🟢 复制自虾小构
- `backend/api/browser.py` — 🟢 复制自虾小构
- `backend/api/bloggers.py` — 🟡 复制自虾小构，改造：存储改SeekDB、加account_id
- `backend/api/articles.py` — 🟡 采集逻辑复用虾小构douyin.py，存储改SeekDB
- `backend/api/fragments.py` — ⛔ 从头编写
- `backend/engines/collector/__init__.py` — 采集引擎模块入口
- `backend/engines/collector/base.py` — ⛔ 采集器基类
- `backend/engines/collector/douyin.py` — 🟡 复制自虾小构douyin.py，改造：存储改SeekDB、路径加account_id
- `backend/engines/collector/wechat.py` — 🟡 复制自虾小构bloggers.py的URL采集逻辑
- `backend/engines/extractor/__init__.py` — 拆解引擎模块入口
- `backend/engines/extractor/fragment_extractor.py` — ⛔ 从头编写（ContextGem碎片提取）
- `backend/engines/extractor/word_analyzer.py` — ⛔ 从头编写（jieba词频+共现分析）
- `frontend/src/types/blogger.ts` — 博主相关类型
- `frontend/src/types/article.ts` — 文章/视频类型
- `frontend/src/types/fragment.ts` — 碎片类型
- `frontend/src/types/knowledge.ts` — 知识引擎类型
- `frontend/src/hooks/useBloggers.ts` — 博主CRUD Hook
- `frontend/src/hooks/useArticles.ts` — 文章列表+筛选 Hook
- `frontend/src/hooks/useFragments.ts` — 碎片查询 Hook
- `frontend/src/pages/AccountPage.tsx` — 账号内主页（左侧Tab导航框架）
- `frontend/src/pages/BloggerPage.tsx` — AI员工列表页 🟡
- `frontend/src/pages/BloggerDetailPage.tsx` — 博主详情页 🟡
- `frontend/src/components/layout/Sidebar.tsx` — 左侧Tab导航
- `frontend/src/components/blogger/BloggerCard.tsx` — AI员工卡片
- `frontend/src/components/blogger/AddBloggerDialog.tsx` — 添加对标博主弹窗
- `frontend/src/components/blogger/CollectProgressDialog.tsx` — 采集进度弹窗
- `frontend/src/components/article/VideoCard.tsx` — 视频卡片
- `frontend/src/components/article/VideoFilter.tsx` — 视频筛选栏
- `frontend/src/components/article/ArticleList.tsx` — 视频列表
- `frontend/src/components/skillpack/SkillPackCard.tsx` — 技能包卡片
- `frontend/src/components/shared/TagBadge.tsx` — 标签徽章

**详细描述**:

**后端采集+拆解引擎**:
1. 整体搬迁 `browser_env/` 8个文件到 `backend/browser_env/`，全局替换 `.xiaxiaogou` → `.zhanghaodanao`
2. 复制 `model_config.py` 和 `api/browser.py`
3. `engines/collector/base.py`: 定义采集器基类 `BaseCollector`，抽象方法 `collect_blogger_info(url)`, `collect_videos(blogger_url)`，统一返回格式
4. `engines/collector/douyin.py`: 从虾小构douyin.py提取核心采集函数（`_extract_json`, `_chat`, `_clean_line`, `_metric_value`, `_download_video_media`等），改造成 `DouyinCollector(BaseCollector)`：
   - 采集博主信息：CloakBrowser打开主页 → JS注入提取 → 返回Blogger数据
   - 采集视频列表：翻页提取 → 返回Article数据列表
   - ⛔ 存储改SeekDB：所有 `_write_blogger()` → `SeekDBClient.insert()`
   - 路径加account_id：媒体目录 `data/accounts/{aid}/media/`
5. `engines/collector/wechat.py`: 从虾小构bloggers.py提取URL采集逻辑（`_clean_html`, `_extract_title`, `collect_article`），改造成 `WechatCollector`
6. `engines/extractor/fragment_extractor.py`: ⛔ 从头编写 `FragmentExtractor`:
   - `extract(article) -> list[Fragment]`: 使用ContextGem声明式定义10种碎片提取目标，调用DeepSeek API提取碎片
   - 每个碎片包含 content, context(原文引用), fragment_type, tags
   - 批量拆解时加300ms间隔，超时30秒重试1次，失败标记跳过
   - 进度追踪：通过全局dict记录task_id → progress
7. `engines/extractor/word_analyzer.py`: ⛔ 从头编写 `WordAnalyzer`:
   - `analyze(fragments) -> (word_nodes, co_occurrences)`: jieba分词 → 去停用词 → 滑动窗口(窗口5) → 共现计数 → 强度计算(co_count/min(freq_a,freq_b))
   - 写入SeekDB的word_nodes和co_occurrences表

**后端API**:
8. `api/bloggers.py`:
   - POST /api/accounts/{aid}/bloggers → 创建博主+触发异步采集任务
   - GET/PUT/DELETE 标准CRUD
   - POST /api/accounts/{aid}/bloggers/{bid}/collect → 触发采集
   - 采集流程：创建博主 → 采集信息 → 采集视频 → 筛选 → 拆解 → 词共现分析 → 完成
   - 异步任务：使用 asyncio.create_task 执行，task_id存储进度
9. `api/articles.py`:
   - GET /api/accounts/{aid}/articles → 列表+筛选（query params: blogger_id, is_filtered, is_burst, page, size）
   - PUT /api/accounts/{aid}/articles/{artid} → 更新筛选状态
   - POST /api/accounts/{aid}/articles/filter → 批量筛选
10. `api/fragments.py`:
    - GET /api/accounts/{aid}/fragments → 碎片列表
    - POST /api/accounts/{aid}/fragments/search → 语义/混合搜索（SeekDB hybrid_search）

**前端**:
11. `AccountPage.tsx`: 账号内主页框架，左侧3个Tab（AI员工/智慧大脑/创作台），右侧内容区
12. `BloggerPage.tsx`: AI员工列表页（博主卡片列表+添加按钮+添加Dialog），参考岗哥助手BloggersPage.tsx
13. `BloggerDetailPage.tsx`: 博主详情页（3个Tab：视频列表/技能包/碎片库），参考岗哥助手BloggerDetailPage.tsx
14. 完成所有博主编/文章/碎片相关的子组件

**复用标注**:
- 🟢 browser_env/: 直接复制，全局替换路径前缀
- 🟡 douyin.py: 复制核心函数，⛔ 存储改SeekDB
- 🟡 bloggers.py API: 复制CRUD逻辑，⛔ 存储改SeekDB
- ⛔ fragment_extractor.py: 从头编写（新集成ContextGem）
- ⛔ word_analyzer.py: 从头编写（自建词共现分析）
- 🟡 BloggerPage.tsx: 参考岗哥助手，Tailwind重写UI
- 🟡 BloggerDetailPage.tsx: 参考岗哥助手，增加视频Tab

---

#### T04: AI员工技能包 + 创作台 + 语义检索（DeepSeek + 碎片注入 + 除AI味 + 前端页面）

**任务ID**: T04
**任务名称**: AI员工技能包 + 创作台 + 语义检索
**优先级**: P0
**预估复杂度**: XL
**依赖**: T01, T02

**涉及文件**:
- `backend/api/skillpacks.py` — 🟡 复制自虾小构bloggers.py技能包逻辑，存储改SeekDB
- `backend/api/creation.py` — ⛔ 从头编写
- `backend/api/knowledge.py` — ⛔ 从头编写
- `backend/engines/generator/__init__.py` — 生成引擎模块入口
- `backend/engines/generator/skillpack_generator.py` — 🟡 复制自虾小构，改造：统一DeepSeek调用
- `backend/engines/generator/content_generator.py` — ⛔ 从头编写
- `backend/engines/generator/deflavor.py` — 🟡 参考岗哥助手deflavor.rs，Python重写
- `frontend/src/types/skillpack.ts` — 技能包类型（TemplateType枚举、故事核13字段）
- `frontend/src/hooks/useSkillPacks.ts` — 技能包CRUD Hook
- `frontend/src/hooks/useCreation.ts` — 创作台生成 Hook
- `frontend/src/hooks/useKnowledge.ts` — 知识引擎搜索 Hook
- `frontend/src/pages/BrainPage.tsx` — 智慧大脑页
- `frontend/src/pages/CreatePage.tsx` — 创作台页 🟡
- `frontend/src/pages/SettingsPage.tsx` — 设置页 🟢
- `frontend/src/components/skillpack/SkillPackEditor.tsx` — 技能包编辑器
- `frontend/src/components/skillpack/GenerateSkillPackDialog.tsx` — 生成技能包弹窗
- `frontend/src/components/brain/SearchBar.tsx` — 搜索栏
- `frontend/src/components/brain/WordGraph.tsx` — ⚠️ 词共现图谱可视化
- `frontend/src/components/brain/FragmentCard.tsx` — 碎片结果卡片
- `frontend/src/components/brain/FragmentList.tsx` — 碎片结果列表
- `frontend/src/components/brain/WordRanking.tsx` — 高频词排行
- `frontend/src/components/brain/BlindSpotCard.tsx` — 盲区发现卡片
- `frontend/src/components/creation/CreateEditor.tsx` — 创作编辑器 🟡
- `frontend/src/components/creation/FragmentPanel.tsx` — 碎片注入面板
- `frontend/src/components/creation/ScoreCard.tsx` — 内容评分卡

**详细描述**:

**后端技能包生成引擎**:
1. `engines/generator/skillpack_generator.py`: 从虾小构bloggers.py提取5种模板定义和AI生成逻辑：
   - `generate(blogger, articles, fragments, template_type) -> SkillPack`
   - 5种模板：deep(深度版), quick(快速版), title(标题大师), story(故事核), evolve(进化版)
   - 每种模板构建不同的prompt，调用DeepSeek chat
   - 故事核模板额外提取13字段：genre_tags, sub_directions, story_template, character_archetypes, conflict_patterns, emotional_arc, resonance_triggers, keywords, differentiator, genre_examples, viral_titles, sample_paragraphs, creative_rules
2. `engines/generator/content_generator.py`: ⛔ 从头编写 `ContentGenerator`:
   - `generate(skillpack, fragments, topic) -> {content, score, injected_fragments}`
   - 构建prompt：系统提示(技能包prompt_content) + 碎片注入(金句/钩子/痛点) + 用户主题
   - 调用DeepSeek chat生成文案
   - 自动评分（0-100）
3. `engines/generator/deflavor.py`: 🟡 参考岗哥助手deflavor.rs，Python重写：
   - `deflavor(content) -> {original, deflavored, diff}`
   - 检测AI常见模式（"首先/其次/最后"、过度排比、过于工整的结构等）
   - DeepSeek重写替换
4. `api/skillpacks.py`:
   - POST /api/accounts/{aid}/bloggers/{bid}/skillpacks → 生成技能包（异步）
   - GET/PUT/DELETE 标准CRUD
5. `api/creation.py`:
   - POST /api/accounts/{aid}/creation/generate → AI写文案
   - POST /api/accounts/{aid}/creation/deflavor → 除AI味
   - POST /api/accounts/{aid}/creation/score → 内容评分
6. `api/knowledge.py`:
   - GET /api/accounts/{aid}/knowledge/words → 高频词排行
   - GET /api/accounts/{aid}/knowledge/cooccurrences → 共现关系
   - GET /api/accounts/{aid}/knowledge/blindspots → 盲区发现

**前端**:
7. `BrainPage.tsx`: 智慧大脑页（顶部搜索栏+左右分栏：词共现图谱+碎片结果列表+高频词排行+盲区发现）
8. `WordGraph.tsx`: ⚠️ 词共现图谱可视化（力导向图，节点=高频词，大小=频率，连线=共现关系，粗细=强度），使用Canvas或SVG自绘
9. `CreatePage.tsx`: 创作台页（顶部配置栏+左右分栏：编辑器+碎片注入面板），参考岗哥助手WriteContent.tsx
10. `CreateEditor.tsx`: 创作编辑器（富文本显示+用户可编辑+碎片插入到光标位置）
11. `FragmentPanel.tsx`: 碎片注入面板（按类型分组：开头钩子/金句/痛点，点击插入）
12. `SettingsPage.tsx`: 设置页（DeepSeek API Key+采集配置+数据管理），复制自岗哥助手
13. 完成技能包编辑器和生成弹窗

**复用标注**:
- 🟡 skillpack_generator.py: 复制虾小构5种模板+AI生成逻辑，统一DeepSeek
- 🟡 deflavor.py: 参考岗哥助手deflavor.rs，Python重写
- ⛔ content_generator.py: 从头编写
- ⛔ knowledge.py API: 从头编写
- 🟡 CreatePage.tsx: 参考岗哥助手WriteContent.tsx
- 🟢 SettingsPage.tsx: 复制自岗哥助手
- ⚠️ WordGraph.tsx: 从头编写（无现成可搬）

---

#### T05: 路由集成 + 全局状态 + 交互联调 + 最终打磨

**任务ID**: T05
**任务名称**: 路由集成 + 交互联调 + 最终打磨
**优先级**: P0
**预估复杂度**: M
**依赖**: T02, T03, T04

**涉及文件**:
- `frontend/src/App.tsx` — 完善路由定义（所有页面路由+参数）
- `frontend/src/index.css` — 补充全局样式微调+动画
- `backend/main.py` — 确保所有路由注册+中间件配置
- `src-tauri/tauri.conf.json` — 最终窗口配置确认
- `src-tauri/src/lib.rs` — 启动时spawn FastAPI子进程
- `frontend/src/pages/HomePage.tsx` — 交互微调
- `frontend/src/pages/AccountPage.tsx` — Tab切换交互打磨
- `frontend/src/pages/BloggerPage.tsx` — 采集流程端到端测试
- `frontend/src/pages/BloggerDetailPage.tsx` — 详情页交互打磨
- `frontend/src/pages/BrainPage.tsx` — 搜索+图谱交互打磨
- `frontend/src/pages/CreatePage.tsx` — 生成+碎片注入端到端测试

**详细描述**:
1. 完善 `App.tsx` 路由定义：
   - `/` → HomePage（账号列表）
   - `/account/:aid` → AccountPage（左侧Tab导航框架）
   - `/account/:aid/blogger` → BloggerPage（AI员工列表）
   - `/account/:aid/blogger/:bid` → BloggerDetailPage（博主详情）
   - `/account/:aid/brain` → BrainPage（智慧大脑）
   - `/account/:aid/create` → CreatePage（创作台）
   - `/settings` → SettingsPage
2. Tauri集成：lib.rs 中 `setup()` 启动 FastAPI 子进程（`python backend/main.py`），确保前后端同时启动
3. 端到端联调：
   - 创建账号 → 进入账号 → 添加对标博主 → 采集 → 筛选 → 拆解 → 查看碎片
   - 生成技能包 → 创作台写文案 → 碎片注入 → 除AI味
   - 智慧大脑搜索 → 语义检索 → 词共现图谱交互
4. 交互打磨：
   - 所有loading状态（采集/拆解/生成文案的loading动画）
   - 错误处理（API错误Toast提示、网络断开提示）
   - 空状态引导（无账号/无博主/无碎片的友好提示）
   - 删除二次确认
5. 样式统一审查：确保浅色主题配色一致（bg-gray-50底 + bg-white卡片 + blue-600主操作 + purple-600 AI功能 + 语义着色）

**复用标注**:
- 🟡 App.tsx路由: 参考岗哥助手App.tsx结构

---

### 任务依赖图

```mermaid
graph TD
    T01[T01: 项目基础设施] --> T02[T02: 数据层+账号管理]
    T01 --> T03[T03: 博主管理+采集+拆解+分析]
    T01 --> T04[T04: 技能包+创作台+语义检索]
    T02 --> T05[T05: 路由集成+交互联调]
    T03 --> T05
    T04 --> T05
```

**说明**：T02/T03/T04 之间无强依赖，可以并行开发。T03和T04都依赖T01的项目骨架和T02的SeekDB数据层。

---

## 六、共享知识（跨文件约定）

### 6.1 API规范

| 约定 | 规范 |
|------|------|
| 响应格式 | 统一 `{code: int, data: T, message: str}`，code=0成功，code>0业务错误 |
| 错误码 | 1001=参数错误, 1002=资源不存在, 1003=采集失败, 1004=AI调用失败, 1005=数据库错误 |
| 分页格式 | `{items: [], total: int, page: int, size: int}` |
| 时间格式 | ISO 8601 UTC (`2026-05-22T12:00:00Z`) |
| 路由前缀 | 所有API路由以 `/api` 开头 |
| 账号隔离 | 所有数据API路径包含 `/accounts/{aid}/` 前缀 |
| 异步任务 | 返回 `{task_id: str}`，通过 `GET /api/tasks/{task_id}` 查询进度 |

### 6.2 数据库命名约定

| 约定 | 规范 |
|------|------|
| 全局数据库 | SQLite: `data/global.db`，存储账号元信息和全局配置 |
| 账号数据库 | SeekDB: `data/accounts/{account_id}/brain.db`，存储该账号所有数据 |
| 表名 | 小写下划线：`bloggers`, `articles`, `fragments`, `skill_packs`, `word_nodes`, `co_occurrences`, `filter_rules` |
| 主键 | `id` (UUID字符串) |
| 外键字段 | `{关联表名单数}_id`，如 `blogger_id`, `article_id` |
| 时间字段 | `created_at`, `updated_at` (ISO 8601字符串) |
| 布尔字段 | `is_` 前缀，如 `is_filtered`, `is_burst`, `is_active` |
| 向量字段 | SeekDB自动管理embedding，应用层不直接操作 |

### 6.3 前端组件命名约定

| 约定 | 规范 |
|------|------|
| 页面组件 | `{Name}Page.tsx`，放在 `src/pages/` |
| 业务组件 | 按功能域分目录：`components/account/`, `components/blogger/`, `components/brain/` 等 |
| 共享组件 | `components/shared/` |
| Hook | `use{Name}.ts`，放在 `src/hooks/` |
| 类型 | 按域分文件：`types/account.ts`, `types/blogger.ts` 等 |
| CSS | Tailwind原子类，浅色主题+语义着色，不使用CSS Modules |

### 6.4 状态管理方案

| 层级 | 方案 | 说明 |
|------|------|------|
| 全局状态 | React Context（如需要） | 仅用于主题、全局配置等极少数场景 |
| 页面状态 | useState + useReducer | 每个页面组件自管理状态 |
| 服务端状态 | 自定义Hooks（useAccounts等） | 每个Hook封装API调用+loading/error状态 |
| 不引入 | Redux/Zustand/Jotai | 项目规模不需要全局状态库 |

### 6.5 路由约定

| 路径 | 页面 | 说明 |
|------|------|------|
| `/` | HomePage | 首页：账号列表 |
| `/account/:aid` | AccountPage | 账号内主页（左侧Tab导航） |
| `/account/:aid/blogger` | BloggerPage | AI员工列表 |
| `/account/:aid/blogger/:bid` | BloggerDetailPage | 博主详情 |
| `/account/:aid/brain` | BrainPage | 智慧大脑 |
| `/account/:aid/create` | CreatePage | 创作台 |
| `/settings` | SettingsPage | 设置 |

### 6.6 配色方案（浅色主题 — 对齐岗哥助手wtaszx风格）

> **设计哲学**：冷静底色 + 语义着色 + 渐变魔法
> 大面积白灰打底，关键地方才用颜色突出，渐变只给AI"魔法时刻"

#### 6.6.1 基础色板

| 用途 | Tailwind类 | 说明 |
|------|-----------|------|
| 页面底色 | `bg-gray-50` (#F9FAFB) | 浅灰白，干净清爽 |
| 卡片底色 | `bg-white` (#FFFFFF) | 纯白卡片 |
| 卡片边框 | `border-gray-200` (#E5E7EB) | 轻边框 |
| 分隔线 | `divide-gray-100` (#F3F4F6) | 极浅分隔 |
| 页面标题 | `text-gray-800` | 深灰标题 |
| 正文文字 | `text-gray-700` | 主内容 |
| 描述文字 | `text-gray-500` | 副标题、描述 |
| 辅助文字 | `text-gray-400` | 时间戳、提示 |
| 禁用文字 | `text-gray-300` | 占位文字 |

#### 6.6.2 功能语义色（关键！颜色要突出）

| 功能 | 色系 | Tailwind类 | 心理暗示 |
|------|------|-----------|---------|
| 主操作按钮 | 🔵 蓝色 | `bg-blue-600` (#2563EB) | 确认、执行 |
| AI/技能包 | 🟣 紫色 | `bg-purple-600` (#9333EA) | 创造、智能 |
| 采集/保存/成功 | 🟢 绿色 | `bg-green-600` (#16A34A) / `bg-emerald-600` (#059669) | 安全、确认 |
| 提炼/生成 | 🟡 琥珀色 | `bg-amber-500` (#F59E0B) | 金色、提炼 |
| 删除/危险 | 🔴 红色 | `bg-red-500` (#EF4444) | 警告、破坏 |
| 调度/定时 | 🟣 紫罗兰 | `bg-violet-600` (#7C3AED) | 时间、节奏 |

#### 6.6.3 渐变（仅用于AI"魔法时刻"）

| 位置 | 渐变 | 用途 |
|------|------|------|
| Hero横幅 | `from-blue-600 via-purple-600 to-pink-500` | 视觉冲击入口 |
| AI灵感/选用按钮 | `from-purple-600 to-pink-600` | AI核心功能强调 |
| 步骤条默认 | `from-indigo-400 to-indigo-600` | 流程图标 |
| 步骤条运行中 | `from-amber-400 to-orange-500` | 运行状态脉冲 |
| 步骤条已完成 | `from-emerald-400 to-green-500` | 完成确认 |

#### 6.6.4 选中/激活态

| 元素 | 选中态 |
|------|--------|
| 侧边栏导航 | `bg-blue-50 text-blue-700 border-r-2 border-blue-600` |
| Tab切换 | `bg-blue-600 text-white`（vs未选`bg-gray-100 text-gray-600`） |
| 博主卡片选中 | `border-violet-400 shadow-md shadow-violet-100` |
| 技能包卡片选中 | `border-violet-400 bg-violet-50` |

#### 6.6.5 状态指示器

| 状态 | 样式 |
|------|------|
| 成功/已开通 | `border-emerald-200 bg-emerald-50 text-emerald-700` |
| 警告/待处理 | `border-amber-200 bg-amber-50 text-amber-700` |
| 错误/已过期 | `border-rose-200 bg-rose-50 text-rose-700` |
| 信息/待同步 | `border-blue-200 bg-blue-50 text-blue-700` |

#### 6.6.6 标签/徽章

| 类型 | 样式 |
|------|------|
| 领域标签 | `bg-amber-50 text-amber-600 text-xs rounded` |
| 关键词标签 | `bg-gray-100 text-gray-500 text-xs rounded` |
| 故事核标记 | `bg-amber-50 text-amber-600 text-xs rounded` 📖 |
| 爆款标题 | `bg-red-50 text-red-500 text-xs rounded` 🔥 |
| 推荐标记 | `bg-amber-500 text-white text-[10px] rounded-full font-medium` 推荐 |
| 默认标记 | `bg-purple-50 text-purple-600 text-xs rounded` 默认 |

#### 6.6.7 排版层次

| 层级 | 样式 | 字号 |
|------|------|------|
| 页面标题 | `text-2xl font-bold text-gray-800` | 24px |
| 区块标题 | `text-lg font-semibold text-gray-700` | 18px |
| 卡片名称 | `text-sm font-semibold text-gray-800` | 14px |
| 正文 | `text-sm text-gray-700` | 14px |
| 辅助文字 | `text-xs text-gray-500` | 12px |
| 微标签 | `text-[10px]` | 10px |

#### 6.6.8 关键原则

1. **大面积中性 + 局部彩色**：白灰为主，颜色只在决策点和交互元素上出现
2. **功能语义化**：不同功能区用不同色系，用户通过颜色直觉判断功能
3. **渐变克制**：只在AI/灵感相关界面使用，日常工作流界面保持安静
4. **Emoji增活力**：大量Emoji替代图标，自带色彩和跳动感
5. **留白呼吸**：统一 `p-6/p-8`、`gap-4`、`space-y-4`，不拥挤

### 6.7 端口约定

| 服务 | 端口 | 说明 |
|------|------|------|
| 前端 Vite dev | 5173 | Tauri dev模式加载 |
| 后端 FastAPI | 18082 | 本地HTTP API |

---

## 七、待明确事项

| # | 事项 | 影响范围 | 当前假设 | 需确认时间 |
|---|------|---------|---------|-----------|
| 1 | **SeekDB (pyseekdb) 的具体API和安装方式** | 整个数据层 | 假设pyseekdb提供类似SQLite的Python API，支持insert/query/vector_search/hybrid_search | T02开始前 |
| 2 | **ContextGem的碎片提取精度和速度** | 拆解引擎 | 假设每个视频拆解耗时3-5秒，10种碎片类型都能稳定提取 | T03开始前 |
| 3 | **抖音采集是否需要登录Cookie** | 采集引擎 | 首版假设无需Cookie直接采集，CloakBrowser反检测足够 | T03开始前 |
| 4 | **DeepSeek API并发限制具体值** | 生成引擎 | 假设3 RPM，请求间加300ms间隔 | T04开始前 |
| 5 | **词共现图谱的前端可视化方案** | 智慧大脑页面 | 假设用Canvas/SVG自绘力导向图，不引入d3等重型库 | T04开始前 |
| 6 | **Tauri 2 spawn FastAPI子进程的最佳实践** | 桌面壳 | 假设在lib.rs的setup中用Command::new启动python进程 | T05开始前 |
| 7 | **视频缩略图来源** | 视频卡片UI | 假设从抖音采集时获取缩略图URL，前端直接显示网络图片 | T03开始前 |
| 8 | **SeekDB单实例数据库大小上限** | 数据归档 | 假设单账号500MB以内无性能问题，暂不实现归档 | 后续迭代 |

---

*本文档为"账号智慧大脑"系统架构设计v1.0，随开发迭代持续更新。*
