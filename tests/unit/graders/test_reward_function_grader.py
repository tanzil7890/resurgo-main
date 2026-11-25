import sqlite3
from contextlib import closing

import pytest

from resurgo.core.registry import RegistryType, register
from resurgo.core.registry.registry import REGISTRY
from resurgo.core.types.grade import GradeInput
from resurgo.exceptions import ResurgoConfigError
from resurgo.graders import RewardFunctionGrader


@pytest.fixture
def scaled_reward():
    name = "test_scaled_reward_for_grader"

    def reward(data_source, solution_str, ground_truth, extra_info, bonus=0):
        if solution_str == "boom":
            raise RuntimeError("gold query failed")
        if solution_str == "dict":
            return {"score": 5, "note": "ok"}
        if solution_str == "text":
            return "high"
        base = 10 if solution_str == ground_truth else 0
        return base + bonus + extra_info.get("offset", 0)

    if not REGISTRY.contains(name, RegistryType.REWARD_FUNCTION):
        register(name, RegistryType.REWARD_FUNCTION)(reward)
    return name


def test_scales_and_merges_extra_info(scaled_reward):
    grader = RewardFunctionGrader(
        "g",
        function=scaled_reward,
        score_max=10,
        extra_info={"offset": 0},
        function_kwargs={"bonus": 0},
    )
    right, wrong, shifted = grader.grade(
        [
            GradeInput(item_id="a", response="x", reference="x"),
            GradeInput(item_id="b", response="y", reference="x"),
            GradeInput(
                item_id="c",
                response="y",
                reference="x",
                metadata={"extra_info": {"offset": 5}},
            ),
        ]
    )
    assert (right.score, right.passed) == (1.0, True)
    assert (wrong.score, wrong.passed) == (0.0, False)
    assert shifted.score == 0.5 and shifted.details["raw_score"] == 5.0


def test_dict_outputs_errors_and_missing_reference(scaled_reward):
    grader = RewardFunctionGrader("g", function=scaled_reward, score_max=10)
    as_dict, boom, text, missing = grader.grade(
        [
            GradeInput(item_id="a", response="dict", reference="x"),
            GradeInput(item_id="b", response="boom", reference="x"),
            GradeInput(item_id="c", response="text", reference="x"),
            GradeInput(item_id="d", response="x", reference=None),
        ]
    )
    assert as_dict.score == 0.5 and as_dict.details["note"] == "ok"
    assert boom.failed and "gold query failed" in (boom.error or "")
    assert text.failed and "not a number" in (text.error or "")
    assert missing.failed


def test_unknown_function_and_bad_range():
    with pytest.raises(ResurgoConfigError, match="not registered"):
        RewardFunctionGrader("g", function="no_such_reward")
    with pytest.raises(ResurgoConfigError, match="must name a reward"):
        RewardFunctionGrader("g")
    with pytest.raises(ResurgoConfigError, match="score_max"):
        RewardFunctionGrader("g", function="sql_execution_match", score_max=0)


def test_sql_execution_match(tmp_path):
    db = tmp_path / "shop.sqlite"
    with closing(sqlite3.connect(db)) as conn:
        conn.executescript(
            "CREATE TABLE orders (id INTEGER, total REAL);"
            "INSERT INTO orders VALUES (1, 10.0), (2, 25.5), (3, 7.25);"
        )
        conn.commit()
    grader = RewardFunctionGrader(
        "sql",
        function="sql_execution_match",
        extra_info={
            "tools_kwargs": {"run_sql": {"create_kwargs": {"db_path": str(db)}}}
        },
    )
    gold = "SELECT count(*) FROM orders WHERE total > 8"
    right, wrong, garbage = grader.grade(
        [
            GradeInput(
                item_id="a",
                response="```sql\nSELECT COUNT(id) FROM orders WHERE total > 8.0\n```",
                reference=gold,
            ),
            GradeInput(
                item_id="b", response="SELECT count(*) FROM orders", reference=gold
            ),
            GradeInput(item_id="c", response="DROP TABLE orders", reference=gold),
        ]
    )
    assert (right.score, wrong.score, garbage.score) == (1.0, 0.0, 0.0)
    assert not garbage.failed
