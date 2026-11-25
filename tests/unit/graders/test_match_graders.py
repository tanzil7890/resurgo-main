import pytest

from resurgo.builders.graders import build_grader
from resurgo.core.configs.params.grader_params import GraderParams
from resurgo.core.types.grade import GradeInput
from resurgo.exceptions import ResurgoConfigError
from resurgo.graders import ExactMatchGrader, FieldMatchGrader


def _item(decision, reference, item_id="1", parse_failed=False):
    return GradeInput(
        item_id=item_id,
        decision=decision,
        reference=reference,
        parse_failed=parse_failed,
    )


def test_exact_match_scores_and_passes():
    grader = ExactMatchGrader("g")
    right, wrong, unparsed, missing = grader.grade(
        [
            _item(" Approve", "approve", "a"),
            _item("deny", "approve", "b"),
            _item(None, "approve", "c", parse_failed=True),
            _item("deny", None, "d"),
        ]
    )
    assert (right.score, right.passed, right.item_id) == (1.0, True, "a")
    assert (wrong.score, wrong.passed) == (0.0, False)
    assert (unparsed.score, unparsed.failed, unparsed.details) == (
        0.0,
        False,
        {"parse_failed": True},
    )
    assert missing.failed and "no reference" in (missing.error or "")
    assert right.grader_id == "g" and right.grader_version == "1"


def test_exact_match_case_sensitive():
    grader = ExactMatchGrader("g", case_sensitive=True)
    assert grader.grade([_item("Approve", "approve")])[0].score == 0.0


def test_field_match_partial_credit_and_tolerance():
    grader = FieldMatchGrader(
        "g", weights={"amount": 2.0}, absolute_tolerance=0.5, pass_threshold=0.75
    )
    reference = {"amount": 100, "currency": "USD", "code": "A1"}
    (full,) = grader.grade(
        [_item({"amount": "100.4", "currency": "usd", "code": "a1"}, reference)]
    )
    assert full.score == 1.0 and full.passed
    (partial,) = grader.grade([_item({"amount": 90, "currency": "USD"}, reference)])
    assert partial.score == pytest.approx(1 / 4)
    assert partial.details["fields"] == {
        "amount": False,
        "code": False,
        "currency": True,
    }
    assert not partial.passed


def test_field_match_selected_fields_and_failures():
    grader = FieldMatchGrader("g", fields=["a", "missing_in_reference"])
    (result,) = grader.grade([_item({"a": 1, "b": 99}, {"a": 1, "b": 2})])
    assert result.score == 1.0
    (not_object,) = grader.grade([_item("text", {"a": 1})])
    assert not_object.score == 0.0 and not not_object.failed
    (bad_reference,) = grader.grade([_item({"a": 1}, "text")])
    assert bad_reference.failed
    (nothing,) = FieldMatchGrader("g", fields=["z"]).grade([_item({"a": 1}, {"a": 1})])
    assert nothing.failed


def test_built_from_config():
    grader = build_grader(
        GraderParams(id="g", type="exact_match", pass_threshold=0.5, version="3")
    )
    assert isinstance(grader, ExactMatchGrader)
    assert grader.pass_threshold == 0.5 and grader.version == "3"


def test_unknown_type_and_bad_kwargs():
    with pytest.raises(ResurgoConfigError, match="Unknown grader type"):
        build_grader(GraderParams(id="g", type="no_such_grader"))
    with pytest.raises(ResurgoConfigError, match="invalid kwargs"):
        build_grader(GraderParams(id="g", type="exact_match", kwargs={"nope": 1}))
