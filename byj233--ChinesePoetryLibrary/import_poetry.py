import os
import json
import ijson
import sqlite3



def get_all_json_absolute_path(root_dir: str, target_dirs: set[str]) -> list[str]:
    if not os.path.isdir(root_dir):
        raise FileNotFoundError(f"目录不存在：{root_dir}")

    result: list[str] = []

    for root, dirs, files in os.walk(root_dir):
        # 把当前路径拆成每一级目录名
        path_parts = os.path.normpath(root).split(os.sep)

        # 当前目录或任意上级目录是目标目录，就继续扫描
        in_target = any(part in target_dirs for part in path_parts)

        if not in_target:
            continue

        for filename in files:
            if filename.lower().endswith(".json"):
                abs_path = os.path.join(root, filename)
                result.append(abs_path)

    return result


def import_poetry(
    json_file_path: str,
        db_file_path: str,
        batch_size: int = 2000
) -> None:
    conn = sqlite3.connect(db_file_path)

    # 大文件导入性能优化，可根据数据安全要求调整
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA temp_store = MEMORY;")

    # 建表
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS "poetries" (
        "poetry_id" INTEGER,
        "title" TEXT,
        "content" TEXT,
        "dynasty" TEXT,
        "author" TEXT,
        "author_id" INTEGER,
        "tags" TEXT,
        PRIMARY KEY("poetry_id")
    );
    """

    conn.execute(create_table_sql)
    conn.commit()

    insert_sql = """
    INSERT INTO poetries (poetry_id, title, content, dynasty, author, author_id, tags)
    VALUES (?, ?, ?, ?, ?, ?, ?);
    """

    batch: list[tuple[int, str, str, str, str, int, str]] = []
    processed_count = 0

    try:
        with open(json_file_path, "r", encoding="utf-8") as f:
            # 顶层是数组，使用 item 作为数组元素的解析前缀
            for item in ijson.items(f, "item"):
                processed_count += 1

                r_id = item.get("id")
                r_poetry_id = item.get("poetry_id")
                r_title = item.get("title")
                r_content = item.get("content")
                r_dynasty = item.get("dynasty")
                r_author = item.get("author")
                r_author_id = item.get("author_id")
                r_tags = item.get("tags")

                r_id_int = -1
                r_poetry_id_int = -1
                r_author_id_int = -1
                try:
                    r_id_int = int(r_id)
                    r_poetry_id_int = int(r_poetry_id)
                    r_author_id_int = int(r_author_id)
                except (TypeError, ValueError) as e:
                    raise RuntimeError(
                        f"第 {processed_count} 条 author_id 错误：{r_poetry_id!r}"
                    ) from e

                r_tags_str = ""
                if isinstance(r_tags, list):
                    r_tags_str = json.dumps(r_tags, ensure_ascii=False)
                elif isinstance(r_tags, str):
                    r_tags_str = r_tags
                else:
                    r_tags_str = ""

                batch.append((r_poetry_id_int, r_title, r_content,
                             r_dynasty, r_author, r_author_id_int, r_tags_str))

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
    root_dir = r"root_dir"
    # 古文观止：没有 poetry_id、dynasty，单独python文件处理
    target_dirs = {"明", "其他", "清", "宋", "唐", "元"}
    json_files = get_all_json_absolute_path(root_dir, target_dirs)

    db_file_path = r"db_file_path.db"
    batch_size = 2000

    for f in json_files:
        import_poetry(f, db_file_path, batch_size)
