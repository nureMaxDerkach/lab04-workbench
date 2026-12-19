"""Тести експортерів: DDL.sql, Mermaid erDiagram та безпечний запис у Vault."""

import pytest

from tests.fixtures import GOOD_SCHEMA_DICT, INDEX_REVIEW_DICT
from workbench.exporters import save_to_vault, to_ddl, to_mermaid_er, to_vault_note


def test_to_ddl_contains_tables_pk_fk_and_indexes():
    ddl = to_ddl(GOOD_SCHEMA_DICT, INDEX_REVIEW_DICT)
    assert "CREATE TABLE readers (" in ddl
    assert "CREATE TABLE loans (" in ddl
    assert "PRIMARY KEY (loan_id)" in ddl
    assert "FOREIGN KEY (reader_id) REFERENCES readers(reader_id) ON DELETE RESTRICT" in ddl
    assert "CREATE INDEX idx_loans_reader_id_due_date ON loans (reader_id, due_date);" in ddl


def test_to_mermaid_er_contains_entities_and_relations():
    diagram = to_mermaid_er(GOOD_SCHEMA_DICT)
    assert diagram.startswith("erDiagram\n")
    assert "readers {" in diagram
    assert "BIGINT reader_id PK" in diagram
    assert 'readers ||--o{ loans : "reader_id"' in diagram


def test_save_to_vault_never_overwrites_and_blocks_traversal(tmp_path):
    note = to_vault_note(GOOD_SCHEMA_DICT, "# Report", "run123", "Деркач")
    p1 = save_to_vault(tmp_path, note, "Онлайн-бібліотека")
    p2 = save_to_vault(tmp_path, note, "Онлайн-бібліотека")
    assert p1.parent.name == "Inbox"
    assert p1.name == "Онлайн-бібліотека.md"
    assert p2.name == "Онлайн-бібліотека (2).md"
    assert 'approved_by: "Деркач"' in p1.read_text(encoding="utf-8")

    with pytest.raises(ValueError):
        save_to_vault(tmp_path, note, "Escape", folder="../outside")
