from datetime import datetime, timezone

from resurgo.core.types import Conversation, Message, Role
from resurgo.core.types.exam import (
    ACCURACY_QUALITIES,
    EVALUATION_SPLITS,
    ExamManifest,
    ExamSplit,
    ExamTask,
    ReferenceQuality,
)

UTC = timezone.utc


def test_task_round_trip_with_conversation():
    task = ExamTask(
        task_id="R1",
        record_id="R1",
        split=ExamSplit.OPEN,
        prompt=Conversation(
            messages=[
                Message(role=Role.SYSTEM, content="Procedure"),
                Message(role=Role.USER, content="Claim: hail"),
            ]
        ),
        reference="approve",
        reference_quality=ReferenceQuality.VALIDATED,
        human_decision="approve",
        occurred_at=datetime(2025, 1, 1, tzinfo=UTC),
        strata={"region": "north"},
    )
    restored = ExamTask.model_validate_json(task.model_dump_json(exclude_none=True))
    assert restored == task
    assert restored.prompt.messages[1].content == "Claim: hail"


def test_overturned_task_has_no_reference():
    task = ExamTask(
        task_id="R1",
        record_id="R1",
        split="sealed",  # type: ignore[arg-type]
        prompt=Conversation(messages=[Message(role=Role.USER, content="x")]),
        reference_quality="overturned",  # type: ignore[arg-type]
        human_decision="deny",
        occurred_at=datetime(2025, 1, 1, tzinfo=UTC),
    )
    assert task.reference is None and task.split == ExamSplit.SEALED


def test_manifest_round_trip():
    manifest = ExamManifest(
        exam_id="e1",
        work_spec_id="claims",
        work_spec_hash="h",
        decision_type="choice",
        created_at=datetime(2025, 1, 1, tzinfo=UTC),
        record_time_range=(
            datetime(2024, 1, 1, tzinfo=UTC),
            datetime(2024, 12, 1, tzinfo=UTC),
        ),
        content_hash="c",
    )
    assert ExamManifest.model_validate_json(manifest.model_dump_json()) == manifest


def test_split_and_quality_groups():
    assert ExamSplit.TRAIN not in EVALUATION_SPLITS
    assert ReferenceQuality.UNVALIDATED not in ACCURACY_QUALITIES
    assert ReferenceQuality.OVERTURNED not in ACCURACY_QUALITIES
