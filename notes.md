# REDnote-crawler 笔记

> 配合 project.yml；ProjectScanner 将本文按 `##` 节切入 ma_chunk（向量层）。

## 一句话简介

REDnote-crawler 是一个**小红书热帖爬虫与分析工具**：按关键词搜索小红书，自动爬取热帖内容、图片、评论，存入 MySQL + MinIO，提供 REST API 查询导出，并支持 LLM 智能内容分析。一句话：**按关键词搜小红书、爬内容、存数据、分析趋势的一站式工具**。

## 整体架构

三层结构，自上而下：

- **API 层（crawl_api.py）**：Flask REST API，六个端点覆盖爬取触发、结果查询、数据导出、统计分析、LLM 内容分析、登录管理。SSE 无需，同步请求/响应即可。
- **爬虫层（xiaohongshu2/4/5.py）**：Playwright 浏览器自动化三步走——登录（人工扫码存 cookie）→ 搜索（筛选图文+最多评论，提取帖子链接）→ 详情爬取（内容/图片/评论/话题）。
- **存储层（storage_utils.py）**：MySQL 5 表（keywords/posts/images/topics/comments）+ MinIO 图片对象存储。凭据通过 .env 加载，无硬编码。

## 数据模型

### 核心实体关系

```
关键词 (keywords) ──1:N──▶ 帖子 (posts) ──1:N──▶ 图片 (images)
                            │
                            ├──N:M──▶ 话题 (topics)
                            │
                            └──1:N──▶ 评论 (comments)
```

### 帖子表关键字段
| 字段 | 说明 |
|------|------|
| title | 帖子标题 |
| content | 帖子正文 |
| likes_count | 点赞数 |
| comments_count | 评论数 |
| collections_count | 收藏数 |
| author | 作者昵称 |
| post_url | 帖子唯一 URL（去重依据） |
| publish_time | 发布时间 |
| crawl_time | 爬取时间 |

### 图片存储
- MinIO 桶 `xiaohongshu-images`，UUID 命名防冲突
- MinIO URL 存 `images.image_url`，通过 API 查询时附带

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/crawl/task` | 创建爬取任务，传关键词列表 |
| GET | `/api/crawl/keywords` | 获取所有已爬关键词 |
| GET | `/api/crawl/result?keyword=美食` | 查询指定关键词的爬取结果 |
| GET | `/api/crawl/export?keyword=美食&format=csv` | 导出数据（CSV/JSON） |
| GET | `/api/analyze/stats?keyword=美食` | 基础统计分析（帖子数/互动/作者/时间分布） |
| POST | `/api/analyze/llm` | LLM 内容分析（summary/keywords/sentiment/trend/all） |
| GET | `/api/crawl/login` | 打开浏览器让用户扫码登录小红书 |

## LLM 内容分析

使用 GLM-4.7-Flash（智谱，OpenAI 兼容端点）对爬取内容进行智能分析，支持四种分析维度：

| 分析类型 | 说明 | 典型输出 |
|---------|------|---------|
| summary | 内容总结 | 概括帖子主要内容、常见主题和整体趋势 |
| keywords | 关键词提取 | 按重要性排序的核心关键词和话题标签 |
| sentiment | 情感分析 | 用户对话题的整体态度（正面/负面/中性） |
| trend | 趋势洞察 | 当前热门方向、用户关注点、潜在机会 |
| all | 综合分析 | 以上四个维度结构化输出 |

调用方式：`POST /api/analyze/llm`，请求体指定 `keyword` 和 `analysis_type`。

## 难点与坑

1. **Playwright 反爬虫**：小红书有反自动化检测，需设置 `--disable-blink-features=AutomationControlled` 参数和合理 User-Agent，否则会被识别为爬虫。
2. **登录态过期**：cookie 有效期有限，过期后需重新扫码登录。`xiaohongshu_state.json` 含敏感信息，已加入 `.gitignore`。
3. **页面结构变化**：Playwright 选择器（`.swiper-slide .note-slider-img` 等）高度依赖小红书当前 DOM 结构，页面改版后需同步更新。
4. **评论表不存在**：初始 `create_tables.sql` 漏了 `comments` 表，导致保存评论时报错中断图片上传。已在 `save_comments()` 加表存在性检查和异常兜底。
5. **同步阻塞**：Flask + 同步 Playwright 导致爬取期间 API 线程阻塞，大量关键词爬取建议通过异步任务队列执行。
6. **图片反爬**：小红书图片 URL 有时效性或 Referer 校验，MinIO 上传前需验证图片数据是否有效。

## 收获

- Playwright 浏览器自动化实战：登录态管理、反爬虫绕过、页面元素等待与交互
- 爬虫数据管道设计：搜索→详情→结构化存储→图片对象存储 全链路
- Flask REST API 设计：爬取任务、数据查询、导出、分析一体化接口
- MinIO 对象存储集成：图片上传、URL 管理、桶策略配置
- LLM 内容分析集成：GLM-4.7-Flash 对爬取内容的结构化分析
- 增量爬取策略：基于爬取时间戳的去重判断，避免重复下载
- 安全实践：凭据从硬编码迁移到 .env 环境变量

## 简历亮点与关键词

REDnote-crawler 关键词：Python · Playwright · 爬虫 · Flask · MySQL · MinIO · GLM LLM · REST API · 数据分析

简历一行版："基于 Playwright 浏览器自动化的小红书热帖爬虫与分析工具，Flask REST API 覆盖爬取/查询/导出/分析全链路，集成 GLM-4.7-Flash 进行内容总结与趋势洞察，MySQL + MinIO 双层存储。"