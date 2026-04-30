from __future__ import annotations

from typing import Any

from openai import APIStatusError, OpenAI

from app.settings import AppSettings, has_real_ark_key


class ArkClient:
    def __init__(self, settings: AppSettings, openai_client: Any | None = None) -> None:
        self.settings = settings
        self._openai_client = openai_client

    def complete(self, messages: list[dict[str, str]]) -> str:
        if not has_real_ark_key(self.settings.ark_api_key):
            raise RuntimeError("ARK_API_KEY is not configured")
        if not self.settings.ark_model:
            raise RuntimeError("ARK_MODEL is not configured")

        try:
            response = self._client().chat.completions.create(
                model=self.settings.ark_model,
                messages=messages,
            )
        except APIStatusError as exc:
            raise RuntimeError(_format_openai_status_error(exc)) from exc
        return _extract_chat_text(response)

    def stream_complete(self, messages: list[dict[str, str]]):
        if not has_real_ark_key(self.settings.ark_api_key):
            raise RuntimeError("ARK_API_KEY is not configured")
        if not self.settings.ark_model:
            raise RuntimeError("ARK_MODEL is not configured")

        try:
            stream = self._client().chat.completions.create(
                model=self.settings.ark_model,
                messages=messages,
                stream=True,
            )
        except APIStatusError as exc:
            raise RuntimeError(_format_openai_status_error(exc)) from exc
        for chunk in stream:
            content = _extract_stream_delta(chunk)
            if content:
                yield content

    def _client(self) -> Any:
        if self._openai_client is None:
            self._openai_client = OpenAI(
                base_url=self.settings.ark_base_url,
                api_key=self.settings.ark_api_key,
            )
        return self._openai_client


def _extract_chat_text(response: Any) -> str:
    try:
        content = response.choices[0].message.content
    except (AttributeError, IndexError, TypeError) as exc:
        raise RuntimeError("Ark returned an unexpected response shape") from exc
    if not content:
        raise RuntimeError("Ark returned an empty response")
    return str(content)


def _extract_stream_delta(chunk: Any) -> str:
    try:
        content = chunk.choices[0].delta.content
    except (AttributeError, IndexError, TypeError):
        return ""
    return str(content) if content else ""


def _format_openai_status_error(exc: APIStatusError) -> str:
    response = exc.response
    try:
        payload = response.json()
    except ValueError:
        return f"Ark request failed ({response.status_code}): {response.text[:500]}"

    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        code = error.get("code") or "UnknownCode"
        message = error.get("message") or "No message"
        error_type = error.get("type") or response.reason_phrase
        return f"Ark request failed ({response.status_code} {error_type}, {code}): {message}"

    return f"Ark request failed ({response.status_code}): {str(payload)[:500]}"
