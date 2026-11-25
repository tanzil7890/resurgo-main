from resurgo.core.types.grade import GradeInput
from resurgo.graders import ItemGrader, Score, clip_score


class Doubler(ItemGrader):
    default_pass_threshold = 0.6

    def _grade_one(self, item):
        if item.item_id == "boom":
            raise ValueError("cannot grade")
        if item.item_id == "bad-details":
            return Score(1.0, details={"obj": object()})
        return Score(float(item.decision) * 2)  # type: ignore[arg-type]


def test_results_keep_order_clip_scores_and_isolate_failures():
    grader = Doubler("d")
    results = grader.grade(
        [
            GradeInput(item_id="a", decision=0.25),
            GradeInput(item_id="boom", decision=0.0),
            GradeInput(item_id="b", decision=0.9),
            GradeInput(item_id="bad-details", decision=0.0),
        ]
    )
    assert [r.item_id for r in results] == ["a", "boom", "b", "bad-details"]
    assert (results[0].score, results[0].passed) == (0.5, False)
    assert results[1].failed and results[1].passed is None
    assert results[1].error == "ValueError: cannot grade"
    assert (results[2].score, results[2].passed) == (1.0, True)
    assert results[3].failed


def test_threshold_override_and_clip():
    assert (
        Doubler("d", pass_threshold=0.4)
        .grade([GradeInput(item_id="a", decision=0.25)])[0]
        .passed
    )
    assert clip_score(-1) == 0.0 and clip_score(2) == 1.0
