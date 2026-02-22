"""
scraper_hackernews.py — HackerNews AI 新闻抓取器
Layer 3: 原子性工具脚本
遵循 architecture/01_scraper_sop.md 规范
"""
import json
import urllib.request
import urllib.parse
import re
import time
import os
from datetime import datetime, timezone

# ── 配置常量 ──────────────────────────────────────────
TOP_STORIES_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{id}.json"
HN_ITEM_BASE = "https://news.ycombinator.com/item?id="
MAX_STORIES = 100
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "..", ".tmp", "hackernews_raw.json")

AI_KEYWORDS = [
    "ai", "llm", "gpt", "claude", "gemini", "ml", "machine learning",
    "artificial intelligence", "openai", "anthropic", "deepmind",
    "neural", "transformer", "deep learning", "generative", "chatbot",
    "mistral", "llama", "diffusion", "stable diffusion", "midjourney",
    "copilot", "agent", "rag", "embedding", "inference", "fine-tun"
]

# ── 工具函数 ──────────────────────────────────────────
def fetch_json(url: str, timeout: int = 10, retries: int = 3) -> dict | list | None:
    """带重试的 JSON 抓取器"""
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "AINewsScraper/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read())
        except Exception as e:
            if attempt < retries - 1:
                wait = 5 * (attempt + 1)
                print(f"  ⚠️  重试 {attempt + 1}/{retries}: {e}，等待 {wait}s")
                time.sleep(wait)
            else:
                print(f"  ❌ 放弃: {e}")
    return None

def normalize_url(url: str) -> str:
    """移除 UTM 追踪参数"""
    if not url:
        return url
    parsed = urllib.parse.urlparse(url)
    params = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
    clean_params = {k: v for k, v in params.items() if not k.startswith("utm_")}
    clean_query = urllib.parse.urlencode(clean_params, doseq=True)
    return urllib.parse.urlunparse(parsed._replace(query=clean_query))

def is_ai_related(title: str, url: str) -> bool:
    """检测标题或 URL 是否包含 AI 关键词"""
    text = f"{title} {url}".lower()
    return any(kw in text for kw in AI_KEYWORDS)

def unix_to_iso(ts: int) -> str | None:
    """Unix 时间戳 → ISO 8601 字符串"""
    if not ts:
        return None
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()

# ── 主逻辑 ────────────────────────────────────────────
def scrape() -> list[dict]:
    print("🔍 [HackerNews] 正在获取 Top Stories...")

    ids = fetch_json(TOP_STORIES_URL)
    if not ids:
        print("❌ 无法获取 Story ID 列表")
        return []

    print(f"  → 获取到 {len(ids)} 个 ID，处理前 {MAX_STORIES} 个")
    ids = ids[:MAX_STORIES]

    results = []
    scraped_at = datetime.utcnow().isoformat() + "Z"

    for i, story_id in enumerate(ids):
        url = ITEM_URL.format(id=story_id)
        item = fetch_json(url)

        if not item or item.get("type") != "story":
            continue

        title = (item.get("title") or "").strip()
        story_url = item.get("url") or f"{HN_ITEM_BASE}{story_id}"

        if not is_ai_related(title, story_url):
            continue

        record = {
            "url": normalize_url(story_url),
            "title": re.sub(r"\s+", " ", title),
            "summary": None,
            "thumbnail_url": None,
            "author": item.get("by"),
            "source_type": "hackernews",
            "subreddit": None,
            "score": item.get("score"),
            "published_at": unix_to_iso(item.get("time")),
            "scraped_at": scraped_at,
        }
        results.append(record)
        print(f"  ✅ [{i+1:03d}] {title[:60]}...")

    return results

def main():
    print("\n" + "="*55)
    print("  🤖 HackerNews AI 抓取器 — B.L.A.S.T. Layer 3 Tool")
    print("="*55)

    items = scrape()

    # 确保 .tmp 目录存在
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 完成！共抓取 {len(items)} 条 AI 相关文章")
    print(f"📄 输出文件：{OUTPUT_FILE}")

if __name__ == "__main__":
    main()
