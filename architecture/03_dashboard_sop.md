# SOP 03 — 看板规范 (Dashboard SOP)

**层级**: Layer 1 — Architecture  
**版本**: v1.0 | **最后更新**: 2026-02-22

---

## 技术栈

- 后端：Python Flask
- 前端：HTML + Vanilla CSS + Vanilla JS
- 数据库：Supabase（通过 supabase-py 读取）
- 主题：深色赛博朋克（Cyberpunk Dark）

---

## Flask 路由规范

| 方法 | 路由 | 功能 |
|------|------|------|
| `GET` | `/` | 渲染看板主页，读取 Supabase 未删除文章 |
| `POST` | `/api/favorite/<id>` | 切换文章收藏状态（is_favorited 取反） |
| `DELETE` | `/api/article/<id>` | 软删除文章（is_deleted = true） |
| `GET` | `/api/articles` | JSON API，支持 `?source=` 和 `?favorited=true` 过滤 |

---

## 前端交互规范

### 收藏操作
1. 用户点击 ❤️ 按钮
2. 前端发送 `POST /api/favorite/{id}`
3. 后端返回 `{"success": true, "is_favorited": true/false}`
4. 前端更新按钮颜色（无页面刷新）
5. 按钮激活状态：霓虹红 `#ff2d55`

### 删除操作
1. 用户点击 🗑️ 按钮
2. 前端发送 `DELETE /api/article/{id}`
3. 后端返回 `{"success": true}`
4. 前端执行卡片淡出动画（CSS `opacity: 0` + `height: 0`，持续 0.4s）
5. 完成后从 DOM 移除元素

---

## 设计规范（赛博朋克主题）

### 色板

| 用途 | 颜色值 |
|------|--------|
| 页面背景 | `#0a0a0f` |
| 卡片背景 | `#12121a` |
| 边框（默认）| `#1e1e2e` |
| 边框（hover）| `#00f5ff` 发光 |
| 主色（霓虹青）| `#00f5ff` |
| 强调色（霓虹粉）| `#ff00ff` |
| 收藏激活色 | `#ff2d55` |
| 标签-HN | `#ff6b00` |
| 标签-TC | `#00d084` |
| 标签-VB | `#a855f7` |
| 正文色 | `#c9d1d9` |
| 次要文字 | `#6e7681` |

### 字体
- 标题：`'Share Tech Mono'`（Google Fonts，等宽科技感）
- 正文：`'Exo 2'`（Google Fonts，现代感）

### 动效
- 卡片 hover：`box-shadow: 0 0 20px rgba(0, 245, 255, 0.3)` + `border-color: #00f5ff`，过渡 0.3s
- 按钮 hover：scale(1.1)，过渡 0.2s
- 页面加载：卡片从下方滑入（`translateY(20px) → 0`，stagger 动效）

---

## 查询规范

看板默认加载条件：
```sql
SELECT * FROM articles
WHERE is_deleted = FALSE
ORDER BY scraped_at DESC
LIMIT 100;
```

收藏筛选：
```sql
WHERE is_deleted = FALSE AND is_favorited = TRUE
```
