from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import AppSettings


class FakeArkClient:
    def __init__(self) -> None:
        self.calls: list[list[dict[str, str]]] = []
        self.stream_calls: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]]) -> str:
        self.calls.append(messages)
        if "整理" in messages[-1]["content"]:
            return (
                "TOPIC: LLM/提示词\n"
                "TITLE: 提示词设计\n"
                "BODY:\n"
                "## 核心理解\n"
                "提示词设计是给模型明确任务、上下文和输出格式。"
            )
        return "提示词设计要明确目标和约束。"

    def stream_complete(self, messages: list[dict[str, str]]):
        self.stream_calls.append(messages)
        yield "提示词"
        yield "设计"


def test_chat_api_persists_messages_and_creates_organize_job(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    vault.mkdir()
    settings = AppSettings(
        ark_api_key="ark-secret-value",
        ark_model="ep-20260409142339-4gkqr",
        obsidian_vault_path=vault,
        database_path=tmp_path / "app.db",
    )
    app = create_app(settings=settings, ark_client=FakeArkClient())
    client = TestClient(app)

    response = client.post("/api/chat", json={"message": "怎么设计提示词？"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["answer"] == "提示词设计要明确目标和约束。"
    assert payload["organize_job_id"] is not None

    sessions = client.get("/api/sessions").json()
    assert sessions[0]["title"] == "怎么设计提示词？"

    session_detail = client.get(f"/api/sessions/{payload['session_id']}").json()
    assert [message["role"] for message in session_detail["messages"]] == ["user", "assistant"]


def test_chat_stream_returns_tokens_and_metadata(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    vault.mkdir()
    fake_ark = FakeArkClient()
    settings = AppSettings(
        ark_api_key="ark-secret-value",
        ark_model="ep-20260409142339-4gkqr",
        obsidian_vault_path=vault,
        database_path=tmp_path / "app.db",
    )
    app = create_app(settings=settings, ark_client=fake_ark)
    client = TestClient(app)

    with client.stream("POST", "/api/chat/stream", json={"message": "怎么设计提示词？"}) as response:
        body = response.read().decode("utf-8")

    assert response.status_code == 200
    assert 'event: delta\ndata: {"content": "提示词"}' in body
    assert 'event: delta\ndata: {"content": "设计"}' in body
    assert "event: meta" in body
    sessions = client.get("/api/sessions").json()
    detail = client.get(f"/api/sessions/{sessions[0]['id']}").json()
    assert [message["content"] for message in detail["messages"]] == ["怎么设计提示词？", "提示词设计"]


def test_chat_uses_recent_history_window(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    vault.mkdir()
    fake_ark = FakeArkClient()
    settings = AppSettings(
        ark_api_key="ark-secret-value",
        ark_model="ep-20260409142339-4gkqr",
        obsidian_vault_path=vault,
        database_path=tmp_path / "app.db",
        chat_history_limit=4,
    )
    app = create_app(settings=settings, ark_client=fake_ark)
    client = TestClient(app)
    first = client.post("/api/chat", json={"message": "第一轮"}).json()
    for index in range(2, 6):
        client.post("/api/chat", json={"session_id": first["session_id"], "message": f"第{index}轮"})

    sent_messages = fake_ark.calls[-1]

    assert sent_messages[0]["role"] == "system"
    assert len(sent_messages) == 5
    assert [message["content"] for message in sent_messages[1:]] == [
        "提示词设计要明确目标和约束。",
        "第4轮",
        "提示词设计要明确目标和约束。",
        "第5轮",
    ]


def test_settings_api_does_not_return_api_key(tmp_path: Path) -> None:
    settings = AppSettings(
        ark_api_key="ark-secret-value",
        ark_model="ep-20260409142339-4gkqr",
        obsidian_vault_path=tmp_path,
        database_path=tmp_path / "app.db",
    )
    app = create_app(settings=settings, ark_client=FakeArkClient())
    client = TestClient(app)

    response = client.get("/api/settings")

    assert response.status_code == 200
    assert "ark-secret-value" not in response.text
    assert response.json()["ark_configured"] is True


def test_update_settings_persists_local_config_without_returning_secret(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    settings = AppSettings(
        ark_api_key="old-secret",
        ark_model="old-model",
        obsidian_vault_path=tmp_path,
        database_path=tmp_path / "app.db",
        config_file_path=env_file,
    )
    app = create_app(settings=settings, ark_client=FakeArkClient())
    client = TestClient(app)

    response = client.put(
        "/api/settings",
        json={
            "ark_api_key": "new-secret",
            "ark_base_url": "https://ark.cn-beijing.volces.com/api/coding/v3",
            "ark_model": "ark-code-latest",
            "obsidian_vault_path": str(tmp_path),
            "managed_folder": "LLM学习体系",
            "chat_history_limit": 6,
        },
    )

    assert response.status_code == 200
    assert "new-secret" not in response.text
    assert response.json()["ark_model"] == "ark-code-latest"
    assert "ARK_API_KEY=new-secret" in env_file.read_text(encoding="utf-8")


def test_product_panels_expose_organize_jobs_and_knowledge_map(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    article = vault / "LLM学习体系" / "编程基础-闭包.md"
    article.parent.mkdir(parents=True)
    article.write_text("# 闭包\n\n内容", encoding="utf-8")
    settings = AppSettings(
        ark_api_key="ark-secret-value",
        ark_model="ep-20260409142339-4gkqr",
        obsidian_vault_path=vault,
        database_path=tmp_path / "app.db",
        managed_folder="LLM学习体系",
    )
    app = create_app(settings=settings, ark_client=FakeArkClient())
    client = TestClient(app)
    chat = client.post("/api/chat", json={"message": "怎么设计提示词？"}).json()
    app.state.storage.upsert_topic_article("编程基础/闭包", "LLM学习体系/编程基础-闭包.md")

    jobs = client.get("/api/organize/jobs").json()
    articles = client.get("/api/knowledge/articles").json()

    assert jobs[0]["id"] == chat["organize_job_id"]
    assert jobs[0]["session_title"] == "怎么设计提示词？"
    by_topic = {article["topic"]: article for article in articles}
    assert by_topic["编程基础/闭包"]["exists"] is True


def test_delete_session_removes_chat_history(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    vault.mkdir()
    settings = AppSettings(
        ark_api_key="ark-secret-value",
        ark_model="ep-20260409142339-4gkqr",
        obsidian_vault_path=vault,
        database_path=tmp_path / "app.db",
    )
    app = create_app(settings=settings, ark_client=FakeArkClient())
    client = TestClient(app)
    chat = client.post("/api/chat", json={"message": "怎么设计提示词？"}).json()

    response = client.delete(f"/api/sessions/{chat['session_id']}")

    assert response.status_code == 204
    assert client.get(f"/api/sessions/{chat['session_id']}").status_code == 404
    assert client.get("/api/sessions").json() == []


def test_delete_missing_session_returns_404(tmp_path: Path) -> None:
    settings = AppSettings(
        ark_api_key="ark-secret-value",
        ark_model="ep-20260409142339-4gkqr",
        obsidian_vault_path=tmp_path,
        database_path=tmp_path / "app.db",
    )
    app = create_app(settings=settings, ark_client=FakeArkClient())
    client = TestClient(app)

    response = client.delete("/api/sessions/999")

    assert response.status_code == 404
