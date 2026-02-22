# SOP 02 — 数据库操作规范 (Database SOP)

**层级**: Layer 1 — Architecture  
**版本**: v1.0 | **最后更新**: 2026-02-22

---

## 目标

定义 `tools/db_writer.py` 与 Supabase 交互的标准行为，确保数据完整性、去重逻辑正确执行。

---

## 连接方式

- 使用 `supabase-py` 库（`pip install supabase`）
- 凭据从 `.env` 读取：`SUPABASE_URL` + `SUPABASE_KEY`
- 客户端初始化：`create_client(url, key)`

---

## 写入逻辑（UPSERT）

```
对于 .tmp/ 中的每条 RawScrapedItem：
  1. 验证 schema 合规性（必填字段非空）
  2. 执行 UPSERT：
     - 目标表：articles
     - 冲突字段：url（唯一键）
     - 冲突行为：DO NOTHING（保留原记录，不覆盖）
  3. 记录写入结果（成功/跳过/失败）
```

**SQL 等效**：
```sql
INSERT INTO articles (...) VALUES (...)
ON CONFLICT (url) DO NOTHING;
```

**Supabase Python 等效**：
```python
client.table("articles").upsert(data, on_conflict="url", ignore_duplicates=True).execute()
```

---

## 软删除规范

- 删除操作：`UPDATE articles SET is_deleted = TRUE WHERE id = ?`
- 看板查询时过滤：`WHERE is_deleted = FALSE`
- **永远不执行 `DELETE FROM`**

---

## 收藏切换规范

- 收藏：`UPDATE articles SET is_favorited = TRUE WHERE id = ?`
- 取消收藏：`UPDATE articles SET is_favorited = FALSE WHERE id = ?`
- 通过 Flask API 接收 id，由后端执行更新

---

## 清理规范

- 写入成功后，删除 `.tmp/*.json` 临时文件
- 如写入失败，保留 `.tmp/*.json` 供人工排查

---

## 错误处理

| 错误类型 | 处理方式 |
|---------|---------|
| Supabase 连接失败 | 抛出异常，终止执行，记录到 progress.md |
| Schema 验证失败 | 跳过该条目，记录警告，继续处理 |
| UPSERT 失败（非冲突）| 记录错误，重试 1 次，仍失败则跳过 |
