from types import SimpleNamespace

import pytest

from resurgo.core.types import Conversation, Message, Role
from resurgo.core.types.grade import GradeInput
from resurgo.exceptions import ResurgoConfigError
from resurgo.graders import JudgeGrader
from tests.unit.backtest.conftest import REPO_ROOT


class StubJudge:
    """Records what it was asked and returns canned judgments."""

    inference_engine = None

    def __init__(self, judgments, placeholders=("request", "response", "reference")):
        self.prompt_template_placeholders = set(placeholders)
        self._judgments = list(judgments)
        self.calls: list[list[dict]] = []

    def judge(self, inputs):
        self.calls.append(inputs)
        return [
            SimpleNamespace(
                field_values={"judgment": j, "explanation": "why"}, aggregate_score=None
            )
            for j in self._judgments[: len(inputs)]
        ]


def _item(
    item_id: str = "1",
    reference: str | None = "Refund issued.",
    answer: str = "We refunded you.",
):
    return GradeInput(
        item_id=item_id,
        conversation=Conversation(
            messages=[
                Message(role=Role.SYSTEM, content="Be kind."),
                Message(role=Role.USER, content="Where is my refund?"),
                Message(role=Role.ASSISTANT, content=answer),
            ]
        ),
        reference=reference,
    )


def test_fills_placeholders_by_name_and_scores_booleans():
    judge = StubJudge([True, False])
    grader = JudgeGrader("g", judge=judge)
    first, second = grader.grade([_item("a"), _item("b")])
    assert judge.calls[0][0] == {
        "request": "Where is my refund?",
        "response": "We refunded you.",
        "reference": "Refund issued.",
    }
    assert (first.score, first.passed, first.explanation) == (1.0, True, "why")
    assert (second.score, second.passed) == (0.0, False)


def test_numeric_judgments_need_a_scale():
    assert JudgeGrader("g", judge=StubJudge([7]), score_scale=10).grade([_item()])[
        0
    ].score == pytest.approx(0.7)
    (result,) = JudgeGrader("g", judge=StubJudge([7])).grade([_item()])
    assert result.failed and "score_scale" in (result.error or "")


def test_aggregate_score_wins():
    class RubricStub(StubJudge):
        def judge(self, inputs):
            return [
                SimpleNamespace(field_values={}, aggregate_score=0.25) for _ in inputs
            ]

    (result,) = JudgeGrader("g", judge=RubricStub([])).grade([_item()])
    assert result.score == 0.25 and not result.passed


def test_explicit_mapping_trajectory_and_metadata():
    judge = StubJudge([True], placeholders=("transcript", "policy"))
    grader = JudgeGrader("g", judge=judge, input_fields={"policy": "metadata.policy"})
    item = _item()
    item.metadata["policy"] = "Refunds within 30 days."
    grader.grade([item])
    sent = judge.calls[0][0]
    assert sent["policy"] == "Refunds within 30 days."
    assert "[USER]\nWhere is my refund?" in sent["transcript"]


def test_per_item_problems_fail_only_that_item():
    judge = StubJudge([True])
    grader = JudgeGrader("g", judge=judge)
    ok, no_reference = grader.grade([_item("a"), _item("b", reference=None)])
    assert ok.score == 1.0
    assert no_reference.failed and "reference" in (no_reference.error or "")
    assert len(judge.calls[0]) == 1


def test_judge_outage_fails_every_item():
    class Broken(StubJudge):
        def judge(self, inputs):
            raise ConnectionError("judge API down")

    results = JudgeGrader("g", judge=Broken([])).grade([_item("a"), _item("b")])
    assert all(r.failed and "judge API down" in (r.error or "") for r in results)


def test_partial_results_from_a_model_judge():
    class Partial(StubJudge):
        inference_engine = object()

        def judge_partial(self, inputs):
            return SimpleNamespace(
                successful=[
                    (
                        0,
                        SimpleNamespace(
                            field_values={"judgment": True}, aggregate_score=None
                        ),
                    )
                ],
                failures={1: SimpleNamespace(error_message="rate limited")},
            )

    ok, failed = JudgeGrader("g", judge=Partial([])).grade([_item("a"), _item("b")])
    assert ok.score == 1.0
    assert failed.failed and failed.error == "rate limited"


def test_configuration_errors():
    with pytest.raises(ResurgoConfigError, match="no default source"):
        JudgeGrader("g", judge=StubJudge([], placeholders=("mystery",)))
    with pytest.raises(ResurgoConfigError, match="unknown source"):
        JudgeGrader("g", judge=StubJudge([]), input_fields={"request": "elsewhere"})
    with pytest.raises(ResurgoConfigError, match="judge_config"):
        JudgeGrader("g")


def test_rule_judge_from_a_real_config():
    config = REPO_ROOT / "configs/projects/judges/rule_based/regex_match_phone.yaml"
    grader = JudgeGrader("phone", judge_config=str(config))
    has_phone, no_phone = grader.grade(
        [
            _item("a", answer="Call us at 555-1234."),
            _item("b", answer="We will e-mail you."),
        ]
    )
    assert (has_phone.score, has_phone.passed) == (1.0, True)
    assert (no_phone.score, no_phone.passed) == (0.0, False)
