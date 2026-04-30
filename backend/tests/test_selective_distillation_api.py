from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import AppSettings


class FakeArkClient:
    def __init__(self, answer: str = "你好！有什么可以帮你？") -> None:
        self.answer = answer
        self.calls: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]]) -> str:
        self.calls.append(messages)
        if "整理" in messages[-1]["content"] or "知识文章" in messages[-1]["content"]:
            return (
                "TOPIC: 编程基础/闭包\n"
                "TITLE: 闭包\n"
                "BODY:\n"
                "## 核心理解\n"
                "闭包是函数和其词法环境的组合。"
            )
        return self.answer


def make_client(tmp_path: Path, answer: str) -> TestClient:
    vault = tmp_path / "vault"
    vault.mkdir()
    settings = AppSettings(
        ark_api_key="ark-secret-value",
        ark_model="ark-code-latest",
        obsidian_vault_path=vault,
        database_path=tmp_path / "app.db",
        managed_folder="LLM学习体系",
    )
    return TestClient(create_app(settings=settings, ark_client=FakeArkClient(answer)))


def test_chat_skips_low_value_answers_without_writing_obsidian(tmp_path: Path) -> None:
    client = make_client(tmp_path, "你好！有什么可以帮你？")

    response = client.post("/api/chat", json={"message": "你好"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["distillation"]["decision"] == "skip"
    job = client.get(f"/api/organize/jobs/{payload['organize_job_id']}").json()
    assert job["status"] == "skipped"
    assert job["decision_reason"]
    assert not (tmp_path / "vault" / "LLM学习体系").exists()


def test_chat_saves_learning_answers_automatically(tmp_path: Path) -> None:
    client = make_client(tmp_path, "闭包是函数和其词法环境的组合，可用于封装状态。")

    response = client.post("/api/chat", json={"message": "什么是闭包？"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["distillation"]["decision"] == "save"
    job = client.get(f"/api/organize/jobs/{payload['organize_job_id']}").json()
    assert job["status"] == "success"
    assert job["article_path"] == "LLM学习体系/编程基础-闭包.md"


def test_context_dependent_candidate_answer_can_be_saved_manually(tmp_path: Path) -> None:
    client = make_client(tmp_path, "你说的“这个概念”还不够明确。如果指闭包，它和作用域有关；如果指异步，需要补充上下文。")
    response = client.post("/api/chat", json={"message": "这个概念和上面的内容有什么关系？"})
    payload = response.json()
    assert payload["distillation"]["decision"] == "candidate"

    save_response = client.post(f"/api/organize/jobs/{payload['organize_job_id']}/save")

    assert save_response.status_code == 200
    assert save_response.json()["status"] == "success"
