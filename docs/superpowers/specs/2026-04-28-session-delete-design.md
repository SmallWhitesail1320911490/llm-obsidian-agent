# Session Delete Design

## Goal

Allow users to remove old chat sessions from the local history list without affecting the Obsidian knowledge base.

## Behavior

- Add `DELETE /api/sessions/{id}`.
- Deleting a session removes the session row, its messages, and related organize jobs from SQLite through cascading foreign keys.
- Topic article mappings and Markdown files in Obsidian are preserved because they represent already distilled knowledge.
- The frontend shows a per-session trash button. Before deletion, it asks for confirmation and explains that Obsidian notes are not removed.
- If the deleted session is currently open, the chat area returns to the new-session state.

## Verification

- Storage test verifies cascade deletion and preserved topic articles.
- API test verifies successful deletion and 404 for missing sessions.
- Frontend test verifies confirmation, API call, and list refresh.
