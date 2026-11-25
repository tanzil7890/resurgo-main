from resurgo.backtest.hashing import canonical_json, input_hash, near_duplicate_hash


def test_input_hash_ignores_case_whitespace_and_key_order():
    assert input_hash({"a": "Hail  Damage ", "b": 1}) == input_hash(
        {"b": 1, "a": "hail damage"}
    )
    assert input_hash({"a": "hail"}) != input_hash({"a": "hail!"})


def test_near_duplicate_hash_ignores_numbers_and_punctuation():
    first = {"text": "Claim CLM-0001: hail damage", "amount": 100}
    second = {"text": "Claim CLM-0002 - hail damage", "amount": 250}
    assert input_hash(first) != input_hash(second)
    assert near_duplicate_hash(first) == near_duplicate_hash(second)


def test_canonical_json_is_stable():
    assert canonical_json({"b": 1, "a": [1, "é"]}) == '{"a":[1,"é"],"b":1}'
