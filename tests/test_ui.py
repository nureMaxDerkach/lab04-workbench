"""Тести інтерфейсу Streamlit без браузера (streamlit.testing.v1.AppTest)."""

from streamlit.testing.v1 import AppTest


def start(service) -> AppTest:
    at = AppTest.from_file("../streamlit_app.py", default_timeout=60)
    at.session_state["service"] = service
    return at.run()


def test_three_tabs_and_no_errors(service):
    at = start(service)
    assert not at.exception
    assert [t.label for t in at.tabs] == [
        "Питання до бази знань",
        "Команда агентів",
        "Історія і метрики",
    ]


def test_chat_answer_with_sources(service):
    at = start(service)
    at.chat_input[0].set_value("Які правила нашої команди щодо перевірок якості?").run()
    assert not at.exception
    assistant = [m for m in at.chat_message if m.name == "assistant"]
    text = assistant[-1].markdown[0].value
    assert "obsidian://open?vault=kb-vault&file=" in text
    assert "Джерела в Obsidian" in text


def test_team_run_and_human_approval(service):
    at = start(service)
    at.text_area[0].input(
        "Спроєктуй схему реляційної БД для онлайн-бібліотеки з книгами та видачами."
    )
    run_btn = next(b for b in at.button if b.label == "Запустити команду")
    run_btn.click().run()
    assert not at.exception
    assert any("Онлайн-бібліотека" in md.value for md in at.markdown)

    save_btn = next(b for b in at.button if b.label == "Зберегти в Obsidian (Inbox)")
    assert save_btn.disabled

    at.text_input[0].input("Деркач")
    at.checkbox[0].check().run()
    next(b for b in at.button if b.label == "Зберегти в Obsidian (Inbox)").click().run()
    assert not at.exception
    assert any("Збережено" in s.value for s in at.success)
    assert list((service.vault / "Inbox").glob("*.md"))


def test_missing_configuration_is_reported(monkeypatch):
    monkeypatch.setenv("OBSIDIAN_VAULT", "")
    at = AppTest.from_file("../streamlit_app.py", default_timeout=60).run()
    assert not at.exception
    assert "Не вдалося запустити сервіс" in at.error[0].value
