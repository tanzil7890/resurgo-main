from datetime import datetime, timezone

import pytest

from resurgo.backtest.exams.prompt_renderer import PromptRenderer, load_instructions
from resurgo.core.types import Role, WorkRecord
from resurgo.exceptions import ResurgoConfigError
from tests.unit.backtest.conftest import make_work_spec


def _record(**inputs) -> WorkRecord:
    return WorkRecord(
        record_id="R1",
        work_spec_id="claims",
        occurred_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
        inputs={"text": "Hail damage", "amount": 1200, **inputs},
        decision="approve",
    )


def test_renders_system_and_user_messages():
    config = make_work_spec(system_template="Rules:\n{instructions}")
    config.instructions_path = "unused.md"
    renderer = PromptRenderer(config, instructions="Approve small claims.")
    prompt = renderer.render(_record())
    assert [m.role for m in prompt.messages] == [Role.SYSTEM, Role.USER]
    assert prompt.messages[0].content == "Rules:\nApprove small claims."
    assert prompt.messages[1].content == "Claim: Hail damage\nAmount: 1200"
    assert renderer.instructions_hash is not None


def test_no_system_message_without_system_template():
    prompt = PromptRenderer(make_work_spec()).render(_record())
    assert [m.role for m in prompt.messages] == [Role.USER]
    assert PromptRenderer(make_work_spec()).instructions_hash is None


def test_missing_values_and_structured_values():
    config = make_work_spec()
    config.prompt.missing_value_text = "(none)"
    renderer = PromptRenderer(config)
    assert renderer.render_text(_record(text=None))[1] == "Claim: (none)\nAmount: 1200"
    _, user = renderer.render_text(_record(text={"b": 1, "a": [1]}))
    assert user.startswith('Claim: {"a": [1], "b": 1}')


def test_render_without_instructions_for_scanning():
    config = make_work_spec(system_template="{instructions}\nAmount {amount}")
    config.instructions_path = "unused.md"
    renderer = PromptRenderer(config, instructions="LONG PROCEDURE")
    system, _ = renderer.render_text(_record(), include_instructions=False)
    assert system == "Amount 1200"


def test_only_inputs_are_reachable():
    config = make_work_spec(user_template="{text}")
    config.prompt.user_template = "{decision}"
    with pytest.raises(ResurgoConfigError, match="not an input field"):
        PromptRenderer(config).render(_record())


def test_load_instructions(tmp_path):
    path = tmp_path / "procedure.md"
    path.write_text("  # Procedure\nApprove.\n")
    assert load_instructions(str(path)) == "# Procedure\nApprove."
    with pytest.raises(ResurgoConfigError, match="not found"):
        load_instructions(str(tmp_path / "missing.md"))
    other = tmp_path / "procedure.yaml"
    other.write_text("x: 1")
    with pytest.raises(ResurgoConfigError, match="Unsupported instructions"):
        load_instructions(str(other))
