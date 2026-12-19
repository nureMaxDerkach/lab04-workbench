"""Тести журналу запусків у SQLite."""

import sqlite3
import pytest
from workbench.storage import HistoryStore


def test_history_add_rate_save_and_summary(tmp_path):
    store = HistoryStore(tmp_path / "history.db")
    r1 = store.add("ask", "Що таке multi-stage?", "Відповідь", 1, 200, 1.2)
    r2 = store.add("team", "Онлайн-бібліотека", "# Звіт", 4, 3000, 12.5, "approved")
    store.rate(r1, 1)
    store.rate(r2, 0)
    store.mark_saved(r2, "/vault/Inbox/Онлайн-бібліотека.md")

    summary = store.summary()
    assert summary["runs"] == 2
    assert summary["tokens"] == 3200
    assert summary["positive_share"] == 0.5
    assert summary["saved"] == 1
    assert len(store.list()) == 2


def test_history_rejects_invalid_kind_or_rating(tmp_path):
    store = HistoryStore(tmp_path / "history.db")
    with pytest.raises(sqlite3.IntegrityError):
        store.add("unknown", "q", "a", 1, 10, 0.1)

    r1 = store.add("ask", "q", "a", 1, 10, 0.1)
    with pytest.raises(sqlite3.IntegrityError):
        store.rate(r1, 5)
