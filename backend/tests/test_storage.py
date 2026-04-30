from pathlib import Path

from app.storage import Storage


def test_storage_creates_session_messages_and_organize_job(tmp_path: Path) -> None:
    storage = Storage(tmp_path / "app.db")
    storage.init()

    session = storage.create_session("机器学习")
    user = storage.add_message(session.id, "user", "什么是过拟合？")
    assistant = storage.add_message(session.id, "assistant", "过拟合是模型记住训练噪声。")
    job = storage.create_organize_job(session.id, user.id, assistant.id)

    loaded = storage.get_session(session.id)
    messages = storage.list_messages(session.id)

    assert loaded is not None
    assert loaded.title == "机器学习"
    assert [message.role for message in messages] == ["user", "assistant"]
    assert job.status == "pending"


def test_storage_tracks_topic_article_mapping(tmp_path: Path) -> None:
    storage = Storage(tmp_path / "app.db")
    storage.init()

    created = storage.upsert_topic_article("机器学习/过拟合", "LLM学习体系/机器学习-过拟合.md")
    updated = storage.upsert_topic_article("机器学习/过拟合", "LLM学习体系/机器学习-过拟合.md")

    assert created.topic == updated.topic
    assert storage.get_topic_article("机器学习/过拟合") is not None
    assert len(storage.list_topic_articles()) == 1


def test_storage_deletes_session_history_without_deleting_topic_articles(tmp_path: Path) -> None:
    storage = Storage(tmp_path / "app.db")
    storage.init()
    session = storage.create_session("旧会话")
    user = storage.add_message(session.id, "user", "什么是闭包？")
    assistant = storage.add_message(session.id, "assistant", "闭包会保存词法作用域。")
    job = storage.create_organize_job(session.id, user.id, assistant.id)
    storage.upsert_topic_article("编程基础/闭包", "LLM学习体系/编程基础-闭包.md")

    deleted = storage.delete_session(session.id)

    assert deleted is True
    assert storage.get_session(session.id) is None
    assert storage.list_messages(session.id) == []
    assert storage.get_organize_job(job.id) is None
    assert storage.get_topic_article("编程基础/闭包") is not None


def test_storage_lists_organize_jobs_and_topic_articles_for_product_panels(tmp_path: Path) -> None:
    storage = Storage(tmp_path / "app.db")
    storage.init()
    session = storage.create_session("闭包")
    user = storage.add_message(session.id, "user", "什么是闭包？")
    assistant = storage.add_message(session.id, "assistant", "闭包保存词法作用域。")
    job = storage.create_organize_job(
        session.id,
        user.id,
        assistant.id,
        status="candidate",
        decision="candidate",
        decision_reason="需要确认",
        decision_confidence=0.55,
    )
    storage.upsert_topic_article("编程基础/闭包", "LLM学习体系/编程基础-闭包.md")

    jobs = storage.list_organize_jobs()
    articles = storage.list_topic_articles()

    assert jobs[0].id == job.id
    assert jobs[0].decision_reason == "需要确认"
    assert articles[0].path == "LLM学习体系/编程基础-闭包.md"
