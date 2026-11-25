import pytest

from resurgo.builders.graders import build_grader
from resurgo.core.configs.params.grader_params import GraderParams
from resurgo.core.types.grade import GradeInput
from resurgo.graders import CompositeGrader, ExactMatchGrader, FieldMatchGrader


def _items():
    return [
        GradeInput(item_id="a", decision={"x": 1, "y": 2}, reference={"x": 1, "y": 2}),
        GradeInput(item_id="b", decision={"x": 1, "y": 9}, reference={"x": 1, "y": 2}),
        GradeInput(item_id="c", decision={"x": 1}, reference=None),
    ]


def test_weighted_mean():
    grader = CompositeGrader(
        "c",
        components=[
            (ExactMatchGrader("exact"), 1.0),
            (FieldMatchGrader("fields"), 3.0),
        ],
    )
    a, b, c = grader.grade(_items())
    assert a.score == 1.0 and a.passed
    assert b.score == pytest.approx((0 + 3 * 0.5) / 4)
    assert b.details["components"] == {"exact": 0.0, "fields": 0.5}
    assert c.failed and "Component failed" in (c.error or "")


def test_ignore_failed_components():
    class Flaky(ExactMatchGrader):
        def _grade_one(self, item):
            if item.item_id == "b":
                raise RuntimeError("flaky")
            return super()._grade_one(item)

    grader = CompositeGrader(
        "c",
        components=[(Flaky("flaky"), 1.0), (FieldMatchGrader("fields"), 1.0)],
        on_component_failure="ignore",
    )
    a, b, c = grader.grade(_items())
    assert b.score == 0.5 and b.details["failed_components"] == ["flaky"]
    assert c.failed


def test_built_from_nested_config():
    grader = build_grader(
        GraderParams(
            id="c",
            type="composite",
            pass_threshold=0.9,
            components=[
                {"id": "exact", "type": "exact_match", "weight": 2},
                {"id": "fields", "type": "field_match"},
            ],
        )
    )
    assert isinstance(grader, CompositeGrader) and grader.pass_threshold == 0.9
    result = grader.grade(_items()[:1])[0]
    assert result.score == 1.0


def test_bad_policy():
    with pytest.raises(Exception, match="on_component_failure"):
        CompositeGrader(
            "c", components=[(ExactMatchGrader("e"), 1.0)], on_component_failure="skip"
        )
