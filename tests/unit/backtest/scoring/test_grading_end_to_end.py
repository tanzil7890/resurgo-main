"""Phase 3 completion check: grade a choice exam and SQL answers from config."""

import sqlite3
from contextlib import closing

from resurgo.backtest.exams import build_exam
from resurgo.backtest.records.importer import import_records
from resurgo.backtest.scoring import parse_decision
from resurgo.builders.graders import build_grader
from resurgo.core.configs import GraderConfig, WorkSpecConfig
from resurgo.core.types import Conversation, Message, Role
from resurgo.core.types.exam import ExamSplit
from resurgo.core.types.grade import GradeInput
from tests.unit.backtest.conftest import EXAMPLE_WORK_SPEC, REPO_ROOT


def _answer(task, text):
    return Conversation(
        messages=[*task.prompt.messages, Message(role=Role.ASSISTANT, content=text)]
    )


def test_choice_exam_graded_with_exact_match(workspace, monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    spec = WorkSpecConfig.from_yaml(EXAMPLE_WORK_SPEC)
    import_records(spec, workspace)
    exam = build_exam(spec, workspace, exam_id="phase3").exam
    tasks = exam.tasks(ExamSplit.OPEN) + exam.tasks(ExamSplit.SEALED)

    answers = []
    for index, task in enumerate(tasks):
        if index == 0:
            text = "I cannot decide."
        elif index % 2:
            text = f"Decision: {task.reference}"
        else:
            text = "deny" if task.reference != "deny" else "approve"
        answers.append(text)

    inputs = []
    for task, text in zip(tasks, answers):
        parsed = parse_decision(text, spec.decision)
        inputs.append(
            GradeInput(
                item_id=task.task_id,
                conversation=_answer(task, text),
                decision=parsed.value,
                parse_failed=not parsed.ok,
                reference=task.reference,
            )
        )
    grader = build_grader(
        GraderConfig.from_yaml("configs/examples/backtest_claims/grader.yaml")
    )
    results = grader.grade(inputs)

    assert [r.item_id for r in results] == [t.task_id for t in tasks]
    assert results[0].score == 0.0 and results[0].details == {"parse_failed": True}
    for index, result in enumerate(results[1:], start=1):
        assert result.score == (1.0 if index % 2 else 0.0)
        assert result.grader_id == "claims_exact" and not result.failed


def test_sql_answers_graded_with_execution_match(tmp_path):
    db = tmp_path / "sales.sqlite"
    with closing(sqlite3.connect(db)) as conn:
        conn.executescript(
            "CREATE TABLE sales (region TEXT, amount INTEGER);"
            "INSERT INTO sales VALUES ('north', 5), ('south', 7), ('north', 3);"
        )
        conn.commit()
    config = GraderConfig.from_str(
        f"""
grader:
  id: sql_execution
  type: reward_function
  kwargs:
    function: sql_execution_match
    extra_info:
      tools_kwargs:
        run_sql:
          create_kwargs:
            db_path: "{db}"
"""
    )
    grader = build_grader(config)
    gold = "SELECT region, SUM(amount) FROM sales GROUP BY region"
    answers = {
        "right": (
            "```sql\nSELECT region, sum(amount) AS total FROM sales GROUP BY 1\n```"
        ),
        "wrong": "```sql\nSELECT region, MAX(amount) FROM sales GROUP BY region\n```",
        "broken": "```sql\nSELEC nonsense\n```",
    }
    results = grader.grade(
        [
            GradeInput(item_id=name, response=text, reference=gold)
            for name, text in answers.items()
        ]
    )
    assert {r.item_id: r.score for r in results} == {
        "right": 1.0,
        "wrong": 0.0,
        "broken": 0.0,
    }
    assert not any(r.failed for r in results)
