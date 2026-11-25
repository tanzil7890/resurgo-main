import pytest

from resurgo.core.types.grade import GradeResult
from resurgo.graders import calibrate, cohen_kappa


def _grade(item_id, passed, failed=False):
    return GradeResult(
        item_id=item_id,
        grader_id="g",
        grader_version="1",
        score=1.0 if passed else 0.0,
        passed=None if failed else passed,
        failed=failed,
    )


def test_confusion_accuracy_and_kappa():
    grades = [
        _grade("1", True),
        _grade("2", True),
        _grade("3", False),
        _grade("4", False),
        _grade("5", True),
        _grade("6", False, failed=True),
        _grade("7", True),
    ]
    labels = {"1": True, "2": False, "3": False, "4": True, "5": True, "6": True}
    result = calibrate(grades, labels)
    assert (result.true_positive, result.false_positive) == (2, 1)
    assert (result.true_negative, result.false_negative) == (1, 1)
    assert (result.compared, result.failed_grades, result.missing_labels) == (5, 1, 1)
    assert result.accuracy == pytest.approx(3 / 5)
    assert result.cohen_kappa == pytest.approx(1 / 6)
    assert result.grader_id == "g"


def test_kappa_known_values():
    assert cohen_kappa(10, 0, 10, 0) == pytest.approx(1.0)
    assert cohen_kappa(0, 10, 0, 10) == pytest.approx(-1.0)
    assert cohen_kappa(5, 0, 0, 0) is None
    assert cohen_kappa(0, 0, 0, 0) is None


def test_empty():
    result = calibrate([], {})
    assert (
        result.compared == 0 and result.accuracy is None and result.cohen_kappa is None
    )
