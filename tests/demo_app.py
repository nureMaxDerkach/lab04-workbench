"""Демонстраційний режим без ключа API: підмінні моделі й лексичні ембединги.
Запуск: PYTHONPATH=. uv run streamlit run tests/demo_app.py
"""

import shutil
import tempfile
from pathlib import Path

import chromadb
import streamlit as st

from app.agent import build_workflow
from app.kb_assistant import build_kb_assistant
from kb.embedder import HashEmbedder
from kb.indexer import index_vault
from kb.store import KnowledgeStore
from kb.tools import KnowledgeTools
from tests.fixtures import APPROVE, GOOD_SCHEMA, INDEX_REVIEW, NORM_REVIEW
from tests.scripted import ScriptedLlm, ToolCallingLlm
from workbench.service import WorkbenchService
from workbench.storage import HistoryStore

ROOT = Path(__file__).resolve().parents[1]


@st.cache_resource
def demo_service() -> WorkbenchService:
    tmp = Path(tempfile.mkdtemp(prefix="wb_demo_"))
    vault = tmp / "kb-vault"
    shutil.copytree(ROOT / "tests" / "vault", vault)

    store = KnowledgeStore(
        HashEmbedder(),
        "demo_kb",
        client=chromadb.PersistentClient(path=str(tmp / "chroma")),
    )
    index_vault(vault, store)
    tools = KnowledgeTools(store, vault, top_k=3, max_distance=0.95)

    team_model = ScriptedLlm(
        model="demo",
        script={
            "data modeler": [GOOD_SCHEMA],
            "normalization checker": [NORM_REVIEW],
            "index advisor": [INDEX_REVIEW],
            "lead database reviewer": [APPROVE],
        },
    )

    class DemoKb(ToolCallingLlm):
        async def generate_content_async(self, llm_request, stream=False):
            last = (
                llm_request.contents[-1].parts[0]
                if llm_request.contents and llm_request.contents[-1].parts
                else None
            )
            if not self.calls and not (last and last.function_response):
                self.calls = [
                    (
                        "search_knowledge",
                        {"query": "правила нашої команди перевірки якості в конвеєрі"},
                    )
                ]
            async for resp in super().generate_content_async(llm_request, stream):
                yield resp

    kb_model = DemoKb(
        model="demo",
        answer=(
            "Згідно з правилами команди, розмір фінального runtime-образу має бути ≤ 150 МБ, "
            "покриття unit-тестами ≥ 85%, а кількість Critical/High CVE — 0 "
            "[[Перевірки якості в конвеєрі#Правила нашої команди]]."
        ),
    )

    return WorkbenchService(
        team_agent=build_workflow(team_model, kb_search=tools.search_knowledge),
        kb_agent=build_kb_assistant(kb_model, tools),
        history=HistoryStore(tmp / "history.db"),
        vault=vault,
        vault_name="kb-vault",
    )


st.session_state.setdefault("service", demo_service())
exec((ROOT / "streamlit_app.py").read_text(encoding="utf-8"))
