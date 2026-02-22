"""
app.py — Flask 看板服务器
遵循 architecture/03_dashboard_sop.md 规范
"""
import os
import sys
import json
from datetime import datetime

try:
    from flask import Flask, render_template, jsonify, request, abort
except ImportError:
    print("❌ 缺少 Flask，请运行：pip install flask")
    sys.exit(1)

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
except ImportError:
    pass

try:
    from supabase import create_client
    SUPABASE_URL = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
    if SUPABASE_URL and "your-project-id" not in SUPABASE_URL:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        USE_SUPABASE = True
    else:
        supabase = None
        USE_SUPABASE = False
except ImportError:
    supabase = None
    USE_SUPABASE = False

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "cyberpunk-dev-secret-2026")

# ── Demo 数据（Supabase 未配置时使用）────────────────
DEMO_ARTICLES = [
    {
        "id": "demo-1",
        "title": "OpenAI Releases GPT-5 with Unprecedented Reasoning Capabilities",
        "url": "https://news.ycombinator.com",
        "summary": "OpenAI's latest model demonstrates remarkable improvements in mathematical reasoning and code generation, outperforming all previous benchmarks by a significant margin.",
        "source_type": "hackernews",
        "author": "techreporter",
        "score": 1842,
        "published_at": "2026-02-22T10:00:00Z",
        "scraped_at": "2026-02-22T20:00:00Z",
        "is_favorited": False,
        "is_deleted": False,
    },
    {
        "id": "demo-2",
        "title": "Anthropic's Claude 4 Achieves Human-Level Performance on Medical Exams",
        "url": "https://techcrunch.com",
        "summary": "The latest Claude model passes complex medical licensing examinations, raising ethical questions about AI in healthcare and the future of medical diagnostics.",
        "source_type": "rss_techcrunch",
        "author": "Sarah Chen",
        "score": None,
        "published_at": "2026-02-22T08:30:00Z",
        "scraped_at": "2026-02-22T20:00:00Z",
        "is_favorited": True,
        "is_deleted": False,
    },
    {
        "id": "demo-3",
        "title": "Google DeepMind Unveils AlphaFold 3: Protein Structure Prediction Revolution",
        "url": "https://venturebeat.com",
        "summary": "DeepMind's third iteration of AlphaFold can now predict multi-protein complexes with near-perfect accuracy, opening new frontiers in drug discovery.",
        "source_type": "rss_venturebeat",
        "author": "James Liu",
        "score": None,
        "published_at": "2026-02-21T14:20:00Z",
        "scraped_at": "2026-02-22T20:00:00Z",
        "is_favorited": False,
        "is_deleted": False,
    },
    {
        "id": "demo-4",
        "title": "Show HN: I built a local LLM that runs entirely in the browser using WebGPU",
        "url": "https://news.ycombinator.com/item?id=demo4",
        "summary": None,
        "source_type": "hackernews",
        "author": "hackerdev42",
        "score": 634,
        "published_at": "2026-02-22T06:15:00Z",
        "scraped_at": "2026-02-22T20:00:00Z",
        "is_favorited": False,
        "is_deleted": False,
    },
    {
        "id": "demo-5",
        "title": "The Hidden Cost of AI: Data Centers Now Consume 3% of Global Energy",
        "url": "https://venturebeat.com",
        "summary": "A new report reveals the environmental impact of rapidly scaling AI infrastructure, with major tech companies pledging carbon neutrality targets that critics call insufficient.",
        "source_type": "rss_venturebeat",
        "author": "Elena Vasquez",
        "score": None,
        "published_at": "2026-02-21T11:45:00Z",
        "scraped_at": "2026-02-22T20:00:00Z",
        "is_favorited": False,
        "is_deleted": False,
    },
    {
        "id": "demo-6",
        "title": "Mistral AI Raises $1B Series C, Valued at $8B Amid European AI Race",
        "url": "https://techcrunch.com",
        "summary": "French AI startup Mistral continues its meteoric rise with a new funding round, positioning itself as Europe's answer to OpenAI.",
        "source_type": "rss_techcrunch",
        "author": "Marc Dupont",
        "score": None,
        "published_at": "2026-02-20T09:00:00Z",
        "scraped_at": "2026-02-22T20:00:00Z",
        "is_favorited": False,
        "is_deleted": False,
    },
]

# Demo 内存存储（仅用于演示模式操作）
_demo_store = {a["id"]: dict(a) for a in DEMO_ARTICLES}

# ── 数据获取 ──────────────────────────────────────────
def get_articles(source_filter=None, favorited_only=False):
    if USE_SUPABASE:
        query = (
            supabase.table("articles")
            .select("*")
            .eq("is_deleted", False)
            .order("scraped_at", desc=True)
            .limit(100)
        )
        if source_filter:
            query = query.eq("source_type", source_filter)
        if favorited_only:
            query = query.eq("is_favorited", True)
        result = query.execute()
        return result.data or []
    else:
        articles = [a for a in _demo_store.values() if not a["is_deleted"]]
        if source_filter:
            articles = [a for a in articles if a["source_type"] == source_filter]
        if favorited_only:
            articles = [a for a in articles if a["is_favorited"]]
        return sorted(articles, key=lambda x: x["scraped_at"], reverse=True)

# ── 路由 ──────────────────────────────────────────────
@app.route("/")
def index():
    source_filter = request.args.get("source")
    favorited = request.args.get("favorited") == "true"
    articles = get_articles(source_filter, favorited)
    return render_template(
        "index.html",
        articles=articles,
        use_supabase=USE_SUPABASE,
        source_filter=source_filter or "",
        favorited_only=favorited,
        last_updated=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    )

@app.route("/api/articles")
def api_articles():
    source_filter = request.args.get("source")
    favorited = request.args.get("favorited") == "true"
    articles = get_articles(source_filter, favorited)
    return jsonify(articles)

@app.route("/api/favorite/<article_id>", methods=["POST"])
def toggle_favorite(article_id):
    if USE_SUPABASE:
        # 获取当前状态
        result = supabase.table("articles").select("is_favorited").eq("id", article_id).single().execute()
        if not result.data:
            return jsonify({"error": "文章不存在"}), 404
        new_val = not result.data["is_favorited"]
        supabase.table("articles").update({"is_favorited": new_val}).eq("id", article_id).execute()
    else:
        if article_id not in _demo_store:
            return jsonify({"error": "文章不存在"}), 404
        _demo_store[article_id]["is_favorited"] = not _demo_store[article_id]["is_favorited"]
        new_val = _demo_store[article_id]["is_favorited"]

    return jsonify({"success": True, "is_favorited": new_val})

@app.route("/api/article/<article_id>", methods=["DELETE"])
def delete_article(article_id):
    if USE_SUPABASE:
        supabase.table("articles").update({"is_deleted": True}).eq("id", article_id).execute()
    else:
        if article_id not in _demo_store:
            return jsonify({"error": "文章不存在"}), 404
        _demo_store[article_id]["is_deleted"] = True

    return jsonify({"success": True})

@app.route("/api/scrape", methods=["POST"])
def trigger_scrape():
    """手动触发抓取（可选功能）"""
    import subprocess
    tools_dir = os.path.join(os.path.dirname(__file__), "..", "tools")
    try:
        for script in ["scraper_hackernews.py", "scraper_rss.py", "db_writer.py"]:
            subprocess.Popen([sys.executable, os.path.join(tools_dir, script)])
        return jsonify({"success": True, "message": "抓取任务已在后台启动"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5000))
    mode = "Supabase 模式" if USE_SUPABASE else "演示模式（Demo Data）"
    print(f"\n🚀 AI 新闻看板启动 — {mode}")
    print(f"   访问: http://localhost:{port}\n")
    app.run(debug=True, port=port)
