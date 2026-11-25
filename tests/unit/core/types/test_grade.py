import pydantic
import pytest

from resurgo.core.types import Conversation, Message, Role
from resurgo.core.types.grade import GradeInput, GradeResult


def test_response_text_prefers_explicit_response():
    conversation = Conversation(
        messages=[
            Message(role=Role.USER, content="q"),
            Message(role=Role.ASSISTANT, content="first"),
            Message(role=Role.ASSISTANT, content="final"),
        ]
    )
    assert GradeInput(item_id="1", conversation=conversation).response_text() == "final"
    assert (
        GradeInput(
            item_id="1", conversation=conversation, response="raw"
        ).response_text()
        == "raw"
    )
    assert GradeInput(item_id="1").response_text() == ""


@pytest.mark.parametrize("score", [-0.1, 1.01, float("nan")])
def test_scores_must_be_in_unit_interval(score):
    with pytest.raises(pydantic.ValidationError):
        GradeResult(item_id="1", grader_id="g", grader_version="1", score=score)


def test_result_round_trip():
    result = GradeResult(
        item_id="1",
        grader_id="g",
        grader_version="2",
        score=0.5,
        passed=False,
        details={"fields": {"a": True}},
    )
    assert GradeResult.model_validate_json(result.model_dump_json()) == result
    assert result.created_at.tzinfo is not None
