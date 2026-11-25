import pytest

from resurgo.core.configs.params.redaction_params import RedactionParams
from resurgo.exceptions import ResurgoConfigError
from resurgo.traces.redaction import BUILTIN_PATTERNS, Redactor


def _redactor(**kwargs) -> Redactor:
    return Redactor.from_params(RedactionParams(**kwargs))


def test_default_patterns_redact_email_card_and_key():
    redactor = _redactor()
    text = (
        "Mail jane.doe+x@mail.example.co.uk, card 4111 1111 1111 1111, "
        "key sk-abcdefghijklmnopqrstu"
    )
    result = redactor.redact_text(text)
    assert "jane.doe" not in result and "4111" not in result and "sk-abc" not in result
    assert "[REDACTED_EMAIL]" in result
    assert "[REDACTED_CREDIT_CARD]" in result
    assert "[REDACTED_SECRET_KEY]" in result
    assert redactor.counts == {"email": 1, "credit_card": 1, "secret_key": 1}


def test_card_like_numbers_failing_luhn_are_kept():
    redactor = _redactor()
    assert (
        redactor.redact_text("Policy 1234 5678 9012 3456")
        == "Policy 1234 5678 9012 3456"
    )


def test_default_patterns_leave_amounts_and_dates_alone():
    redactor = _redactor()
    text = "Amount 1500000 on 2025-03-01 at 10:30, ref CLM-00017"
    assert redactor.redact_text(text) == text


def test_phone_is_opt_in():
    text = "Call +1 (415) 555-0100"
    assert _redactor().redact_text(text) == text
    assert "555" not in _redactor(patterns=["phone"]).redact_text(text)


def test_redact_value_recurses_and_drops_fields():
    redactor = _redactor(drop_fields=["ssn"])
    value = {"a": ["x@y.io", {"ssn": "123", "b": "ok"}], "n": 5, "none": None}
    assert redactor.redact_value(value) == {
        "a": ["[REDACTED_EMAIL]", {"b": "ok"}],
        "n": 5,
        "none": None,
    }
    assert redactor.counts["dropped_field:ssn"] == 1


def test_custom_pattern_and_replacement():
    redactor = _redactor(
        patterns=[], custom_patterns={"claim_no": r"CLM-\d+"}, replacement="<{name}>"
    )
    assert redactor.redact_text("see CLM-0042") == "see <CLAIM_NO>"


def test_disabled_redactor_changes_nothing():
    redactor = _redactor(enabled=False)
    assert redactor.is_noop
    value = {"email": "x@y.io"}
    assert redactor.redact_value(value) is value


def test_unknown_builtin_pattern_is_an_error():
    with pytest.raises(ResurgoConfigError, match="Unknown redaction pattern"):
        _redactor(patterns=["passport"])


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"custom_patterns": {"bad name": "x"}}, "letters, digits"),
        ({"custom_patterns": {"x": "("}}, "not a valid regular expression"),
        ({"replacement": "{other}"}, "only use the {name} placeholder"),
    ],
)
def test_params_validation(kwargs, match):
    with pytest.raises(ResurgoConfigError, match=match):
        RedactionParams(**kwargs).finalize_and_validate()


def test_builtin_patterns_compile():
    import re

    for pattern in BUILTIN_PATTERNS.values():
        re.compile(pattern)
