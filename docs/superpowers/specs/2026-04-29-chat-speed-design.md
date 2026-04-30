# Chat Speed Design

## Problem

The previous chat path waited for Ark to finish the entire answer before the frontend could render anything. Long answers and long session history made the app feel much slower than web LLM products, which normally stream tokens immediately.

## Changes

- Add `ArkClient.stream_complete()` using OpenAI-compatible `chat.completions.create(..., stream=True)`.
- Add `POST /api/chat/stream`, returning server-sent events:
  - `delta` events for visible token chunks.
  - `meta` event for `session_id`, `organize_job_id`, and distillation decision.
  - `done` event when the response is complete.
- Keep the existing `POST /api/chat` endpoint for compatibility and tests.
- Limit prompt history with `CHAT_HISTORY_LIMIT`, defaulting to 12 recent messages.
- Update the frontend to optimistically add the user message and an assistant draft, append streamed deltas live, then refresh session/job metadata after the final event.

## Non-Goals

- No model switching UI yet.
- No cancellation button yet.
- No deletion of Obsidian notes or changes to the organizer behavior.

## Verification

- Backend tests cover streaming chunks, SSE metadata, and bounded history.
- Frontend build verifies the streaming client types and integration.
