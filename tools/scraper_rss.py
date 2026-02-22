"""
scraper_rss.py — RSS Feed 抓取器（TechCrunch AI + VentureBeat AI）
Layer 3: 原子性工具脚本
遵循 architecture/01_scraper_sop.md 规范
"""
import json
import os
import re
import time
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

try:
    import feedparser
except ImportError:
    print("❌ 缺少 feedparser，请运行：pip install feedparser")
    exit(1)

# ── 配置常量 ──────────────────────────────────────────
RSS_FEEDS = [
    {
        "name": "TechCrunch AI",
        "source_type": "rss_techcrunch",
        "url": "https://techcrunch.com/category/artificial-intelligence/feed/",
        "max_items": 20,
    },
    {
        "name": "VentureBeat AI",
        "source_type": "rss_venturebeat",
        "url": "https://venturebeat.com/category/ai/feed/",
        "max_items": 20,
    },
]
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "..", ".tmp", "rss_raw.json")
MAX_SUMMARY_LENGTH = 500

# ── 工具函数 ──────────────────────────────────────────
def strip_html(text: str) -> str:
    """移除 HTML 标签"""
    if not text:
        return None
    clean = re.sub(r"<[^>]+>", "", text)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean[:MAX_SUMMARY_LENGTH] if clean else None

def parse_date(entry) -> str | None:
    """解析多种 RSS 日期格式 → ISO 8601"""
    try:
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            dt = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
            return dt.isoformat()
        if hasattr(entry, "published") and entry.published:
            dt = parsedate_to_datetime(entry.published)
            return dt.isoformat()
    except Exception:
        pass
    return None

def normalize_url(url: str) -> str:
    """移除 UTM 追踪参数"""
    if not url:
        return url
    import urllib.parse
    parsed = urllib.parse.urlparse(url)
    params = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
    clean = {k: v for k, v in params.items() if not k.startswith("utm_")}
    return urllib.parse.urlunparse(
        parsed._replace(query=urllib.parse.urlencode(clean, doseq=True))
    )

def scrape_feed(feed_config: dict, scraped_at: str) -> list[dict]:
    """抓取单个 RSS Feed"""
    name = feed_config["name"]
    source_type = feed_config["source_type"]
    url = feed_config["url"]
    max_items = feed_config["max_items"]

    print(f"\n📡 [{name}] 正在抓取...")

    # feedparser 支持通过 request_headers 设置 User-Agent
    for attempt in range(3):
        try:
            feed = feedparser.parse(
                url,
                request_headers={"User-Agent": "AINewsScraper/1.0"}
            )
            break
        except Exception as e:
            if attempt < 2:
                print(f"  ⚠️  重试 {attempt+1}/3: {e}")
                time.sleep(5)
            else:
                print(f"  ❌ 放弃: {e}")
                return []

    if feed.bozo and not feed.entries:
        print(f"  ❌ Feed 解析失败")
        return []

    entries = feed.entries[:max_items]
    results = []

    for entry in entries:
        title = re.sub(r"\s+", " ", (entry.get("title") or "").strip())
        url_raw = entry.get("link") or ""
        if not title or not url_raw:
            continue

        summary_raw = (
            entry.get("summary") or
            entry.get("description") or
            (entry.get("content", [{}])[0].get("value") if entry.get("content") else None)
        )
        author = entry.get("author") or None

        record = {
            "url": normalize_url(url_raw),
            "title": title,
            "summary": strip_html(summary_raw),
            "thumbnail_url": None,
            "author": author,
            "source_type": source_type,
            "subreddit": None,
            "score": None,
            "published_at": parse_date(entry),
            "scraped_at": scraped_at,
        }
        results.append(record)
        print(f"  ✅ {title[:65]}...")

    print(f"  → {name}: 获取 {len(results)} 条")
    return results

# ── 主逻辑 ────────────────────────────────────────────
def main():
    print("\n" + "="*55)
    print("  📰 RSS AI 抓取器 — B.L.A.S.T. Layer 3 Tool")
    print("="*55)

    scraped_at = datetime.utcnow().isoformat() + "Z"
    all_results = []

    for feed_config in RSS_FEEDS:
        items = scrape_feed(feed_config, scraped_at)
        all_results.extend(items)

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 完成！共抓取 {len(all_results)} 条文章")
    print(f"📄 输出文件：{OUTPUT_FILE}")

if __name__ == "__main__":
    main()
