import pytest

from resurgo.graders.comparison import normalize_text, values_equal


def test_normalize_text():
    assert (
        normalize_text("  A  b\n", case_sensitive=False, collapse_whitespace=True)
        == "a b"
    )
    assert (
        normalize_text(" A  b", case_sensitive=True, collapse_whitespace=False)
        == "A  b"
    )


@pytest.mark.parametrize(
    ("actual", "expected", "kwargs", "equal"),
    [
        ("Approve ", "approve", {}, True),
        ("Approve", "approve", {"case_sensitive": True}, False),
        (100, 100.0, {}, True),
        ("1,500", 1500, {}, True),
        (101, 100, {"absolute_tolerance": 1}, True),
        (102, 100, {"absolute_tolerance": 1}, False),
        (105, 100, {"relative_tolerance": 0.05}, True),
        ("abc", 1, {}, False),
        (True, 1, {}, False),
        (True, True, {}, True),
        ([1, "A"], [1, "a"], {}, True),
        ([1, 2], [2, 1], {}, False),
        ({"a": " X "}, {"a": "x"}, {}, True),
        ({"a": 1}, {"a": 1, "b": 2}, {}, False),
        (None, None, {}, True),
        (None, "x", {}, False),
    ],
)
def test_values_equal(actual, expected, kwargs, equal):
    assert values_equal(actual, expected, **kwargs) is equal
