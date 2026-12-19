"""Сервісний шар: усе, що вміє робоче місце, без залежності від інтерфейсу."""

import os
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

from .exporters import save_to_vault, to_ddl, to_mermaid_er, to_vault_note
from .runner import OnEvent, RunResult, run_agent
from .storage import HistoryStore

SOURCE = re.compile(r'source="\[\[([^\]]+)\]\]" path="([^"]+)"')
CITATION = re.compile(r"\[\[([^\]]+)\]\]")


@dataclass
class Answer:
    run_id: str
    text: str
    sources: list[dict]  # [{"label": "Нотатка#Розділ", "path": "...", "url": "obsidian://..."}]
    invalid_citations: list[str]
    result: RunResult

    @property
    def linked_text(self) -> str:
        """[[Нотатка#Розділ]] у відповіді -> посилання, що відкриває нотатку в Obsidian."""
        urls = {s["label"]: s["url"] for s in self.sources}
        return CITATION.sub(
            lambda m: f"[{m.group(1)}]({urls[m.group(1)]})"
            if m.group(1) in urls
            else m.group(0),
            self.text,
        )


@dataclass
class TeamRun:
    run_id: str
    db_schema: dict
    index_review: dict
    report: str
    ddl_sql: str
    mermaid_er: str
    result: RunResult


class WorkbenchService:
    def __init__(
        self,
        team_agent,
        kb_agent,
        history: HistoryStore,
        vault: Path | None = None,
        vault_name: str = "",
    ):
        self.team_agent, self.kb_agent = team_agent, kb_agent
        self.history, self.vault, self.vault_name = history, vault, vault_name

    def obsidian_url(self, path: str) -> str:
        """URI, що відкриває нотатку в застосунку Obsidian."""
        return f"obsidian://open?vault={quote(self.vault_name)}&file={quote(path)}"

    def ask(self, question: str, on_event: OnEvent | None = None) -> Answer:
        result = run_agent(self.kb_agent, question, on_event)
        found: dict[str, str] = {}
        for output in result.tool_outputs:
            for label, path in SOURCE.findall(output):
                found[label] = path

        cited = CITATION.findall(result.final_text)
        known_notes = {label.split("#")[0] for label in found}
        invalid = sorted(
            {
                c
                for c in cited
                if c not in found and c.split("#")[0] not in known_notes
            }
        )
        sources = [
            {"label": label, "path": path, "url": self.obsidian_url(path)}
            for label, path in found.items()
        ]
        run_id = self.history.add(
            "ask",
            question,
            result.final_text,
            sum(result.llm_calls.values()),
            result.tokens,
            result.seconds,
            details={"sources": list(found), "invalid": invalid},
        )
        return Answer(run_id, result.final_text, sources, invalid, result)

    def run_team(self, request: str, on_event: OnEvent | None = None) -> TeamRun:
        result = run_agent(self.team_agent, request, on_event)
        state = result.state
        db_schema = state.get("db_schema") or {}
        index_review = state.get("index_review") or {}
        report = state.get("report") or result.final_text

        run_id = self.history.add(
            "team",
            request,
            report,
            sum(result.llm_calls.values()),
            result.tokens,
            result.seconds,
            state.get("stop_reason", ""),
            details={
                "drafts": state.get("drafts"),
                "llm_calls": result.llm_calls,
            },
        )
        ddl_sql = to_ddl(db_schema, index_review) if db_schema else ""
        mermaid_er = to_mermaid_er(db_schema) if db_schema else ""
        return TeamRun(run_id, db_schema, index_review, report, ddl_sql, mermaid_er, result)

    def save_schema(self, run: TeamRun, reviewer: str) -> Path:
        """Людина підтвердила результат: схема БД стає нотаткою бази знань у Inbox."""
        if not self.vault:
            raise RuntimeError("vault is not configured")
        if not reviewer.strip():
            raise ValueError("reviewer name is required")
        note = to_vault_note(
            run.db_schema,
            run.report,
            run.run_id,
            reviewer.strip(),
            ddl_sql=run.ddl_sql,
            mermaid_er=run.mermaid_er,
        )
        title = (
            run.db_schema.get("title", "DB Schema")
            if isinstance(run.db_schema, dict)
            else "DB Schema"
        )
        path = save_to_vault(self.vault, note, title)
        self.history.mark_saved(run.run_id, str(path))
        return path

    def rate(self, run_id: str, positive: bool) -> None:
        self.history.rate(run_id, int(positive))


def build_service() -> WorkbenchService:
    """Робоча конфігурація з .env: Gemini, Chroma, сховище Obsidian, SQLite."""
    load_dotenv()
    from app.agent import build_workflow, gemini
    from app.kb_assistant import build_kb_assistant
    from kb.tools import build_tools

    tools = build_tools()
    team = build_workflow(gemini(), kb_search=tools.search_knowledge)
    assistant = build_kb_assistant(gemini(), tools)
    history = HistoryStore(os.getenv("WORKBENCH_DB", "workbench.db"))
    return WorkbenchService(
        team,
        assistant,
        history,
        tools.vault,
        os.getenv("OBSIDIAN_VAULT_NAME", tools.vault.name),
    )
