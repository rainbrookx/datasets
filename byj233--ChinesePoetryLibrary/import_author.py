import ijson
import sqlite3


def import_author(
        json_file_path: str,
        db_file_path: str,
        batch_size: int = 2000
) -> None:
    """
    流式读取 JSON 数组并导入 authors 表。

    JSON 结构示例：
    [
        {"author_name": "白居易", "author_id": 1, "dynasty": "唐代"},
        ...
    ]

    :param json_file_path: JSON 文件路径
    :param db_file_path: SQLite 数据库路径
    :param batch_size: 每批提交的记录数
    """
    conn = sqlite3.connect(db_file_path)

    # 大文件导入性能优化，可根据数据安全要求调整
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA temp_store = MEMORY;")

    # 建表
    create_table_sql = """
        CREATE TABLE IF NOT EXISTS "authors" (
        "author_id"	INTEGER,
        "author_name"	TEXT,
        "dynasty"	TEXT,
        PRIMARY KEY("author_id")
    );
    """

    conn.execute(create_table_sql)
    conn.commit()

    insert_sql = """
    INSERT INTO authors (author_id, author_name, dynasty)
    VALUES (?, ?, ?);
    """

    batch: list[tuple[int, str, str]] = []
    processed_count = 0

    try:
        with open(json_file_path, "r", encoding="utf-8") as f:
            # 顶层是数组，使用 item 作为数组元素的解析前缀
            for item in ijson.items(f, "item"):
                processed_count += 1
                raw_author_id = item.get("author_id")
                raw_author_name = item.get("author_name")
                raw_dynasty = item.get("dynasty")

                raw_author_id_int = -1
                try:
                    raw_author_id_int = int(raw_author_id)
                except (TypeError, ValueError) as e:
                    raise RuntimeError(
                        f"第 {processed_count} 条 author_id 错误：{raw_author_id!r}"
                    ) from e

                batch.append((raw_author_id_int, raw_author_name, raw_dynasty))

                if len(batch) >= batch_size:
                    conn.executemany(insert_sql, batch)
                    conn.commit()
                    batch.clear()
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
    # !重要! json_file_path、db_file_path 使用绝对路径
    json_file_path = r"json_file_path.json"
    db_file_path = r"db_file_path.db"
    batch_size = 2000
    import_author(json_file_path, db_file_path, batch_size)
