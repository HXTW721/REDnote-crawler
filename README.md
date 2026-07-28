# REDnote-crawler 📕

小红书热帖爬虫与分析工具。按关键词搜索小红书，自动爬取热帖内容、图片、评论，支持数据查询导出与 LLM 智能内容分析。

## ✨ 功能特性

- 🔍 **关键词搜索**：按关键词搜索小红书，自动筛选"图文"频道 + "最多评论"排序
- 📄 **详情爬取**：爬取帖子标题、正文、图片、评论、话题标签、互动数据
- 🖼️ **图片存储**：图片自动上传到 MinIO 对象存储，生成可访问 URL
- 💾 **结构化存储**：MySQL 5 表（关键词/帖子/图片/话题/评论），关系完整
- 📊 **数据导出**：支持 CSV / JSON 格式导出爬取结果
- 📈 **统计分析**：自动计算帖子总数、平均互动、点赞分布、TOP 作者、时段分布
- 🤖 **LLM 内容分析**：集成 GLM-4.7-Flash，支持内容总结、关键词提取、情感分析、趋势洞察
- ⏭️ **增量爬取**：24h 内已爬过的帖子自动跳过，避免重复下载
- 🔐 **安全配置**：凭据通过 `.env` 环境变量管理，无硬编码密码

## 🏗️ 项目结构

```
REDnote-crawler/
├── crawl_api.py              # Flask REST API（爬取/查询/导出/分析/登录）
├── xiaohongshu2.py           # 搜索模块：按关键词搜索，提取帖子链接
├── xiaohongshu4.py           # 登录模块：浏览器扫码登录，保存 cookie
├── xiaohongshu5.py           # 详情模块：爬取帖子内容/图片/评论/话题
├── storage_utils.py          # 存储层：MySQL CRUD + MinIO 图片上传
├── create_tables.sql         # MySQL 建表语句
├── requirements.txt          # Python 依赖
├── .env.example              # 环境变量模板
├── .gitignore
├── project.yml               # 项目元数据（个人 Agent 系统用）
└── notes.md                  # 项目笔记
```

## 🚀 快速开始

### 环境要求

- Python 3.9+
- MySQL 8.0+
- MinIO（可选，不使用图片存储可跳过）
- Google Chrome（Playwright 浏览器自动化）

### 1. 安装依赖

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 填入真实值：

```ini
# MySQL 配置
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=xiaohongshu_crawl

# MinIO 配置
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=your_minio_key
MINIO_SECRET_KEY=your_minio_secret

# LLM 分析（可选，不配置则 LLM 分析不可用）
ZHIPU_API_KEY=your_zhipu_api_key
```

### 3. 初始化数据库

```bash
mysql -u root -p < create_tables.sql
```

### 4. 启动 API 服务

```bash
python crawl_api.py
```

服务默认运行在 `http://localhost:5000`。

### 5. 登录小红书

```bash
# 方式一：通过 API
curl http://localhost:5000/api/crawl/login

# 方式二：直接运行登录脚本
python xiaohongshu4.py
```

浏览器弹出后，扫码登录。登录成功后 cookie 自动保存到 `xiaohongshu_state.json`。

### 6. 开始爬取

```bash
curl -X POST http://localhost:5000/api/crawl/task \
  -H "Content-Type: application/json" \
  -d '{"keywords": ["美食探店", "旅行攻略"]}'
```

## 📖 API 文档

### 爬取任务

```bash
POST /api/crawl/task
Content-Type: application/json

{"keywords": ["美食", "旅行", "美妆"]}
```

### 查询结果

```bash
GET /api/crawl/result?keyword=美食
```

### 数据导出

```bash
# CSV 导出（下载文件）
GET /api/crawl/export?keyword=美食&format=csv

# JSON 导出
GET /api/crawl/export?keyword=美食&format=json
```

### 统计分析

```bash
GET /api/analyze/stats?keyword=美食
```

返回示例：
```json
{
  "keyword": "美食",
  "stats": {
    "total_posts": 25,
    "avg_likes": 342.5,
    "avg_comments": 28.3,
    "top_authors": [...],
    "like_distribution": [...],
    "hour_distribution": [...]
  }
}
```

### LLM 内容分析

```bash
POST /api/analyze/llm
Content-Type: application/json

{
  "keyword": "美食",
  "analysis_type": "all",
  "max_posts": 10
}
```

`analysis_type` 可选值：`summary`（总结）、`keywords`（关键词）、`sentiment`（情感）、`trend`（趋势）、`all`（综合分析）

### 登录

```bash
GET /api/crawl/login
```

## 🛠️ 技术栈

| 组件 | 技术 | 用途 |
|------|------|------|
| 爬虫引擎 | Playwright | 浏览器自动化，绕过反爬虫 |
| API 框架 | Flask | REST API 服务 |
| 结构化存储 | MySQL | 关键词/帖子/图片/话题/评论 |
| 对象存储 | MinIO | 图片文件存储 |
| LLM 分析 | GLM-4.7-Flash | 内容总结/关键词/情感/趋势分析 |
| 配置管理 | python-dotenv | 环境变量加载 |

## ⚠️ 注意事项

1. **登录态过期**：Cookie 有效期有限，过期后需重新登录
2. **反爬虫风险**：请合理控制爬取频率，避免触发小红书反爬机制
3. **页面结构变化**：Playwright 选择器依赖小红书 DOM 结构，页面改版后需更新
4. **图片防盗链**：部分图片可能有 Referer 校验，MinIO 存储时需注意
5. **仅供学习**：请遵守相关法律法规，仅用于个人学习和研究

## 📄 许可证

MIT License
