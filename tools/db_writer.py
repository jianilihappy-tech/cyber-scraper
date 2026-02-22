"""
db_writer.py — Supabase 数据库写入器
Layer 3: 原子性工具脚本
遵循 architecture/02_database_sop.md 规范
"""
import json
import os
import sys
import glob
from datetime import datetime

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
except ImportError:
    pass

try:
    from supabase import create_client, Client
except ImportError:
    print("❌ 缺少 supabase-py，请运行：pip install supabase")
    sys.exit(1)

# ── 配置 ──────────────────────────────────────────────
TMP_DIR = os.path.join(os.path.dirname(__file__), "..", ".tmp")
REQUIRED_FIELDS = ["url", "title", "source_type", "scraped_at"]
VALID_SOURCE_TYPES = {"hackernews", "reddit", "rss_techcrunch", "rss_venturebeat"}

# ── Supabase 连接 ─────────────────────────────────────
def get_client() -> Client:
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key or "your-project-id" in url:
        print("❌ SUPABASE_URL 或 SUPABASE_KEY 未配置，请检查 .env 文件")
        sys.exit(1)
    return create_client(url, key)

# ── Schema 验证 ───────────────────────────────────────
def validate_record(record: dict) -> tuple[bool, str]:
    """验证单条记录是否符合 RawScrapedItem schema"""
    for field in REQUIRED_FIELDS:
        if not record.get(field):
            return False, f"缺少必填字段：{field}"
    if record["source_type"] not in VALID_SOURCE_TYPES:
        return False, f"无效的 source_type：{record['source_type']}"
    return True, ""

def prepare_record(raw: dict) -> dict:
    """清洗并准备写入 Supabase 的记录"""
    return {
        "url": raw["url"],
        "title": raw["title"][:500],
        "summary": (raw.get("summary") or "")[:500] or None,
        "thumbnail_url": raw.get("thumbnail_url"),
        "author": raw.get("author"),
        "source_type": raw["source_type"],
        "subreddit": raw.get("subreddit"),
        "score": raw.get("score"),
        "published_at": raw.get("published_at"),
        "scraped_at": raw["scraped_at"],
        "is_favorited": False,
        "is_deleted": False,
    }

# ── 写入逻辑 ──────────────────────────────────────────
def write_batch(client: Client, records: list[dict]) -> dict:
    """批量 UPSERT 到 Supabase"""
    stats = {"inserted": 0, "skipped": 0, "failed": 0, "invalid": 0}

    valid_records = []
    for record in records:
        ok, reason = validate_record(record)
        if not ok:
            print(f"  ⚠️  跳过无效记录: {reason} → {record.get('url', '?')[:60]}")
            stats["invalid"] += 1
            continue
        valid_records.append(prepare_record(record))

    if not valid_records:
        print("  ⚠️  没有有效记录可写入")
        return stats

    try:
        # UPSERT：冲突 URL 时忽略（DO NOTHING）
        result = (
            client.table("articles")
            .upsert(valid_records, on_conflict="url", ignore_duplicates=True)
            .execute()
        )
        inserted = len(result.data) if result.data else 0
        skipped = len(valid_records) - inserted
        stats["inserted"] += inserted
        stats["skipped"] += skipped
        print(f"  ✅ 写入 {inserted} 条，去重跳过 {skipped} 条")
    except Exception as e:
        print(f"  ❌ 写入失败: {e}")
        stats["failed"] += len(valid_records)

    return stats

# ── 主逻辑 ────────────────────────────────────────────
def main():
    print("\n" + "="*55)
    print("  💾 Supabase 数据库写入器 — B.L.A.S.T. Layer 3 Tool")
    print("="*55)

    client = get_client()
    tmp_files = glob.glob(os.path.join(TMP_DIR, "*_raw.json"))

    if not tmp_files:
        print(f"⚠️  在 {TMP_DIR} 中没有找到 *_raw.json 文件")
        print("  → 请先运行抓取器脚本生成数据")
        return

    total_stats = {"inserted": 0, "skipped": 0, "failed": 0, "invalid": 0}

    for tmp_file in tmp_files:
        filename = os.path.basename(tmp_file)
        print(f"\n📄 处理文件：{filename}")

        try:
            with open(tmp_file, "r", encoding="utf-8") as f:
                records = json.load(f)
        except Exception as e:
            print(f"  ❌ 文件读取失败: {e}")
            continue

        if not isinstance(records, list):
            print(f"  ❌ 格式错误（期望 JSON 数组）")
            continue

        print(f"  → 读取到 {len(records)} 条记录")
        stats = write_batch(client, records)

        for k, v in stats.items():
            total_stats[k] += v

        # 写入成功后清理临时文件
        if stats["failed"] == 0:
            os.remove(tmp_file)
            print(f"  🗑️  已清理临时文件：{filename}")
        else:
            print(f"  ⚠️  存在写入失败，临时文件保留供排查：{filename}")

    print(f"\n{'='*55}")
    print(f"✅ 写入完成汇总：")
    print(f"   新插入: {total_stats['inserted']} 条")
    print(f"   去重跳过: {total_stats['skipped']} 条")
    print(f"   Schema 无效: {total_stats['invalid']} 条")
    print(f"   写入失败: {total_stats['failed']} 条")

if __name__ == "__main__":
    main()
