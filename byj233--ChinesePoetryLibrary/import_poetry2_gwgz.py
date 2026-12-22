import os
import json
import ijson
import sqlite3

# 【重要】请先执行：import_poetry.py ，另外表结构是没有自增长的
# 古文观止：没有 poetry_id、dynasty，单独python文件处理

def import_poetry2_gwgz(
    json_file_path: str,
        db_file_path: str,
        batch_size: int = 2000
) -> None:
    conn = sqlite3.connect(db_file_path)

    # 大文件导入性能优化，可根据数据安全要求调整
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA temp_store = MEMORY;")

    insert_sql = """
    INSERT INTO poetries (title, content, dynasty, author, author_id, tags)
    VALUES (?, ?, ?, ?, ?, ?);
    """

    batch: list[tuple[str, str, str, str, int, str]] = []
    processed_count = 0

    try:
        with open(json_file_path, "r", encoding="utf-8") as f:
            # 顶层是数组，使用 item 作为数组元素的解析前缀
            for item in ijson.items(f, "item"):
                processed_count += 1

                r_id = item.get("id")
                # r_poetry_id = item.get("poetry_id")
                r_title = item.get("title")
                r_content = item.get("content")
                # r_dynasty = item.get("dynasty")
                r_author = item.get("author")
                r_author_id = item.get("authorId")
                r_tags = item.get("tags")

                r_id_int = -1
                r_author_id_int = -1
                try:
                    r_id_int = int(r_id)
                    r_author_id_int = int(r_author_id)
                except (TypeError, ValueError) as e:
                    raise RuntimeError(
                        f"第 {processed_count} 条 author_id 错误：{r_id_int!r}"
                    ) from e

                r_tags_str = ""
                if isinstance(r_tags, list):
                    r_tags_str = json.dumps(r_tags, ensure_ascii=False)
                elif isinstance(r_tags, str):
                    r_tags_str = r_tags
                else:
                    r_tags_str = ""

                batch.append((r_title, r_content,
                             "", r_author, r_author_id_int, r_tags_str))

                if len(batch) >= batch_size:
                    conn.executemany(insert_sql, batch)
                    conn.commit()
                    batch.clear()
                    max_id = max_id + processed_count
                    print(f"已处理 {processed_count} 条，当前批次已提交")

        # 提交最后不足一批的数据
        if batch:
            conn.executemany(insert_sql, batch)
            conn.commit()
        print(f"导入完成，共解析 {processed_count} 条记录")

    except Exception as e:
        conn.rollback()
        raise RuntimeError(f"导入失败：{e}") from e
    finally:
        conn.close()


def main():
    # 古文观止：没有 poetry_id、dynasty，单独python文件处理
    # !重要! json_file_path、db_file_path 使用绝对路径
    json_file_path = r"json_file_path.json"
    db_file_path = r"db_file_path.db"
    batch_size = 2000

    import_poetry2_gwgz(json_file_path, db_file_path, batch_size)
