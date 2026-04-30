from pathlib import Path

from app.organizer import KnowledgeOrganizer
from app.storage import Storage


class FakeArkClient:
    def __init__(self) -> None:
        self.calls: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]]) -> str:
        self.calls.append(messages)
        return (
            "TOPIC: Python/装饰器\n"
            "TITLE: Python 装饰器\n"
            "BODY:\n"
            "## 核心理解\n"
            "装饰器是在不改动函数调用方的前提下扩展函数行为的语法。"
        )


def test_organizer_creates_topic_article_and_index(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    vault.mkdir()
    storage = Storage(tmp_path / "app.db")
    storage.init()
    session = storage.create_session("Python")
    user = storage.add_message(session.id, "user", "Python 装饰器是什么？")
    assistant = storage.add_message(session.id, "assistant", "装饰器可以包裹函数。")
    job = storage.create_organize_job(session.id, user.id, assistant.id)

    organizer = KnowledgeOrganizer(vault, storage, FakeArkClient())
    result = organizer.organize_job(job.id)

    article = vault / "LLM学习体系" / "Python-装饰器.md"
    index = vault / "LLM学习体系" / "学习地图.md"
    assert result.status == "success"
    assert article.exists()
    assert "Python 装饰器" in article.read_text(encoding="utf-8")
    assert "[[Python-装饰器]]" in index.read_text(encoding="utf-8")


def test_organizer_updates_existing_topic_article(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    vault.mkdir()
    storage = Storage(tmp_path / "app.db")
    storage.init()
    storage.upsert_topic_article("Python/装饰器", "LLM学习体系/Python-装饰器.md")
    article = vault / "LLM学习体系" / "Python-装饰器.md"
    article.parent.mkdir(parents=True)
    article.write_text("# Python 装饰器\n\n旧内容", encoding="utf-8")
    session = storage.create_session("Python")
    user = storage.add_message(session.id, "user", "装饰器有什么用？")
    assistant = storage.add_message(session.id, "assistant", "它可以复用横切逻辑。")
    job = storage.create_organize_job(session.id, user.id, assistant.id)

    organizer = KnowledgeOrganizer(vault, storage, FakeArkClient())
    result = organizer.organize_job(job.id)

    content = article.read_text(encoding="utf-8")
    assert result.status == "success"
    assert "旧内容" in content
    assert "装饰器是在不改动函数调用方" in content
