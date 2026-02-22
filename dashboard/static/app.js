/**
 * app.js — 赛博朋克看板前端交互
 * 遵循 architecture/03_dashboard_sop.md 规范
 */

// ── Toast 通知 ────────────────────────────────────────
function showToast(message, isError = false) {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = 'toast' + (isError ? ' error' : '');
    // 强制 reflow 触发动画
    void toast.offsetWidth;
    toast.classList.add('show');
    setTimeout(() => toast.classList.remove('show'), 2800);
}

// ── 收藏切换 ──────────────────────────────────────────
async function toggleFavorite(articleId, btn) {
    btn.disabled = true;
    btn.style.opacity = '0.5';

    try {
        const res = await fetch(`/api/favorite/${articleId}`, { method: 'POST' });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        if (data.success) {
            const favorited = data.is_favorited;
            btn.textContent = favorited ? '❤' : '♡';
            btn.classList.toggle('active', favorited);
            showToast(favorited ? '❤ 已收藏' : '♡ 已移除收藏');
        } else {
            throw new Error(data.error || '操作失败');
        }
    } catch (err) {
        showToast(`⚠ ${err.message}`, true);
    } finally {
        btn.disabled = false;
        btn.style.opacity = '';
    }
}

// ── 软删除文章 ────────────────────────────────────────
async function deleteArticle(articleId, btn) {
    btn.disabled = true;
    btn.style.opacity = '0.5';

    try {
        const res = await fetch(`/api/article/${articleId}`, { method: 'DELETE' });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        if (data.success) {
            const card = btn.closest('.card');
            if (card) {
                // 记录当前高度以便动画
                card.style.maxHeight = card.offsetHeight + 'px';
                card.style.margin = window.getComputedStyle(card).margin;
                // 触发移除动画
                requestAnimationFrame(() => {
                    card.classList.add('removing');
                    // 动画结束后从 DOM 移除
                    setTimeout(() => {
                        card.remove();
                        updateCount();
                    }, 500);
                });
            }
            showToast('⌫ 已删除');
        } else {
            throw new Error(data.error || '删除失败');
        }
    } catch (err) {
        showToast(`⚠ ${err.message}`, true);
        btn.disabled = false;
        btn.style.opacity = '';
    }
}

// ── 手动触发抓取 ──────────────────────────────────────
async function triggerScrape() {
    const btn = document.getElementById('scrapeBtn');
    if (!btn) return;

    btn.textContent = '⟳ SYNCING...';
    btn.disabled = true;

    try {
        const res = await fetch('/api/scrape', { method: 'POST' });
        const data = await res.json();
        if (data.success) {
            showToast('🚀 抓取任务已启动，请稍后刷新');
        } else {
            throw new Error(data.error || '启动失败');
        }
    } catch (err) {
        showToast(`⚠ ${err.message}`, true);
    } finally {
        setTimeout(() => {
            btn.textContent = '⟳ RESYNC';
            btn.disabled = false;
        }, 3000);
    }
}

// ── 更新文章计数 ──────────────────────────────────────
function updateCount() {
    const countEl = document.querySelector('.article-count');
    const cards = document.querySelectorAll('.card:not(.removing)');
    if (countEl) {
        countEl.textContent = `${cards.length} SIGNALS`;
    }
}

// ── 初始化 ────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    // 键盘快捷键提示
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            document.querySelector('.toast')?.classList.remove('show');
        }
    });

    console.log('%c[NEURAL FEED] v1.0 // SYSTEM ONLINE', 'color: #00f5ff; font-family: monospace; font-size: 12px;');
});
