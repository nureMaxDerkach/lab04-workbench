"""Тести сервісу без мережі: підмінні моделі, HashEmbedder, тимчасова SQLite."""

import pytest

from app.kb_assistant import build_kb_assistant
from tests.scripted import ToolCallingLlm
from workbench.service import WorkbenchService
from workbench.storage import HistoryStore


def test_team_uses_knowledge_base_context_and_exports_artifacts(service):
    events = []
    run = service.run_team(
        "Спроєктуй схему реляційної БД для онлайн-бібліотеки з книгами та видачами.",
        on_event=events.append,
    )
    assert run.db_schema["title"] == "Онлайн-бібліотека"
    assert "CREATE TABLE loans (" in run.ddl_sql
    assert run.mermaid_er.startswith("erDiagram\n")
    assert run.result.state["kb_context"].startswith(("<fragment", "NOT_FOUND"))
    assert any(e["node"].startswith("retrieve_context") for e in events)
    assert service.history.get(run.run_id)["stop_reason"] == "approved"


def test_ask_returns_verified_obsidian_sources(service):
    answer = service.ask("Які правила нашої команди щодо перевірок якості?")
    labels = [s["label"] for s in answer.sources]
    assert "[[Перевірки якості в конвеєрі#Правила нашої команди]]" in answer.text
    assert answer.invalid_citations == []
    assert any("Перевірки якості в конвеєрі" in label for label in labels)
    assert answer.sources[0]["url"].startswith("obsidian://open?vault=kb-vault&file=")


def test_ask_flags_unverified_citations(kb_tools, vault, tmp_path):
    hallucinating_model = ToolCallingLlm(
        model="scripted",
        calls=[("search_knowledge", {"query": "правила команди"})],
        answer="Це описано в [[Вигадана нотатка#Розділ]].",
    )
    svc = WorkbenchService(
        team_agent=None,
        kb_agent=build_kb_assistant(hallucinating_model, kb_tools),
        history=HistoryStore(tmp_path / "h2.db"),
        vault=vault,
        vault_name="kb-vault",
    )
    answer = svc.ask("Щось невідоме")
    assert "Вигадана нотатка#Розділ" in answer.invalid_citations


def test_save_schema_requires_reviewer_and_writes_to_inbox(service):
    run = service.run_team(
        "Спроєктуй схему реляційної БД для онлайн-бібліотеки з книгами та видачами."
    )
    with pytest.raises(ValueError):
        service.save_schema(run, reviewer="   ")

    path = service.save_schema(run, reviewer="Деркач")
    assert path.parent.name == "Inbox"
    content = path.read_text(encoding="utf-8")
    assert 'approved_by: "Деркач"' in content
    assert "```sql" in content
    assert "```mermaid" in content
