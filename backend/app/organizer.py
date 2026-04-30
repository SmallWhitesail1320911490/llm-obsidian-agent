from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from app.storage import OrganizeJob, Storage


MANAGED_FOLDER = "LLM学习体系"


@dataclass(frozen=True)
class OrganizedNote:
    topic: str
    title: str
    body: str


class KnowledgeOrganizer:
    def __init__(self, vault_path: Path | str, storage: Storage, ark_client: object, managed_folder: str = MANAGED_FOLDER) -> None:
        self.vault_path = Path(vault_path)
        self.storage = storage
        self.ark_client = ark_client
        self.managed_folder = managed_folder

    def organize_job(self, job_id: int) -> OrganizeJob:
        job = self.storage.get_organize_job(job_id)
        if job is None:
            raise ValueError(f"Organize job {job_id} does not exist")

        self.storage.update_organize_job(job_id, status="running", error=None)
        try:
            note = self._build_note(job)
            relative_path = self._relative_article_path(note.topic)
            article_path = self.vault_path / relative_path
            article_path.parent.mkdir(parents=True, exist_ok=True)
            current = article_path.read_text(encoding="utf-8") if article_path.exists() else ""
            article_path.write_text(self._merge_article(current, note), encoding="utf-8")
            self.storage.upsert_topic_article(note.topic, relative_path.as_posix())
            self._write_index()
            return self.storage.update_organize_job(job_id, status="success", article_path=relative_path.as_posix(), error=None)
        except Exception as exc:
            return self.storage.update_organize_job(job_id, status="failed", error=str(exc))

    def _build_note(self, job: OrganizeJob) -> OrganizedNote:
        user = self.storage.get_message(job.user_message_id)
        assistant = self.storage.get_message(job.assistant_message_id)
        if user is None or assistant is None:
            raise ValueError("Organize job references missing messages")

        prompt = (
            "请把下面这一轮问答整理为 Obsidian 学习体系中的知识文章。"
            "不要逐字保存原始问答，要提炼成可复习的学习笔记。"
            "请严格使用以下格式输出：\n"
            "TOPIC: 一级主题/二级主题\n"
            "TITLE: 文章标题\n"
            "BODY:\n"
            "## 核心理解\n"
            "...\n\n"
            f"用户问题：{user.content}\n\n"
            f"模型回答：{assistant.content}"
        )
        content = self.ark_client.complete(
            [
                {"role": "system", "content": "你是一个严谨的个人知识库整理 agent，负责把问答沉淀为主题化学习笔记。"},
                {"role": "user", "content": prompt},
            ]
        )
        return parse_organized_note(content)

    def _relative_article_path(self, topic: str) -> Path:
        filename = sanitize_filename(topic.replace("/", "-")) + ".md"
        return Path(self.managed_folder) / filename

    def _merge_article(self, current: str, note: OrganizedNote) -> str:
        body = note.body.strip()
        if not current.strip():
            return f"# {note.title}\n\n> 主题：{note.topic}\n\n{body}\n"
        separator = "\n\n---\n\n"
        return current.rstrip() + separator + body + "\n"

    def _write_index(self) -> None:
        folder = self.vault_path / self.managed_folder
        folder.mkdir(parents=True, exist_ok=True)
        lines = ["# 学习地图", "", "这里汇总由 LLM 问答自动沉淀出的主题文章。", ""]
        for article in self.storage.list_topic_articles():
            title = Path(article.path).stem
            lines.append(f"- [[{title}]]")
        (folder / "学习地图.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_organized_note(content: str) -> OrganizedNote:
    topic_match = re.search(r"^TOPIC:\s*(.+)$", content, re.MULTILINE)
    title_match = re.search(r"^TITLE:\s*(.+)$", content, re.MULTILINE)
    body_match = re.search(r"^BODY:\s*\n([\s\S]+)$", content, re.MULTILINE)
    if not topic_match or not title_match or not body_match:
        raise ValueError("Organizer response must include TOPIC, TITLE, and BODY sections")
    return OrganizedNote(
        topic=topic_match.group(1).strip(),
        title=title_match.group(1).strip(),
        body=body_match.group(1).strip(),
    )


def sanitize_filename(value: str) -> str:
    cleaned = re.sub(r'[<>:"\\|?*\r\n\t]+', "-", value).strip(" .-")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned or "未命名主题"
