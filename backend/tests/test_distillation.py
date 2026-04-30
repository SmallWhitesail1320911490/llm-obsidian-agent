from app.distillation import decide_distillation


def test_distillation_skips_greetings_and_connectivity_tests() -> None:
    decision = decide_distillation("你好", "你好！有什么可以帮你？")

    assert decision.decision == "skip"
    assert "问候" in decision.reason


def test_distillation_skips_standalone_greeting_even_when_answer_is_verbose() -> None:
    decision = decide_distillation("你好", "你好！我可以帮你解释概念、总结方法，也可以整理学习资料。")

    assert decision.decision == "skip"


def test_distillation_skips_ok_only_tests() -> None:
    decision = decide_distillation("请只回复 OK", "OK")

    assert decision.decision == "skip"
    assert "测试" in decision.reason


def test_distillation_saves_learning_questions() -> None:
    decision = decide_distillation("什么是闭包？", "闭包是函数和其词法环境的组合，可用于封装状态。")

    assert decision.decision == "save"
    assert decision.confidence >= 0.8


def test_distillation_skips_clearly_low_value_short_answers() -> None:
    decision = decide_distillation("这个怎么看？", "可以。")

    assert decision.decision == "skip"
    assert "价值" in decision.reason


def test_distillation_marks_context_dependent_learning_answers_as_candidate() -> None:
    decision = decide_distillation(
        "这个概念和上面的内容有什么关系？",
        "你说的“这个概念”还不够明确。如果指闭包，它和作用域有关；如果指异步，需要补充上下文。",
    )

    assert decision.decision == "candidate"
