"""Робоче місце розробника БД: база знань + команда проєктування схеми.
Запуск: uv run streamlit run streamlit_app.py
"""

import json
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from workbench.service import WorkbenchService, build_service

MAX_TEAM_RUNS = 10

NODE_LABELS = {
    "intake": "Перевірка запиту",
    "retrieve_context": "Пошук правил у базі знань",
    "data_modeler": "Моделювання схеми БД",
    "format_check": "Перевірка структури (PK/FK)",
    "normalization_checker": "Аудит нормалізації (1NF–BCNF)",
    "index_advisor": "Проєктування індексів",
    "reviews": "Синхронізація рецензій",
    "db_reviewer": "Фінальне рев'ю схеми",
    "gate": "Прийняття рішення",
    "publish": "Формування звіту",
    "reject": "Запит відхилено",
}

DIAGRAM_HEIGHTS = {
    "Компактна": 420,
    "Розширена": 680,
    "Повна": 960,
}

STYLES = """
<style>
  html, body, [class*="css"] {
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Inter, sans-serif;
    -webkit-font-smoothing: antialiased;
  }
  .block-container {
    max-width: 1120px;
    padding-top: 2.2rem;
    padding-bottom: 3rem;
  }
  h1, h2, h3 {
    letter-spacing: -0.02em;
    font-weight: 600;
    color: #1C1C1E;
  }
  .wb-header {
    margin-bottom: 1.4rem;
    padding-bottom: 1rem;
    border-bottom: 1px solid #E5E4DE;
  }
  .wb-eyebrow {
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #6E6E73;
    margin-bottom: 0.25rem;
  }
  .wb-title {
    font-size: 1.75rem;
    font-weight: 600;
    letter-spacing: -0.025em;
    color: #1C1C1E;
    margin: 0;
  }
  .wb-subtitle {
    font-size: 0.95rem;
    color: #52525B;
    margin-top: 0.3rem;
  }
  [data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E5E4DE;
    border-radius: 12px;
    padding: 0.9rem 1.05rem;
  }
  [data-testid="stMetricLabel"] {
    font-size: 0.8rem;
    color: #6E6E73;
  }
  [data-testid="stMetricValue"] {
    font-size: 1.45rem;
    font-weight: 600;
    color: #1C1C1E;
  }
  [data-testid="stForm"] {
    background: #FFFFFF;
    border: 1px solid #E5E4DE;
    border-radius: 14px;
    padding: 1.25rem 1.35rem;
  }
  .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
    border-radius: 9px;
    font-weight: 500;
    border: 1px solid #D6D5CE;
    transition: background-color 0.15s ease, border-color 0.15s ease;
  }
  .stFormSubmitButton > button {
    background-color: #1C1C1E;
    color: #FAF9F6;
    border-color: #1C1C1E;
  }
  .stFormSubmitButton > button:hover {
    background-color: #2D5A7B;
    border-color: #2D5A7B;
    color: #FFFFFF;
  }
  .stTabs [data-baseweb="tab-list"] {
    gap: 1.25rem;
    border-bottom: 1px solid #E5E4DE;
  }
  .stTabs [data-baseweb="tab"] {
    padding: 0.65rem 0.2rem;
    font-weight: 500;
    color: #6E6E73;
  }
  .stTabs [aria-selected="true"] {
    color: #1C1C1E;
  }
  [data-testid="stSidebar"] {
    border-right: 1px solid #E5E4DE;
  }
</style>
"""

st.set_page_config(
    page_title="Робоче місце розробника БД",
    layout="wide",
)
st.html(STYLES)


def render_mermaid(code: str, height: int = 420) -> None:
    """Рендерить діаграму сутностей Mermaid у світлій картці з масштабуванням."""
    payload = json.dumps(code)
    html = f"""
    <!doctype html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        body {{
          margin: 0;
          padding: 8px 0;
          background: transparent;
          font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif;
        }}
        .card {{
          border: 1px solid #E5E4DE;
          border-radius: 12px;
          background: #FFFFFF;
          overflow: hidden;
        }}
        .toolbar {{
          display: flex;
          align-items: center;
          justify-content: flex-end;
          gap: 6px;
          padding: 8px 12px;
          border-bottom: 1px solid #F0EFEA;
          background: #FAF9F6;
        }}
        .toolbar button {{
          border: 1px solid #D6D5CE;
          background: #FFFFFF;
          color: #1C1C1E;
          border-radius: 7px;
          padding: 3px 10px;
          font-size: 12px;
          font-weight: 500;
          cursor: pointer;
        }}
        .toolbar button:hover {{
          border-color: #2D5A7B;
          color: #2D5A7B;
        }}
        .viewport {{
          padding: 16px;
          overflow: auto;
          max-height: {height - 56}px;
        }}
        .canvas {{
          transform-origin: top center;
          transition: transform 0.12s ease;
          display: flex;
          justify-content: center;
        }}
      </style>
      <script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
    </head>
    <body>
      <div class="card">
        <div class="toolbar">
          <button type="button" onclick="setZoom(-0.15)">−</button>
          <button type="button" id="zoom-label" onclick="resetZoom()">100%</button>
          <button type="button" onclick="setZoom(0.15)">+</button>
        </div>
        <div class="viewport">
          <div id="canvas" class="canvas">
            <div id="diagram" class="mermaid"></div>
          </div>
        </div>
      </div>
      <script>
        let scale = 1.0;
        const canvas = document.getElementById("canvas");
        const label = document.getElementById("zoom-label");
        function applyZoom() {{
          canvas.style.transform = `scale(${{scale}})`;
          label.textContent = `${{Math.round(scale * 100)}}%`;
        }}
        function setZoom(delta) {{
          scale = Math.min(1.8, Math.max(0.45, +(scale + delta).toFixed(2)));
          applyZoom();
        }}
        function resetZoom() {{
          scale = 1.0;
          applyZoom();
        }}
        const src = {payload};
        const el = document.getElementById("diagram");
        el.textContent = src;
        if (window.mermaid) {{
          mermaid.initialize({{
            startOnLoad: false,
            theme: "neutral",
            securityLevel: "strict",
            er: {{ useMaxWidth: true }}
          }});
          mermaid.run({{ nodes: [el] }});
        }}
      </script>
    </body>
    </html>
    """
    components.html(html, height=height, scrolling=False)


@st.cache_resource
def cached_service() -> WorkbenchService:
    return build_service()


def get_service() -> WorkbenchService | None:
    if "service" in st.session_state:
        return st.session_state["service"]
    try:
        return cached_service()
    except Exception as exc:
        st.error(f"Не вдалося запустити сервіс: {exc}")
        st.info(
            "Перевірте .env (GEMINI_API_KEY, OBSIDIAN_VAULT, CHROMA_PATH) "
            "і переконайтеся, що індекс бази знань побудовано."
        )
        return None


service = get_service()
if service is None:
    st.stop()

state = st.session_state
state.setdefault("messages", [])
state.setdefault("team_runs", 0)

st.html(
    """
    <div class="wb-header">
      <div class="wb-eyebrow">Етап 3 · Проєктування</div>
      <h1 class="wb-title">Робоче місце розробника БД</h1>
      <div class="wb-subtitle">
        База знань команди та мультиагентне проєктування реляційних схем, індексів і DDL
      </div>
    </div>
    """
)

tab_ask, tab_team, tab_history = st.tabs(
    ["Питання до бази знань", "Команда агентів", "Історія і метрики"]
)

# --- Вкладка 1: База знань ---
with tab_ask:
    if not state.messages:
        st.caption(
            "Ставте запитання щодо стандартів CI/CD, контейнеризації, quality gates "
            "або збережених архітектурних рішень команди."
        )
    for message in state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Запитайте про правила і практики команди")
    if question:
        state.messages.append({"role": "user", "content": question})
        with st.status("Пошук у базі знань...", expanded=False) as status:
            def log(event: dict) -> None:
                if event["author"] != "user" and event["text"]:
                    status.write(f"{event['author']}: {event['text'][:80]}")

            answer = service.ask(question, on_event=log)
            status.update(label="Відповідь готова", state="complete")

        sources = "\n".join(f"- [{s['label']}]({s['url']})" for s in answer.sources)
        content = answer.linked_text + (
            f"\n\n**Джерела в Obsidian:**\n{sources}" if sources else ""
        )
        if answer.invalid_citations:
            content += (
                "\n\n**Увага — посилання без підтвердження:** "
                + ", ".join(answer.invalid_citations)
            )
        state.messages.append({"role": "assistant", "content": content})
        st.rerun()

# --- Вкладка 2: Команда агентів ---
with tab_team:
    with st.form("team_form"):
        request = st.text_area(
            "Опис предметної області",
            height=120,
            placeholder=(
                "Наприклад: Онлайн-бібліотека з каталогом книг, авторами, "
                "читачами, видачею примірників та штрафами за прострочення."
            ),
        )
        submitted = st.form_submit_button(
            "Запустити команду",
            disabled=state.team_runs >= MAX_TEAM_RUNS,
        )

    if submitted and request.strip():
        state.team_runs += 1
        with st.status("Команда проєктує схему БД...", expanded=True) as status:
            def show(event: dict) -> None:
                base = event["node"].split("@")[0]
                if base in NODE_LABELS:
                    route = f" -> {event['route']}" if event["route"] else ""
                    status.write(f"{NODE_LABELS[base]}{route}")

            state.last_run = service.run_team(request.strip(), on_event=show)
            status.update(label="Проєктування завершено", state="complete", expanded=False)

    run = state.get("last_run")
    if run:
        cols = st.columns(4)
        cols[0].metric("Чернеток", run.result.state.get("drafts", "-"))
        cols[1].metric("Викликів LLM", sum(run.result.llm_calls.values()))
        cols[2].metric("Токенів", run.result.tokens)
        cols[3].metric("Час, с", run.result.seconds)

        c1, c2 = st.columns(2)
        c1.download_button(
            "Завантажити звіт .md",
            run.report,
            file_name="db_schema_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
        if run.ddl_sql:
            c2.download_button(
                "Завантажити DDL.sql",
                run.ddl_sql,
                file_name="DDL.sql",
                mime="application/sql",
                use_container_width=True,
            )

        if run.mermaid_er:
            st.subheader("Діаграма сутностей (Mermaid)")
            size_label = st.radio(
                "Розмір області діаграми",
                options=list(DIAGRAM_HEIGHTS.keys()),
                horizontal=True,
                index=1,
            )
            render_mermaid(run.mermaid_er, height=DIAGRAM_HEIGHTS[size_label])
            with st.expander("Код діаграми Mermaid"):
                st.code(run.mermaid_er, language="mermaid")

        if run.ddl_sql:
            with st.expander("Попередній перегляд DDL.sql", expanded=False):
                st.code(run.ddl_sql, language="sql")

        st.subheader("Звіт команди")
        st.markdown(run.report)

        st.divider()
        st.subheader("Перевірка людиною")
        reviewer = st.text_input("Ваше ім'я")
        confirmed = st.checkbox(
            "Я перевірив схему БД, ключі, нормалізацію, індекси та DDL"
        )
        can_save = bool(confirmed and reviewer.strip())
        if st.button("Зберегти в Obsidian (Inbox)", disabled=not can_save):
            path = service.save_schema(run, reviewer)
            st.success(f"Збережено: {path.name}. Переіндексуйте базу знань для пошуку.")
        if not can_save:
            missing = []
            if not reviewer.strip():
                missing.append("введіть ім'я рецензента")
            if not confirmed:
                missing.append("підтвердьте перевірку прапорцем")
            st.caption("Щоб активувати збереження: " + " та ".join(missing) + ".")

        rating = st.feedback("thumbs", key=f"rate_{run.run_id}")
        if rating is not None:
            service.rate(run.run_id, positive=bool(rating))

# --- Вкладка 3: Історія і метрики ---
with tab_history:
    summary = service.history.summary()
    cols = st.columns(4)
    cols[0].metric("Запусків", summary["runs"] or 0)
    cols[1].metric("Сер. викликів LLM", round(summary["avg_calls"] or 0, 1))
    cols[2].metric("Сер. час, с", round(summary["avg_seconds"] or 0, 1))
    share = summary["positive_share"]
    cols[3].metric("Позитивних оцінок", "—" if share is None else f"{share:.0%}")

    rows = service.history.list()
    if rows:
        frame = pd.DataFrame(rows)
        st.dataframe(frame, hide_index=True, use_container_width=True)
        st.download_button(
            "Експорт CSV",
            frame.to_csv(index=False),
            file_name="runs.csv",
            mime="text/csv",
        )
    else:
        st.caption("Запусків ще немає.")

# Бічну панель малюємо останньою, щоб лічильник враховував поточний запуск
with st.sidebar:
    st.markdown("### Робоче місце розробника БД")
    st.caption("Етап ЖЦ ПЗ: 3 — Проєктування")
    st.metric("Запусків команди в сесії", f"{state.team_runs} / {MAX_TEAM_RUNS}")
    st.caption(f"Сховище Obsidian: {service.vault_name or 'не налаштовано'}")
