# gemini.md — 项目宪章 (Project Constitution)

**项目代号**: 20260222-Scraper  
**协议**: B.L.A.S.T. + A.N.T. 三层架构  
**状态**: � Phase 1 已锁定（2026-02-22）

> ⚠️ **宪章即法律**。任何架构变更、模式变更、规则变更，必须先更新此文件，才能更新代码。

---

## 1. 项目目标（North Star）

**构建一个每 24 小时自动更新的 AI 新闻 + Reddit 热帖数据看板。**

- 自动抓取 AI 相关新闻网站和 Reddit 热门帖子
- 数据持久化到 Supabase 数据库
- 提供深色赛博朋克风格的前端看板
- 用户可对文章执行：❤️ 收藏 / 🗑️ 删除

---

## 2. 外部集成（Integrations）

| 服务名 | 用途 | API Key 状态 |
|--------|------|-------------|
| Supabase | 数据库（PostgreSQL）+ REST API | ⬜ 待配置 |
| Reddit API (PRAW) | 抓取 Reddit 热帖 | ⬜ 待配置 |
| HackerNews API | 抓取 HN AI 相关内容（无需 Key）| ✅ 公开 API |
| RSS Feeds | AI 新闻（TechCrunch AI、VentureBeat AI 等）| ✅ 无需 Key |

**Phase 1 范围**：优先构建网页抓取器（HackerNews + RSS），Supabase 连接在 Phase 2 验证。

---

## 3. 数据来源（Source of Truth）

**主数据源 (Supabase PostgreSQL)**  
- 所有抓取数据写入 Supabase，看板从 Supabase 读取
- `.tmp/` 存储抓取中间文件（原始 JSON，临时性）

**抓取目标列表**:
- `https://hacker-news.firebaseio.com/v0/` — HackerNews 官方 API
- `https://www.reddit.com/r/artificial/top.json` — Reddit r/artificial
- `https://www.reddit.com/r/MachineLearning/top.json` — Reddit r/MachineLearning
- `https://www.reddit.com/r/LocalLLaMA/top.json` — Reddit r/LocalLLaMA
- RSS: TechCrunch AI / VentureBeat AI

---

## 4. 输出负载（Delivery Payload）

- **载体**: 本地 Flask Web 服务器 → 赛博朋克风格 HTML 看板
- **更新频率**: 每 24 小时自动触发一次抓取（Windows Task Scheduler 或 Python `schedule` 库）
- **用户交互**:
  - ❤️ 收藏文章 → 更新 Supabase `is_favorited = true`
  - 🗑️ 删除文章 → 更新 Supabase `is_deleted = true`（软删除）
- **最终完成标准**: 数据成功写入 Supabase，看板正确展示并可交互

---

## 5. 行为规则（Behavioral Rules）

| 规则 | 描述 |
|------|------|
| 🎨 风格 | 深色赛博朋克：黑底 + 霓虹青/紫/粉 配色，Glitch 效果 |
| 📐 数据结构 | 所有数据模式必须使用 JSON Schema 格式定义 |
| 🔄 去重规则 | 以 `url` 字段为唯一键，不重复插入相同 URL |
| 🗑️ 软删除 | 删除操作设 `is_deleted=true`，不物理删除数据库记录 |
| ⏱️ 频率限制 | Reddit API 请求间隔 ≥ 2 秒，避免触发限流 |
| 🚫 禁止硬编码 | 所有密钥必须存储在 `.env`，严禁出现在代码中 |
| 📁 中间文件 | 所有临时数据存储在 `.tmp/`，不得提交到版本控制 |

---

## 6. 数据模式（Data Schema）— 核心 ⚠️

> ✅ **编码解锁**: 以下数据模式已定义，可以开始在 `tools/` 中编写脚本。

### 6.1 原始抓取数据（Input — 临时存储于 .tmp/）

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "RawScrapedItem",
  "type": "object",
  "required": ["url", "title", "source_type", "scraped_at"],
  "properties": {
    "url":          { "type": "string", "format": "uri" },
    "title":        { "type": "string" },
    "summary":      { "type": ["string", "null"] },
    "thumbnail_url":{ "type": ["string", "null"], "format": "uri" },
    "author":       { "type": ["string", "null"] },
    "source_type":  { "type": "string", "enum": ["hackernews", "reddit", "rss_techcrunch", "rss_venturebeat"] },
    "subreddit":    { "type": ["string", "null"], "description": "仅 Reddit 来源填写" },
    "score":        { "type": ["integer", "null"], "description": "Reddit 点赞数或 HN 分数" },
    "published_at": { "type": ["string", "null"], "format": "date-time" },
    "scraped_at":   { "type": "string", "format": "date-time" }
  }
}
```

### 6.2 Supabase 数据库记录（Output — 持久化）

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "ArticleRecord",
  "type": "object",
  "required": ["id", "url", "title", "source_type", "scraped_at", "is_favorited", "is_deleted"],
  "properties": {
    "id":            { "type": "string", "format": "uuid", "description": "Supabase 自动生成" },
    "url":           { "type": "string", "format": "uri", "description": "唯一键，用于去重" },
    "title":         { "type": "string" },
    "summary":       { "type": ["string", "null"] },
    "thumbnail_url": { "type": ["string", "null"] },
    "author":        { "type": ["string", "null"] },
    "source_type":   { "type": "string", "enum": ["hackernews", "reddit", "rss_techcrunch", "rss_venturebeat"] },
    "subreddit":     { "type": ["string", "null"] },
    "score":         { "type": ["integer", "null"] },
    "published_at":  { "type": ["string", "null"], "format": "date-time" },
    "scraped_at":    { "type": "string", "format": "date-time" },
    "is_favorited":  { "type": "boolean", "default": false },
    "is_deleted":    { "type": "boolean", "default": false, "description": "软删除标记" }
  }
}
```

### 6.3 Supabase 建表 SQL

```sql
CREATE TABLE articles (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  url           TEXT UNIQUE NOT NULL,
  title         TEXT NOT NULL,
  summary       TEXT,
  thumbnail_url TEXT,
  author        TEXT,
  source_type   TEXT NOT NULL CHECK (source_type IN ('hackernews','reddit','rss_techcrunch','rss_venturebeat')),
  subreddit     TEXT,
  score         INTEGER,
  published_at  TIMESTAMPTZ,
  scraped_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  is_favorited  BOOLEAN NOT NULL DEFAULT FALSE,
  is_deleted    BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_articles_scraped_at ON articles(scraped_at DESC);
CREATE INDEX idx_articles_favorited ON articles(is_favorited) WHERE is_favorited = TRUE;
```

---

## 7. 架构不变量（Architectural Invariants）

- **Layer 1 (architecture/)**: 所有业务逻辑必须先写 SOP Markdown，才能写代码
- **Layer 2 (Navigation)**: 领航层负责路由，不执行复杂业务逻辑
- **Layer 3 (tools/)**: 所有脚本必须是原子性、可独立测试的
- **环境变量**: 所有密钥存储在 `.env`，严禁硬编码
- **中间文件**: 所有临时数据存储在 `.tmp/`
- **去重**: 以 `url` 作为唯一约束，数据库层面强制执行
- **完成标准**: 只有当 Payload 到达 Supabase 且看板正常显示，项目才算"完成"

---

## 8. 文件结构

```
e:\AI\claude\20260222-Scraper\
├── gemini.md                  # 项目宪章（本文件）
├── task_plan.md               # 任务计划与检查清单
├── findings.md                # 研究发现与约束
├── progress.md                # 进度日志与错误记录
├── .env                       # API 密钥（Phase 2 验证）
├── .env.example               # 密钥模板（可提交）
├── architecture/              # Layer 1: 技术 SOP
│   ├── 01_scraper_sop.md      # 抓取器规范
│   ├── 02_database_sop.md     # 数据库操作规范
│   └── 03_dashboard_sop.md    # 看板规范
├── tools/                     # Layer 3: Python 脚本
│   ├── scraper_hackernews.py  # HackerNews 抓取器
│   ├── scraper_reddit.py      # Reddit 抓取器
│   ├── scraper_rss.py         # RSS 抓取器
│   ├── db_writer.py           # Supabase 写入器
│   └── scheduler.py           # 定时调度器
├── dashboard/                 # 前端看板
│   ├── app.py                 # Flask 服务器
│   ├── static/                # CSS / JS
│   └── templates/             # HTML 模板
└── .tmp/                      # 临时工作台（不提交）
```

---

## 9. 维护日志（Maintenance Log）

| 日期 | 变更内容 | 操作人 |
|------|---------|--------|
| 2026-02-22 | 初始化项目宪章 | System Pilot |
| 2026-02-22 | Phase 1 完成：填入 Discovery 答案，锁定数据模式 | System Pilot |
| 2026-02-23 | Phase 5 部署完成：配置本地静默触发调度器脚本 (`run_hidden.vbs`) | System Pilot |
