from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class DistillationDecision:
    decision: str
    reason: str
    confidence: float


EXPLICIT_SAVE_PATTERNS = (
    "记一下",
    "沉淀",
    "整理到",
    "写入 obsidian",
    "总结成文章",
    "做成笔记",
)

LEARNING_PATTERNS = (
    "什么是",
    "解释",
    "怎么",
    "如何",
    "为什么",
    "原理",
    "区别",
    "总结",
    "学习",
    "concept",
    "explain",
    "how",
    "why",
    "difference",
)

AMBIGUOUS_REFERENCE_PATTERNS = (
    "这个",
    "那个",
    "上面",
    "前面",
    "刚才",
    "这段",
    "这里",
    "它",
    "this",
    "that",
    "above",
)

LEARNING_CONTEXT_PATTERNS = (
    "概念",
    "关系",
    "内容",
    "方法",
    "代码",
    "观点",
    "例子",
    "原理",
    "知识点",
    "concept",
    "method",
    "code",
    "principle",
)

UNCLEAR_CONTEXT_PATTERNS = (
    "不够明确",
    "不太明确",
    "需要补充上下文",
    "需要更多上下文",
    "如果指",
    "取决于你指的是",
)


def decide_distillation(user_message: str, assistant_message: str) -> DistillationDecision:
    user = _normalize(user_message)
    assistant = _normalize(assistant_message)
    combined = f"{user} {assistant}"

    if _contains_any(combined, EXPLICIT_SAVE_PATTERNS):
        return DistillationDecision("save", "用户明确要求沉淀或整理", 0.98)

    if _is_standalone_greeting(user) or _is_greeting_or_polite_ping(user, assistant):
        return DistillationDecision("skip", "问候或礼貌性对话，不包含可复习知识点", 0.96)

    if _is_connectivity_test(user, assistant):
        return DistillationDecision("skip", "连通性/OK 测试，不适合写入知识库", 0.95)

    if _is_context_dependent_learning_candidate(user, assistant):
        return DistillationDecision("candidate", "上下文指代不明确，但可能包含可沉淀的学习内容", 0.68)

    if "不太确定你具体想问什么" in assistant or "不确定你具体想问什么" in assistant:
        return DistillationDecision("skip", "模型未理解问题，回答没有稳定知识价值", 0.9)

    if len(assistant) <= 12 and not _contains_any(user, ("什么是", "解释", "总结", "记一下", "沉淀")):
        return DistillationDecision("skip", "回答过短且知识价值不明确，已自动跳过", 0.88)

    if _contains_any(combined, LEARNING_PATTERNS) or _looks_like_explanation(assistant):
        return DistillationDecision("save", "包含概念解释、方法或可复习知识点", 0.86)

    return DistillationDecision("skip", "内容价值不明确，已自动跳过", 0.82)


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _contains_any(value: str, patterns: tuple[str, ...]) -> bool:
    return any(pattern in value for pattern in patterns)


def _is_greeting_or_polite_ping(user: str, assistant: str) -> bool:
    greeting = re.fullmatch(r"(你好|您好|hi|hello|哈喽|嗨|谢谢|多谢|thanks|thank you)[。！!,.， ]*", user)
    assistant_greeting = any(word in assistant for word in ("你好", "有什么可以帮", "不客气", "很高兴"))
    return bool(greeting and assistant_greeting)


def _is_standalone_greeting(user: str) -> bool:
    return bool(re.fullmatch(r"(你好|您好|hi|hello|哈喽|嗨|谢谢|多谢|thanks|thank you)[。！!,.， ]*", user))


def _is_connectivity_test(user: str, assistant: str) -> bool:
    user_is_test = any(needle in user for needle in ("请只回复 ok", "只回复 ok", "ping", "测试连通", "测试一下"))
    assistant_is_short = len(assistant) <= 16 or assistant in {"ok", "pong"}
    return user_is_test and assistant_is_short


def _looks_like_explanation(assistant: str) -> bool:
    explanation_markers = ("是指", "是一种", "是一个", "用于", "可以", "通常", "步骤", "原因", "例如")
    return len(assistant) >= 28 and any(marker in assistant for marker in explanation_markers)


def _is_context_dependent_learning_candidate(user: str, assistant: str) -> bool:
    has_reference = _contains_any(user, AMBIGUOUS_REFERENCE_PATTERNS)
    has_learning_context = _contains_any(user, LEARNING_CONTEXT_PATTERNS) or _contains_any(assistant, UNCLEAR_CONTEXT_PATTERNS)
    assistant_has_substance = len(assistant) >= 20
    return has_reference and has_learning_context and assistant_has_substance
