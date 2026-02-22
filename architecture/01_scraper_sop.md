# SOP 01 — 抓取器规范 (Scraper SOP)

**层级**: Layer 1 — Architecture  
**版本**: v1.0 | **最后更新**: 2026-02-22

---

## 目标

定义所有 `tools/scraper_*.py` 脚本的标准行为，确保输出数据符合 `gemini.md` §6.1 中定义的 `RawScrapedItem` JSON Schema。

---

## 输入

| 参数 | 类型 | 描述 |
|------|------|------|
| 无（各脚本自包含） | — | 抓取目标 URL 硬编码于脚本内，可通过常量修改 |

## 输出

- 写入路径：`.tmp/{source_type}_raw.json`
- 格式：`RawScrapedItem[]`（JSON 数组）

---

## HackerNews 抓取逻辑

1. 调用 `GET https://hacker-news.firebaseio.com/v0/topstories.json` 获取 Top 500 ID
2. 取前 **100 个** ID，批量调用 `GET https://hacker-news.firebaseio.com/v0/item/{id}.json`
3. **过滤条件**：标题或 URL 包含以下关键词（不区分大小写）：
   - `ai`, `llm`, `gpt`, `claude`, `gemini`, `ml`, `machine learning`, `artificial intelligence`, `openai`, `anthropic`, `deepmind`, `neural`, `transformer`
4. **字段映射**：

   | HN 字段 | Schema 字段 | 备注 |
   |---------|------------|------|
   | `title` | `title` | 直接映射 |
   | `url` | `url` | 若为空（Ask HN/Show HN），拼接 `https://news.ycombinator.com/item?id={id}` |
   | `by` | `author` | 直接映射 |
   | `score` | `score` | 直接映射 |
   | `time` | `published_at` | Unix timestamp → ISO 8601 |
   | — | `source_type` | 固定值 `"hackernews"` |
   | — | `summary` | `null`（HN 无摘要） |
   | — | `scraped_at` | `datetime.utcnow().isoformat()` |

5. 请求之间**不需要**延迟（HN API 无速率限制）

---

## RSS 抓取逻辑

**目标 Feed**：
- TechCrunch AI: `https://techcrunch.com/category/artificial-intelligence/feed/`
- VentureBeat AI: `https://venturebeat.com/category/ai/feed/`

1. 使用 `feedparser` 库解析 RSS
2. 取每个 Feed 的最新 **20 条**条目
3. **字段映射**：

   | RSS 字段 | Schema 字段 | 备注 |
   |---------|------------|------|
   | `entry.title` | `title` | 直接映射 |
   | `entry.link` | `url` | 直接映射 |
   | `entry.summary` / `entry.description` | `summary` | 去除 HTML 标签 |
   | `entry.author` | `author` | 直接映射，可能为空 |
   | `entry.published` | `published_at` | feedparser 自动解析 |
   | — | `source_type` | `"rss_techcrunch"` 或 `"rss_venturebeat"` |
   | — | `scraped_at` | `datetime.utcnow().isoformat()` |

---

## 错误处理规则

| 错误类型 | 处理方式 |
|---------|---------|
| HTTP 超时 | 重试最多 **3 次**，间隔 5 秒 |
| HTTP 4xx | 记录错误，跳过该条目，继续 |
| HTTP 5xx | 重试最多 **3 次**，间隔 10 秒 |
| 字段缺失 | 设为 `null`，不抛出异常 |
| URL 重复 | 允许写入 `.tmp/`，由 `db_writer.py` 去重 |

---

## 边缘案例

- URL 标准化：去除 UTM 参数（`?utm_*`）
- 标题清洗：去除首尾空白，替换多余空格
- Summary 最大长度：截断至 **500 字符**
