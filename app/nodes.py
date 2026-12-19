"""Детерміновані вузли графа: перевірка входу, PK/FK-валідація, ліміт циклів і звіт."""

from google.adk import Context, Event

MAX_DRAFTS = 3
MAX_REQUEST_CHARS = 2000


def as_text(node_input) -> str:
    """Перше повідомлення графа надходить як types.Content, а не рядок."""
    if hasattr(node_input, "parts"):
        return "".join(p.text or "" for p in node_input.parts or [])
    return str(node_input or "")


def intake(ctx: Context, node_input) -> Event:
    """Перевіряє запит користувача й ініціалізує стан сесії."""
    text = as_text(node_input).strip()
    ctx.state["drafts"] = 0
    ctx.state["feedback"] = ""
    ctx.state["format_issues"] = []

    if len(text) < 15:
        return Event(
            route="reject",
            output="Опишіть предметну область для бази даних щонайменше одним реченням (від 15 символів).",
        )
    if len(text) > MAX_REQUEST_CHARS:
        return Event(
            route="reject",
            output=f"Запит довший за {MAX_REQUEST_CHARS} символів; скоротіть його.",
        )

    ctx.state["request"] = text
    return Event(route="ok", output=text)


def schema_issues(schema: dict) -> list[str]:
    """Обов'язкові детерміновані перевірки схеми БД (Варіант № 5):
    - 2..10 таблиць із непорожніми унікальними назвами;
    - кожна таблиця має первинний ключ (PK);
    - кожен зовнішній ключ (FK) посилається на наявну таблицю та наявні колонки.
    """
    issues: list[str] = []
    tables = schema.get("tables") or []

    if not 2 <= len(tables) <= 10:
        issues.append(f"Потрібно від 2 до 10 таблиць, отримано {len(tables)}.")
        if not tables:
            return issues

    table_columns: dict[str, set[str]] = {}
    for idx, table in enumerate(tables, 1):
        t_name = str(table.get("name", "")).strip()
        if not t_name:
            issues.append(f"Таблиця #{idx} має порожню назву.")
            continue
        if t_name in table_columns:
            issues.append(f"Дублювання назви таблиці '{t_name}'.")
            continue

        cols = table.get("columns") or []
        col_names: set[str] = set()
        has_pk = False

        for col in cols:
            c_name = str(col.get("name", "")).strip()
            if not c_name:
                issues.append(f"У таблиці '{t_name}' є колонка з порожньою назвою.")
                continue
            if c_name in col_names:
                issues.append(f"У таблиці '{t_name}' дублюється колонка '{c_name}'.")
            col_names.add(c_name)
            if col.get("is_primary_key"):
                has_pk = True

        if not has_pk:
            issues.append(f"Таблиця '{t_name}' не має первинного ключа (PRIMARY KEY).")

        table_columns[t_name] = col_names

    for table in tables:
        t_name = str(table.get("name", "")).strip()
        if not t_name or t_name not in table_columns:
            continue
        for fk in table.get("foreign_keys") or []:
            local_col = str(fk.get("column", "")).strip()
            ref_table = str(fk.get("ref_table", "")).strip()
            ref_col = str(fk.get("ref_column", "")).strip()

            if local_col not in table_columns[t_name]:
                issues.append(
                    f"FK у таблиці '{t_name}': локальна колонка '{local_col}' не існує."
                )
            if ref_table not in table_columns:
                issues.append(
                    f"FK у таблиці '{t_name}': посилання на неіснуючу таблицю '{ref_table}'."
                )
            elif ref_col not in table_columns[ref_table]:
                issues.append(
                    f"FK у таблиці '{t_name}': у таблиці '{ref_table}' немає колонки '{ref_col}'."
                )

    return issues


def format_check(ctx: Context, node_input) -> Event:
    """Guardrail після data_modeler: повертає невалідну схему без викликів рецензентів."""
    ctx.state["drafts"] = ctx.state.get("drafts", 0) + 1
    issues = schema_issues(node_input or {})

    if issues and ctx.state["drafts"] < MAX_DRAFTS:
        ctx.state["feedback"] = "Виправ помилки структури схеми: " + "; ".join(issues)
        return Event(route="fix", output=issues)

    ctx.state["format_issues"] = issues
    return Event(route="ok", output=node_input)


def gate(ctx: Context, node_input) -> Event:
    """Рішення db_reviewer + ліміт ітерацій -> revise або publish."""
    verdict = node_input or {}

    if verdict.get("decision") == "APPROVE":
        ctx.state["stop_reason"] = "approved"
        return Event(route="publish", output=verdict)

    if ctx.state.get("drafts", 0) >= MAX_DRAFTS:
        ctx.state["stop_reason"] = "max_drafts"
        return Event(route="publish", output=verdict)

    ctx.state["feedback"] = "; ".join(verdict.get("comments", []))
    return Event(route="revise", output=verdict)


def render_report(state: dict) -> str:
    """Збирає підсумковий Markdown-звіт зі стану сесії."""
    schema = state.get("db_schema") or {}
    norm = state.get("norm_review") or {}
    idx = state.get("index_review") or {}
    verdict = state.get("verdict") or {}

    lines = [
        f"# {schema.get('title', 'Схема реляційної БД')}",
        schema.get("domain_summary", ""),
        "",
        "## Таблиці",
    ]

    for table in schema.get("tables", []):
        lines.append(f"### `{table.get('name', '?')}`")
        if table.get("description"):
            lines.append(table["description"])
        for col in table.get("columns", []):
            flags = []
            if col.get("is_primary_key"):
                flags.append("PK")
            if col.get("unique"):
                flags.append("UNIQUE")
            if not col.get("nullable", True):
                flags.append("NOT NULL")
            flag_str = f" ({', '.join(flags)})" if flags else ""
            lines.append(f"- `{col.get('name')}`: `{col.get('data_type')}`{flag_str}")
        for fk in table.get("foreign_keys", []):
            lines.append(
                f"- **FK**: `{fk.get('column')}` -> `{fk.get('ref_table')}.{fk.get('ref_column')}` "
                f"(ON DELETE {fk.get('on_delete')})"
            )
        lines.append("")

    if schema.get("assumptions"):
        lines.append("## Припущення")
        lines.extend(f"- {a}" for a in schema["assumptions"])
        lines.append("")

    lines.append(f"## Перевірка нормалізації (оцінка {norm.get('score', '?')}/5)")
    if norm.get("summary"):
        lines.append(norm["summary"])
    for item in norm.get("issues", []):
        lines.append(
            f"- **{item.get('table')} ({item.get('normal_form')})**: "
            f"{item.get('issue')} -> *{item.get('fix')}*"
        )
    lines.append("")

    lines.append("## Рекомендації щодо індексів")
    for rec in idx.get("recommendations", []):
        cols = ", ".join(rec.get("columns", []))
        lines.append(
            f"- **{rec.get('table')}({cols})** [{rec.get('index_type')}]: {rec.get('reason')}"
        )
    for note in idx.get("query_notes", []):
        lines.append(f"- *Примітка*: {note}")
    lines.append("")

    lines.append("## Рішення")
    lines.append(
        f"{verdict.get('decision', '?')} після {state.get('drafts', 0)} чернеток "
        f"(причина зупинки: {state.get('stop_reason', '?')})."
    )

    if verdict.get("decision") != "APPROVE" and verdict.get("comments"):
        lines += ["", "Невиконані зауваження:", *(f"- {c}" for c in verdict["comments"])]
    if state.get("format_issues"):
        lines += ["", "Порушення структури схеми:", *(f"- {i}" for i in state["format_issues"])]

    return "\n".join(lines)


def publish(ctx: Context, node_input) -> Event:
    report = render_report(ctx.state.to_dict())
    ctx.state["report"] = report
    return Event(message=report, output=report)


def reject(ctx: Context, node_input) -> Event:
    return Event(message=f"Запит відхилено: {node_input}", output=None)
