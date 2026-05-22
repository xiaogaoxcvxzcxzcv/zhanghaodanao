# 真实内容闭环设计

日期：2026-05-22

## 目标

第一期目标是让账号智慧大脑从演示样本闭环跨到真实抖音内容闭环：

输入抖音博主主页链接后，系统自动采集博主作品，下载视频或音频，调用云端 ASR 获取完整口播/字幕文案，采集评论区高频反馈，基于真实文案拆解碎片、生成技能包，并让创作台使用技能包、碎片和评论洞察生成文章。

## 范围

本期包含：

- 迁移虾小构浏览器环境和抖音采集下载能力。
- 将虾小构 JSON 文件存储逻辑改接本项目账号隔离数据库。
- 新增视频下载后的云端 ASR 转写管道。
- 新增评论区采集、评论原文入库、评论高频词和痛点词分析。
- 新增持久化采集任务和单视频处理状态。
- 调整前端采集入口、进度弹窗、视频状态、评论洞察、ASR 设置和失败重试入口。
- 基于完整转写文案和评论洞察生成技能包，创作台可注入技能包、碎片和评论痛点。

本期不包含：

- SeekDB 全量替换。
- 本地 Whisper/faster-whisper 模型。
- 视频画面视觉分析。
- 自动发布。
- 多平台采集。
- 高级工作流编排。

## 架构

采用“迁移采集下载 + 新增云端 ASR 管道”的方案。

`D:\xiaoying\xiaxiaogou\backend\browser_env\` 作为浏览器采集底座迁移进本项目，路径前缀从 `.xiaxiaogou` 改为 `.zhanghaodanao`，并接入当前账号体系。

`D:\xiaoying\xiaxiaogou\backend\api\douyin.py` 不作为整文件路由迁移，而是抽出浏览器采集、视频详情提取、Cookie 刷新、视频下载、ffmpeg 工具、字段清洗和指标归一化等能力。旧项目里的 `_read/_write/_list`、`data/douyin_bloggers/*.json` 和手动样本导入逻辑不迁移。

新增服务模块：

- `backend/engines/collector/douyin_browser_collector.py`：调用浏览器环境，返回标准化博主和作品列表。
- `backend/engines/media/douyin_downloader.py`：下载视频或音频，复用虾小构下载逻辑，路径改为账号隔离目录。
- `backend/engines/transcription/base.py`：定义 ASR provider 接口和结果模型。
- `backend/engines/transcription/openai_compatible.py`：实现 OpenAI Whisper 兼容云端转写。
- `backend/engines/transcription/service.py`：定位媒体文件、抽音频、分片转写、合并结果、保存 transcript。
- `backend/engines/collector/douyin_comments.py`：打开视频详情页采集评论列表。
- `backend/engines/extractor/comment_analyzer.py`：从评论原文提取高频词、痛点词和问题句。
- `backend/services/real_collect_pipeline.py`：串起真实采集、下载、转写、评论、拆解、技能包生成。

## 数据模型

当前每个账号的 SQLite `brain.db` 继续作为第一期数据底座。新增迁移增强 `articles` 表，并新增评论和采集任务表。

### articles 增强字段

- `source_id`：抖音视频或作品 ID。
- `platform`：平台，第一期为 `douyin`。
- `transcript`：完整转写文案。
- `transcript_status`：`pending` / `skipped` / `transcribing` / `done` / `failed` / `low_quality`。
- `transcript_provider`：例如 `openai_compatible`。
- `transcript_model`：例如 `whisper-1` 或 `gpt-4o-transcribe`。
- `transcript_error`：转写失败原因。
- `download_status`：`pending` / `downloading` / `done` / `failed`。
- `download_error`：下载失败原因。
- `local_media_path`：本地视频路径。
- `local_audio_path`：抽取后的音频路径。
- `comment_status`：`pending` / `collecting` / `done` / `failed`。
- `comment_error`：评论采集失败原因。
- `comment_collected_at`：评论采集完成时间。
- `raw_meta`：原始采集 JSON。
- `collected_at`：作品采集时间。

`content` 的规则：

- ASR 成功时，`content = transcript`。
- 如果浏览器或平台能直接拿到字幕，`content = 字幕文本`。
- ASR 失败时，不用标题或描述冒充正文，`content` 保持空或旧值，并标记失败。

### comments 表

字段：

- `id`
- `article_id`
- `blogger_id`
- `platform_comment_id`
- `parent_comment_id`
- `author_name`
- `content`
- `like_count`
- `reply_count`
- `created_at_platform`
- `raw_meta`
- `collected_at`

唯一约束：

- `(article_id, platform_comment_id)`

当平台评论 ID 取不到时，用 `hash(article_id + author_name + content)` 作为 `platform_comment_id`。

### comment_terms 表

字段：

- `id`
- `blogger_id`
- `article_id`
- `term`
- `term_type`：`high_freq` / `pain_point` / `question_word`
- `frequency`
- `weight`
- `examples`：JSON 代表性评论片段
- `created_at`

`article_id` 为空时代表博主维度聚合；不为空时代表单视频洞察。

### collection_runs 表

字段：

- `id`
- `account_id`
- `blogger_id`
- `kind`：第一期为 `douyin_full_collect`
- `status`：`pending` / `running` / `done` / `failed` / `canceled`
- `stage`：`profile` / `videos` / `download` / `transcribe` / `comments` / `fragments` / `skillpack` / `done` / `failed`
- `progress`
- `message`
- `error`
- `input_url`
- `stats`：JSON
- `created_at`
- `updated_at`
- `finished_at`

### collection_run_items 表

字段：

- `id`
- `run_id`
- `article_id`
- `source_url`
- `download_status`
- `transcript_status`
- `comment_status`
- `fragment_status`
- `error`
- `updated_at`

## 文件存储

媒体和转写文件放在账号隔离目录：

```text
data/accounts/{account_id}/media/{blogger_id}/{article_id}/video.mp4
data/accounts/{account_id}/media/{blogger_id}/{article_id}/audio.mp3
data/accounts/{account_id}/media/{blogger_id}/{article_id}/transcript.txt
data/accounts/{account_id}/media/{blogger_id}/{article_id}/transcript.json
```

数据库保存路径、状态和索引，不把媒体二进制塞进 SQLite。

## 任务状态机

整次采集任务由 `collection_runs` 记录，单视频由 `collection_run_items` 记录。

阶段和进度：

```text
0%   pending       创建任务
5%   profile       打开博主主页，采集博主资料
15%  videos        采集作品列表
30%  download      下载视频或音频
55%  transcribe    云端 ASR 转写完整文案
70%  comments      采集评论区并分析高频词
85%  fragments     拆碎片、词频、词共现
95%  skillpack     生成默认技能包
100% done          完成
```

阶段内进度按视频数量计算。转写阶段示例：

```text
55% + (已转写视频数 / 需转写视频数) * 15%
```

单视频状态：

- `download_status`：`pending` / `running` / `done` / `failed` / `skipped`
- `transcript_status`：`pending` / `running` / `done` / `failed` / `skipped` / `low_quality`
- `comment_status`：`pending` / `running` / `done` / `failed` / `skipped`
- `fragment_status`：`pending` / `running` / `done` / `failed` / `skipped`

整次任务成功标准：

- 作品列表采集成功。
- 至少 1 条视频成功转写。
- 至少 1 条视频成功拆解碎片。
- 技能包生成成功。

整次任务失败标准：

- 博主主页打不开。
- 没有采集到任何作品。
- 所有视频下载失败。
- 所有视频转写失败。
- 数据库写入失败。
- 用户取消任务。

个别视频失败不让整次任务失败。任务完成时保留 `stats.failed_items`，前端展示“部分失败，可重试”。

## 云端 ASR

第一期 ASR 使用云端 API，不引入本地模型。默认实现 OpenAI Whisper 兼容接口。

统一接口：

```python
class TranscriptionProvider:
    def transcribe(self, audio_path: Path, language: str = "zh") -> TranscriptionResult:
        ...
```

`TranscriptionResult` 字段：

- `text`
- `segments`
- `duration_sec`
- `provider`
- `model`
- `raw`

OpenAI 兼容请求：

```text
POST {api_base}/audio/transcriptions
Authorization: Bearer <api_key>
model: whisper-1 或 gpt-4o-transcribe
file: audio
language: zh
response_format: verbose_json
```

设置项：

- `asr_provider`
- `asr_api_key`
- `asr_base_url`
- `asr_model`
- `asr_language`
- `asr_max_file_mb`

默认值：

- `asr_provider = openai_compatible`
- `asr_base_url = https://api.openai.com/v1`
- `asr_model = whisper-1`
- `asr_language = zh`
- `asr_max_file_mb = 24`

音频抽取命令：

```text
ffmpeg -y -i video.mp4 -vn -ac 1 -ar 16000 -b:a 64k audio.mp3
```

当音频超过云端限制时，按固定时长切片，第一期每片 10 分钟。转写完成后按顺序合并。

质量校验：

- 文本长度小于 30 字，标记 `low_quality`。
- 重复字符或乱码比例过高，标记 `low_quality`。
- 视频时长大于 60 秒但 transcript 极短，标记 `low_quality`。

低质量文本不参与默认技能包训练，用户可以手动允许。

ASR 并发第一期限制为 1 或 2，避免 API 限流。

## 评论区采集和分析

评论采集是视频处理阶段的一部分。

浏览器环境新增动作：

```text
extract_video_comments
```

输入：

- `url`
- `limit`
- `sort_mode`：`hot` / `latest`

输出标准：

```json
[
  {
    "platform_comment_id": "comment id",
    "author_name": "author",
    "content": "comment text",
    "like_count": 0,
    "reply_count": 0,
    "created_at_platform": "",
    "raw": {}
  }
]
```

默认采集策略：

- 普通视频最多 100 条评论。
- 爆款视频最多 300 条评论。
- 低互动视频最多 30 条评论。

设置项：

- `comment_limit_default = 100`
- `comment_limit_burst = 300`
- `comment_limit_low_engagement = 30`

评论分析流程：

```text
comments
  -> 清洗短评论、表情和无意义词
  -> jieba 分词
  -> 高频词统计
  -> 规则识别痛点词
  -> 规则识别问题句
  -> 写入 comment_terms
  -> 聚合单视频维度和博主维度
```

评论失败不阻塞视频文案闭环。视频下载和转写成功、评论失败时，视频仍可进入拆解和技能包生成。评论失败记录 `comment_status = failed`，可单独重试。

## 技能包生成

技能包生成不再使用样本文案。默认参与训练的数据：

- 点赞最高。
- 转写成功。
- 未筛除。
- 非 `low_quality`。
- 默认前 20 条视频。

提示词输入分三层：

1. 高点赞视频完整文案，用来学习表达方式和内容结构。
2. 视频碎片，用来学习钩子、金句、冲突、观点。
3. 评论高频词、痛点词和问题句，用来学习用户需求和选题方向。

技能包页面显示：

- 参与训练的视频数。
- 完整转写字数。
- 评论洞察词数。
- 高频问题句数量。

用户可以手动调整参与技能包的视频。

## 前端交互

### 添加博主

添加博主弹窗字段：

- 博主主页链接。
- 浏览器账号或登录环境。
- 是否采集全部作品。
- 最大作品数：不限制 / 100 / 300 / 自定义。
- 评论采集数量。
- 是否自动生成默认技能包。
- 开始采集。

### 采集进度

进度弹窗展示：

```text
正在采集：某某博主
当前阶段：云端转写视频文案
总进度：58%

作品：已发现 126 条
下载：42 / 126
转写：31 / 126
评论：18 / 126
拆解：24 / 126
失败：5 条
```

阶段展示：

- 采集作品列表
- 下载视频
- 语音转文字
- 评论区采集
- 碎片拆解
- 技能包生成

失败时展示具体原因和失败视频。

### 视频列表

每条视频显示：

- 已下载
- 转写成功
- 评论已采集
- 已拆解
- 参与技能包

失败时提供：

- 重试下载
- 重试转写
- 重试评论
- 重试拆解

### 评论洞察

博主详情页新增“评论洞察”区域或 Tab：

- 评论高频词 TOP20。
- 痛点词 TOP20。
- 高频问题句。
- 代表性评论。

### 创作台

创作台选择技能包后，可注入：

- 技能包风格。
- 相关碎片。
- 评论痛点。
- 评论问题句。

生成提示词结构：

- 用技能包控制写法。
- 用碎片补钩子、金句、观点。
- 用评论痛点决定选题和用户语言。

### 设置页

设置页新增 ASR 配置：

- ASR 服务商。
- API Base URL。
- API Key。
- 模型。
- 语言。
- 测试连接。

第一期服务商为 OpenAI Whisper 兼容。

## API 设计

新增或调整接口：

- `POST /api/v1/accounts/{aid}/bloggers/collect-real`：创建真实采集任务。
- `GET /api/v1/accounts/{aid}/collection-runs/{run_id}`：查询任务详情。
- `GET /api/v1/accounts/{aid}/collection-runs/{run_id}/items`：查询单视频状态。
- `POST /api/v1/accounts/{aid}/collection-runs/{run_id}/retry-failed`：重试失败项。
- `POST /api/v1/accounts/{aid}/articles/{article_id}/retry-download`：重试下载。
- `POST /api/v1/accounts/{aid}/articles/{article_id}/retry-transcript`：重试转写。
- `POST /api/v1/accounts/{aid}/articles/{article_id}/retry-comments`：重试评论。
- `GET /api/v1/accounts/{aid}/bloggers/{blogger_id}/comment-terms`：获取博主评论洞察。
- `GET /api/v1/accounts/{aid}/articles/{article_id}/comments`：获取视频评论。
- `GET /api/v1/accounts/{aid}/articles/{article_id}/comment-terms`：获取视频评论洞察。
- `PUT /api/v1/settings`：扩展 ASR 和评论采集设置。
- `POST /api/v1/settings/test-asr`：测试 ASR 配置。

## 错误处理和恢复

- 个别视频失败不让整次任务失败。
- 下载、转写、评论、拆解都可单独重试。
- 应用重启后，未完成的 `running` 任务标记为 `failed`，错误为“应用关闭导致任务中断，可重试失败项”。
- ASR 失败不写假正文。
- 评论失败不阻塞文案拆解和技能包。
- 数据库写入失败让整次任务失败，并保留错误。
- 登录态失效时，任务进入失败或部分失败，前端提示重新打开浏览器登录环境。

## 测试策略

后端测试：

- 数据库迁移测试：旧 `brain.db` 能新增字段和新表。
- 文章内容规则测试：ASR 失败时不把标题写入 `content`。
- ASR provider 测试：模拟 OpenAI 兼容响应，验证 transcript 入库和文件保存。
- 音频抽取测试：在 ffmpeg 缺失时返回清晰错误。
- 评论入库测试：重复评论不会重复插入。
- 评论分析测试：高频词、痛点词、问题句能生成 `comment_terms`。
- 任务状态测试：单视频失败不导致整次任务失败；所有视频转写失败时整次任务失败。
- 重试测试：只重试失败项，不重复处理成功项。

前端测试：

- 添加博主弹窗能提交真实采集任务。
- 进度弹窗能展示阶段、数量和失败原因。
- 视频列表能展示下载、转写、评论、拆解状态。
- 评论洞察能展示高频词和代表评论。
- 设置页能保存并测试 ASR 配置。

手动验收：

1. 输入一个真实抖音博主主页链接。
2. 系统采集到作品列表。
3. 系统下载至少一批真实视频。
4. 系统调用云端 ASR 得到完整文案。
5. `Article.content` 不再是标题或描述占位。
6. 系统采集评论区并生成评论高频词。
7. 系统基于转写文案拆出碎片。
8. 系统基于转写文案和评论洞察生成技能包。
9. 创作台能使用该技能包生成文章。
10. 失败视频可以单独重试。
11. 应用重启后能看到历史任务和失败原因。

## 决策记录

- 第一阶段优先做真实内容闭环，不先做 SeekDB 全量替换。
- 采集和下载复用虾小构能力，但不复用它的 JSON 文件存储。
- 完整视频文案是硬要求，标题和描述不能冒充正文。
- ASR 使用云端 API，第一期实现 OpenAI Whisper 兼容。
- 评论区高频词纳入第一期，作为用户反馈层。
- 评论失败不阻塞主链路，但必须可重试。
