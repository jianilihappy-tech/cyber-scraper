"""
scheduler.py — 24 小时自动调度器
Layer 3: 原子性工具脚本
执行顺序: scraper_hackernews → scraper_rss → db_writer
"""
import subprocess
import sys
import os
import time
from datetime import datetime

try:
    import schedule
except ImportError:
    print("❌ 缺少 schedule，请运行：pip install schedule")
    sys.exit(1)

# ── 配置 ──────────────────────────────────────────────
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
INTERVAL_HOURS = int(os.getenv("SCRAPE_INTERVAL_HOURS", "24"))

PIPELINE = [
    ("HackerNews 抓取器", os.path.join(TOOLS_DIR, "scraper_hackernews.py")),
    ("RSS 抓取器",        os.path.join(TOOLS_DIR, "scraper_rss.py")),
    ("数据库写入器",      os.path.join(TOOLS_DIR, "db_writer.py")),
]

# ── 执行管道 ──────────────────────────────────────────
def run_pipeline():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n{'='*55}")
    print(f"  🚀 抓取管道启动 — {now}")
    print(f"{'='*55}")

    for name, script_path in PIPELINE:
        print(f"\n▶ 执行: {name}")
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=False,
            text=True,
        )
        if result.returncode != 0:
            print(f"❌ {name} 执行失败（exit code {result.returncode}）")
            print("⛔ 管道中断，后续步骤跳过")
            log_error(name, result.returncode)
            return False
        print(f"✅ {name} 完成")

    print(f"\n🎉 管道执行完毕 — {datetime.now().strftime('%H:%M:%S')}")
    log_progress()
    return True

def log_error(step: str, code: int):
    """记录错误到 progress.md"""
    progress_path = os.path.join(TOOLS_DIR, "..", "progress.md")
    entry = f"\n| {datetime.now().strftime('%Y-%m-%d %H:%M')} | ❌ 调度器错误: {step} (exit {code}) | scheduler.py |"
    try:
        with open(progress_path, "a", encoding="utf-8") as f:
            f.write(entry)
    except Exception:
        pass

def log_progress():
    """记录成功执行到 progress.md"""
    progress_path = os.path.join(TOOLS_DIR, "..", "progress.md")
    entry = f"\n| {datetime.now().strftime('%Y-%m-%d %H:%M')} | ✅ 自动抓取完成 | scheduler.py |"
    try:
        with open(progress_path, "a", encoding="utf-8") as f:
            f.write(entry)
    except Exception:
        pass

# ── 主逻辑 ────────────────────────────────────────────
def main():
    print("\n" + "="*55)
    print(f"  ⏰ 调度器启动 — 每 {INTERVAL_HOURS} 小时执行一次")
    print("="*55)
    print(f"  调度时间: 每天 02:00（本地时间）")
    print(f"  按 Ctrl+C 停止\n")

    # 立即执行一次
    print("🔄 首次运行（立即执行）...")
    run_pipeline()

    # 设置定时任务（每天凌晨 2 点）
    schedule.every().day.at("02:00").do(run_pipeline)

    while True:
        schedule.run_pending()
        time.sleep(60)  # 每分钟检查一次

if __name__ == "__main__":
    main()
