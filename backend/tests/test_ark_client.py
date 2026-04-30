import pytest

from app.ark_client import ArkClient
from app.settings import AppSettings


class FakeMessage:
    def __init__(self, content: str) -> None:
        self.content = content


class FakeChoice:
    def __init__(self, content: str) -> None:
        self.message = FakeMessage(content)


class FakeChatResponse:
    def __init__(self, content: str) -> None:
        self.choices = [FakeChoice(content)]


class FakeCompletions:
    def __init__(self, content: str = "hello") -> None:
        self.content = content
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs.get("stream"):
            return [
                FakeStreamChunk("hello "),
                FakeStreamChunk("stream"),
                FakeStreamChunk(None),
            ]
        return FakeChatResponse(self.content)


class FakeChat:
    def __init__(self, content: str = "hello") -> None:
        self.completions = FakeCompletions(content)


class FakeOpenAIClient:
    def __init__(self, content: str = "hello") -> None:
        self.chat = FakeChat(content)


class FakeDelta:
    def __init__(self, content: str | None) -> None:
        self.content = content


class FakeStreamChoice:
    def __init__(self, content: str | None) -> None:
        self.delta = FakeDelta(content)


class FakeStreamChunk:
    def __init__(self, content: str | None) -> None:
        self.choices = [FakeStreamChoice(content)]


def test_ark_client_rejects_missing_api_key(tmp_path) -> None:
    client = ArkClient(AppSettings(ark_api_key="", ark_model="ep-test", obsidian_vault_path=tmp_path))

    with pytest.raises(RuntimeError, match="ARK_API_KEY"):
        client.complete([{"role": "user", "content": "hello"}])


def test_ark_client_rejects_placeholder_api_key_without_calling_remote(tmp_path) -> None:
    fake_client = FakeOpenAIClient()
    client = ArkClient(
        AppSettings(
            ark_api_key="replace-with-your-rotated-ark-key",
            ark_model="ep-test",
            obsidian_vault_path=tmp_path,
        ),
        openai_client=fake_client,
    )

    with pytest.raises(RuntimeError, match="ARK_API_KEY"):
        client.complete([{"role": "user", "content": "hello"}])
    assert fake_client.chat.completions.calls == []


def test_ark_client_uses_openai_chat_completions_for_coding_endpoint(tmp_path) -> None:
    fake_client = FakeOpenAIClient("hello from coding plan")
    client = ArkClient(
        AppSettings(
            ark_api_key="secret",
            ark_base_url="https://ark.cn-beijing.volces.com/api/coding/v3",
            ark_model="ark-code-latest",
            obsidian_vault_path=tmp_path,
        ),
        openai_client=fake_client,
    )

    assert client.complete([{"role": "user", "content": "hello"}]) == "hello from coding plan"
    assert fake_client.chat.completions.calls == [
        {
            "model": "ark-code-latest",
            "messages": [{"role": "user", "content": "hello"}],
        }
    ]


def test_ark_client_streams_chat_completion_chunks(tmp_path) -> None:
    fake_client = FakeOpenAIClient()
    client = ArkClient(
        AppSettings(
            ark_api_key="secret",
            ark_base_url="https://ark.cn-beijing.volces.com/api/coding/v3",
            ark_model="ark-code-latest",
            obsidian_vault_path=tmp_path,
        ),
        openai_client=fake_client,
    )

    chunks = list(client.stream_complete([{"role": "user", "content": "hello"}]))

    assert chunks == ["hello ", "stream"]
    assert fake_client.chat.completions.calls == [
        {
            "model": "ark-code-latest",
            "messages": [{"role": "user", "content": "hello"}],
            "stream": True,
        }
    ]


def test_ark_client_surfaces_upstream_failure_details(tmp_path) -> None:
    class FailingCompletions:
        def create(self, **kwargs):
            raise RuntimeError("Ark request failed (404 NotFound): unsupported endpoint")

    class FailingChat:
        completions = FailingCompletions()

    class FailingOpenAIClient:
        chat = FailingChat()

    client = ArkClient(
        AppSettings(ark_api_key="secret", ark_model="ep-test", obsidian_vault_path=tmp_path),
        openai_client=FailingOpenAIClient(),
    )

    with pytest.raises(RuntimeError, match="unsupported endpoint"):
        client.complete([{"role": "user", "content": "hello"}])
