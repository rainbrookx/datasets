# README

数据来源：[byj233/ChinesePoetryLibrary](https://github.com/byj233/ChinesePoetryLibrary)

## 简介

从 `ChinesePoetryLibsrary` 中提取古诗词部分字段及作者信息，精简后导入 SQLite 数据库。

## 「古文观止」注意事项

「古文观止」的数据集中无 `poetry_id` 与 `dynasty` 字段，需单独使用 Python 脚本（import_poetry2_gwgz.py）导入。执行脚本前，通过 `DB Browser for SQLite` 临时将 `poetries.poetry_id` 设为自增长；执行后移除自增长。弊端：无法直接修改自增长属性，工具会自动完成备份、修改表结构及恢复操作，故当表中数据量较大时，改表结构耗时较长。

## 源码结构与顺序

- (1) import_author.py：导入古诗词作者，<https://github.com/byj233/ChinesePoetryLibrary/blob/main/author.json>
- (2) import_poetry.py：导入除「古文观止」的古诗词
- (3) import_poetry2_gwgz.py：导入「古文观止」的古诗词

## 数据库表结构

### 古诗词作者表

```sql
CREATE TABLE "authors" (
  "author_id" INTEGER,
  "author_name" TEXT,
  "dynasty" TEXT,
  PRIMARY KEY("author_id")
);
```

### 古诗词

```sql
CREATE TABLE "poetries" (
 "poetry_id" INTEGER,
 "title" TEXT,
 "content" TEXT,
 "dynasty" TEXT,
 "author" TEXT,
 "author_id" INTEGER,
 "tags" TEXT,
 PRIMARY KEY("poetry_id")
);
```
