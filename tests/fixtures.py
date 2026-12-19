"""Фікстури JSON-відповідей агентів для тестів і демонстраційного режиму."""

import json

GOOD_SCHEMA_DICT = {
    "title": "Онлайн-бібліотека",
    "domain_summary": "Реляційна схема для обліку книг, читачів та видачі примірників.",
    "tables": [
        {
            "name": "readers",
            "description": "Зареєстровані читачі бібліотеки",
            "columns": [
                {
                    "name": "reader_id",
                    "data_type": "BIGINT",
                    "nullable": False,
                    "is_primary_key": True,
                    "unique": True,
                },
                {
                    "name": "email",
                    "data_type": "VARCHAR(255)",
                    "nullable": False,
                    "is_primary_key": False,
                    "unique": True,
                },
                {
                    "name": "full_name",
                    "data_type": "VARCHAR(200)",
                    "nullable": False,
                    "is_primary_key": False,
                    "unique": False,
                },
            ],
            "foreign_keys": [],
        },
        {
            "name": "books",
            "description": "Каталог книг бібліотеки",
            "columns": [
                {
                    "name": "book_id",
                    "data_type": "BIGINT",
                    "nullable": False,
                    "is_primary_key": True,
                    "unique": True,
                },
                {
                    "name": "isbn",
                    "data_type": "VARCHAR(20)",
                    "nullable": False,
                    "is_primary_key": False,
                    "unique": True,
                },
                {
                    "name": "title",
                    "data_type": "VARCHAR(255)",
                    "nullable": False,
                    "is_primary_key": False,
                    "unique": False,
                },
            ],
            "foreign_keys": [],
        },
        {
            "name": "loans",
            "description": "Записи про видачу книг читачам",
            "columns": [
                {
                    "name": "loan_id",
                    "data_type": "BIGINT",
                    "nullable": False,
                    "is_primary_key": True,
                    "unique": True,
                },
                {
                    "name": "reader_id",
                    "data_type": "BIGINT",
                    "nullable": False,
                    "is_primary_key": False,
                    "unique": False,
                },
                {
                    "name": "book_id",
                    "data_type": "BIGINT",
                    "nullable": False,
                    "is_primary_key": False,
                    "unique": False,
                },
                {
                    "name": "due_date",
                    "data_type": "DATE",
                    "nullable": False,
                    "is_primary_key": False,
                    "unique": False,
                },
            ],
            "foreign_keys": [
                {
                    "column": "reader_id",
                    "ref_table": "readers",
                    "ref_column": "reader_id",
                    "on_delete": "RESTRICT",
                },
                {
                    "column": "book_id",
                    "ref_table": "books",
                    "ref_column": "book_id",
                    "on_delete": "RESTRICT",
                },
            ],
        },
    ],
    "assumptions": [
        "Один примірник відповідає одному запису в books для спрощення MVP.",
    ],
}

NORM_REVIEW_DICT = {
    "score": 5,
    "issues": [],
    "summary": "Схема відповідає 3NF/BCNF, транзитивних і часткових залежностей немає.",
}

INDEX_REVIEW_DICT = {
    "recommendations": [
        {
            "table": "loans",
            "columns": ["reader_id", "due_date"],
            "index_type": "BTREE",
            "reason": "Швидкий пошук активних і прострочених видач конкретного читача.",
        },
        {
            "table": "loans",
            "columns": ["book_id"],
            "index_type": "BTREE",
            "reason": "Прискорення JOIN та перевірки статусу книги.",
        },
    ],
    "query_notes": [
        "При зростанні таблиці loans понад 10 млн рядків доцільне партиціонування за due_date."
    ],
}

APPROVE_DICT = {
    "decision": "APPROVE",
    "comments": [],
}

GOOD_SCHEMA = json.dumps(GOOD_SCHEMA_DICT, ensure_ascii=False)
NORM_REVIEW = json.dumps(NORM_REVIEW_DICT, ensure_ascii=False)
INDEX_REVIEW = json.dumps(INDEX_REVIEW_DICT, ensure_ascii=False)
APPROVE = json.dumps(APPROVE_DICT, ensure_ascii=False)
