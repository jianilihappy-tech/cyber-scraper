"""
verify_connections.py — Phase 2 连接验证脚本
按照 B.L.A.S.T. 协议，在完整构建之前先验证所有外部服务连接。
"""
import os
import sys
import urllib.request
import json
from datetime import datetime

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # .env 未安装时跳过

RESET = "\033[0m"
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"

def print_header():
    print(f"\n{CYAN}{'='*50}")
    print("  B.L.A.S.T. — Phase 2: Link 验证")
    print(f"{'='*50}{RESET}\n")

def check_hackernews():
    print(f"[1/3] 测试 HackerNews API...", end=" ")
    try:
        url = "https://hacker-news.firebaseio.com/v0/topstories.json"
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read())
            if isinstance(data, list) and len(data) > 0:
                print(f"{GREEN}✅ 成功 (返回 {len(data)} 条 ID){RESET}")
                return True
    except Exception as e:
        print(f"{RED}❌ 失败: {e}{RESET}")
    return False

def check_rss():
    print(f"[2/3] 测试 RSS Feeds...", end=" ")
    feeds = [
        ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
        ("VentureBeat AI", "https://venturebeat.com/category/ai/feed/"),
    ]
    results = []
    for name, url in feeds:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "AINewsScraper/1.0"})
            with urllib.request.urlopen(req, timeout=10) as response:
                content = response.read()
                if b"<rss" in content or b"<feed" in content:
                    results.append(f"{GREEN}✅ {name}{RESET}")
                else:
                    results.append(f"{YELLOW}⚠️  {name}(格式异常){RESET}")
        except Exception as e:
            results.append(f"{RED}❌ {name}: {e}{RESET}")
    print("\n   " + "\n   ".join(results))
    return all("✅" in r for r in results)

def check_supabase():
    print(f"[3/3] 测试 Supabase 连接...", end=" ")
    url = os.getenv("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_KEY", "")

    if not url or url == "https://your-project-id.supabase.co":
        print(f"{YELLOW}⚠️  跳过（尚未配置 .env）{RESET}")
        print(f"   → 请参照 Supabase 建库指引完成配置")
        return None  # 跳过，不算失败

    try:
        import urllib.parse
        api_url = f"{url}/rest/v1/articles?select=id&limit=1"
        req = urllib.request.Request(
            api_url,
            headers={
                "apikey": key,
                "Authorization": f"Bearer {key}",
            }
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            print(f"{GREEN}✅ 成功（Supabase 连接正常）{RESET}")
            return True
    except urllib.error.HTTPError as e:
        if e.code == 404:
            print(f"{YELLOW}⚠️  连接成功，但 articles 表不存在（需要建表）{RESET}")
            return None
        print(f"{RED}❌ HTTP {e.code}: {e.reason}{RESET}")
    except Exception as e:
        print(f"{RED}❌ 失败: {e}{RESET}")
    return False

def main():
    print_header()
    results = {
        "hackernews": check_hackernews(),
        "rss": check_rss(),
        "supabase": check_supabase(),
    }

    print(f"\n{CYAN}{'='*50}")
    print("  验证结果汇总")
    print(f"{'='*50}{RESET}")

    all_ok = True
    for service, ok in results.items():
        if ok is True:
            print(f"  {GREEN}✅ {service}{RESET}")
        elif ok is None:
            print(f"  {YELLOW}⏭️  {service}（跳过/待配置）{RESET}")
        else:
            print(f"  {RED}❌ {service}{RESET}")
            all_ok = False

    print()
    if all_ok:
        print(f"{GREEN}🚀 Phase 2 Link 验证通过！可以进入 Phase 3。{RESET}")
    else:
        print(f"{RED}⛔ 存在连接问题，请修复后再继续。{RESET}")
        sys.exit(1)

if __name__ == "__main__":
    main()
