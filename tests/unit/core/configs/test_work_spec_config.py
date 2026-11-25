import pytest

from resurgo.core.configs import WorkSpecConfig
from resurgo.core.configs.params.work_spec_params import (
    DecisionParams,
    DecisionType,
    FieldMappingParams,
    FieldRole,
    OutcomeParams,
    template_placeholders,
)
from resurgo.core.configs.params.workspace_params import WorkspaceParams
from resurgo.exceptions import ResurgoConfigError
from tests.unit.backtest.conftest import EXAMPLE_WORK_SPEC, make_work_spec

_YAML = """
work_spec_id: claims
instructions_path: procedure.md
records:
  path: data/claims.csv
  fields:
    claim_id: {role: id}
    decided_at: {role: TIME}
    claim_text: {role: input}
    decision: {role: decision}
    appeal: {role: outcome}
decision:
  type: CHOICE
  choices: [approve, deny]
outcome:
  confirms_when: {appeal: [none, null]}
prompt:
  system_template: "Procedure:\\n{instructions}"
  user_template: "Claim: {claim_text}"
"""


def test_parses_lowercase_and_uppercase_names_from_yaml():
    config = WorkSpecConfig.from_str(_YAML)
    config.finalize_and_validate()
    assert config.records.fields["decided_at"].field_role == FieldRole.TIME
    assert config.decision.decision_type == DecisionType.CHOICE
    assert config.outcome.confirms_when == {"appeal": ["none", None]}
    assert config.records.resolved_format() == "csv"


def test_example_work_spec_is_valid():
    config = WorkSpecConfig.from_yaml(EXAMPLE_WORK_SPEC)
    config.finalize_and_validate()


def test_valid_spec_passes():
    make_work_spec().finalize_and_validate()


def _expect_error(config: WorkSpecConfig, match: str) -> None:
    with pytest.raises(ResurgoConfigError, match=match):
        config.finalize_and_validate()


@pytest.mark.parametrize("missing_role", ["id", "time", "decision"])
def test_requires_exactly_one_of_each_single_role(missing_role):
    fields = {"i": "id", "t": "time", "x": "input", "d": "decision"}
    fields = {k: v for k, v in fields.items() if v != missing_role}
    _expect_error(
        make_work_spec(fields=fields, user_template="{x}", outcome=OutcomeParams()),
        f"exactly one field with role '{missing_role}'",
    )


def test_rejects_two_decision_fields():
    fields = {"i": "id", "t": "time", "x": "input", "d": "decision", "d2": "decision"}
    _expect_error(
        make_work_spec(fields=fields, user_template="{x}", outcome=OutcomeParams()),
        "exactly one field with role 'decision'",
    )


def test_rejects_two_worker_fields():
    fields = {"i": "id", "t": "time", "x": "input", "d": "decision"}
    fields.update({"w1": "worker", "w2": "worker"})
    _expect_error(
        make_work_spec(fields=fields, user_template="{x}", outcome=OutcomeParams()),
        "at most one field with role 'worker'",
    )


def test_requires_an_input_field():
    fields = {"i": "id", "t": "time", "d": "decision"}
    _expect_error(
        make_work_spec(fields=fields, user_template="hi", outcome=OutcomeParams()),
        "at least one field with role 'input'",
    )


@pytest.mark.parametrize("leaked", ["decision", "appeal", "worker", "region", "nope"])
def test_templates_may_only_use_input_fields(leaked):
    _expect_error(
        make_work_spec(user_template=f"Claim: {{text}} {{{leaked}}}"),
        "not input fields",
    )


def test_system_template_may_only_use_inputs_and_instructions():
    _expect_error(make_work_spec(system_template="{decision}"), "system_template uses")


def test_instructions_placeholder_needs_a_file():
    _expect_error(
        make_work_spec(system_template="{instructions}"), "instructions_path is not set"
    )


@pytest.mark.parametrize(
    "template", ["{}", "{0}", "{text!r}", "{text:>10}", "{text.upper}", "{text[0]}"]
)
def test_rejects_non_plain_placeholders(template):
    _expect_error(make_work_spec(user_template=template), "prompt.user_template")


def test_template_placeholders_and_escaped_braces():
    assert template_placeholders("a {x} {{literal}} {Claim Text}") == {
        "x",
        "Claim Text",
    }
    with pytest.raises(ValueError):
        template_placeholders("unbalanced {")


def test_rejects_unknown_role():
    config = make_work_spec()
    config.records.fields["text"] = FieldMappingParams(role="secret")
    _expect_error(config, "Unknown field role")


def test_available_at_only_on_inputs():
    config = make_work_spec(available_at={"decision": "x"})
    _expect_error(config, "only allowed on fields with role 'input'")


def test_available_at_must_not_be_a_used_field():
    config = make_work_spec(available_at={"text": "amount"})
    _expect_error(config, "must be an unlisted column")


def test_outcome_rules_must_name_outcome_fields():
    config = make_work_spec(outcome=OutcomeParams(confirms_when={"text": ["x"]}))
    _expect_error(config, "not fields with role 'outcome'")


def test_corrected_decision_field_must_be_an_outcome():
    config = make_work_spec(outcome=OutcomeParams(corrected_decision_field="amount"))
    _expect_error(config, "corrected_decision_field")


def test_outcome_rule_lists_cannot_be_empty():
    config = make_work_spec(outcome=OutcomeParams(confirms_when={"appeal": []}))
    _expect_error(config, "at least one value")


@pytest.mark.parametrize(
    ("decision", "match"),
    [
        (DecisionParams(type="choice", choices=["only"]), "at least two choices"),
        (DecisionParams(type="choice", choices=["Yes", "yes"]), "must be unique"),
        (DecisionParams(type="text", choices=["a", "b"]), "only allowed for 'choice'"),
        (DecisionParams(type="text", json_schema={"type": "object"}), "only allowed"),
        (DecisionParams(type="json", json_schema={"type": 12}), "not a valid JSON"),
        (DecisionParams(type="vote"), "Unknown decision type"),
    ],
)
def test_decision_validation(decision, match):
    _expect_error(make_work_spec(decision=decision), match)


def test_case_sensitive_choices_may_differ_in_case():
    decision = DecisionParams(
        type="choice", choices=["Yes", "yes"], case_sensitive=True
    )
    make_work_spec(decision=decision).finalize_and_validate()


def test_canonical_choice():
    decision = DecisionParams(type="choice", choices=["Approve", "Deny"])
    assert decision.canonical_choice("  approve ") == "Approve"
    assert decision.canonical_choice("maybe") is None
    assert decision.canonical_choice(None) is None


def test_rejects_bad_work_spec_id():
    config = make_work_spec()
    config.work_spec_id = "../escape"
    _expect_error(config, "work_spec_id")


def test_rejects_unknown_timezone_and_format():
    config = make_work_spec()
    config.records.timezone = "Mars/Olympus"
    _expect_error(config, "not a known time zone")
    config = make_work_spec()
    config.records.path = "records.xml"
    _expect_error(config, "Unsupported record format")


def test_input_field_cannot_be_named_instructions():
    fields = {"i": "id", "t": "time", "instructions": "input", "d": "decision"}
    _expect_error(
        make_work_spec(fields=fields, user_template="x", outcome=OutcomeParams()),
        "reserved",
    )


def test_bad_workspace_project_name():
    config = make_work_spec()
    config.workspace = WorkspaceParams(project="no spaces")
    _expect_error(config, "not a valid name")


def test_content_hash_ignores_workspace_but_tracks_content():
    first = make_work_spec(workspace_dir="a")
    second = make_work_spec(workspace_dir="b")
    assert first.content_hash() == second.content_hash()
    assert first.workspace.workspace_dir == "a"
    third = make_work_spec(user_template="Claim: {text}")
    assert third.content_hash() != first.content_hash()
