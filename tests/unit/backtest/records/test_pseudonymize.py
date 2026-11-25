import pytest

from resurgo.backtest.records.pseudonymize import Pseudonymizer
from resurgo.exceptions import ResurgoConfigError

KEY = "k" * 32


def test_same_key_gives_stable_pseudonyms():
    first = Pseudonymizer(KEY).pseudonym("A. Rivera", "worker")
    second = Pseudonymizer(KEY.encode()).pseudonym(" A. Rivera ", "worker")
    assert first == second
    assert first is not None and first.startswith("w_") and "Rivera" not in first


def test_different_keys_and_namespaces_give_different_pseudonyms():
    assert Pseudonymizer(KEY).pseudonym("x", "worker") != Pseudonymizer(
        "z" * 32
    ).pseudonym("x", "worker")
    pseudonymizer = Pseudonymizer(KEY)
    assert pseudonymizer.pseudonym("x", "worker") != pseudonymizer.pseudonym(
        "x", "case"
    )
    assert pseudonymizer.pseudonym("x", "case").startswith("c_")  # type: ignore[union-attr]


@pytest.mark.parametrize("value", [None, "", "  "])
def test_missing_values_stay_missing(value):
    assert Pseudonymizer(KEY).pseudonym(value, "worker") is None


def test_numbers_are_pseudonymized_as_text():
    pseudonymizer = Pseudonymizer(KEY)
    assert pseudonymizer.pseudonym(7, "case") == pseudonymizer.pseudonym("7", "case")


def test_short_key_is_rejected():
    with pytest.raises(ResurgoConfigError, match="at least 16"):
        Pseudonymizer("short")


def test_from_env(monkeypatch):
    monkeypatch.setenv("MY_KEY", KEY)
    assert Pseudonymizer.from_env("MY_KEY").pseudonym("x", "worker") == Pseudonymizer(
        KEY
    ).pseudonym("x", "worker")
    monkeypatch.delenv("MY_KEY")
    with pytest.raises(ResurgoConfigError, match="MY_KEY is not set"):
        Pseudonymizer.from_env("MY_KEY")
