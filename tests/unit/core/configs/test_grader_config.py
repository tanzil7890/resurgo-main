import pytest

from resurgo.core.configs import GraderConfig
from resurgo.core.configs.params.grader_params import GraderParams
from resurgo.exceptions import ResurgoConfigError
from tests.unit.backtest.conftest import REPO_ROOT

_COMPOSITE = """
grader:
  id: sql_quality
  type: composite
  kwargs: {on_component_failure: ignore}
  components:
    - id: exec
      type: reward_function
      weight: 3
      kwargs: {function: sql_execution_match}
    - {id: exact, type: exact_match}
"""


def test_example_grader_config():
    config = GraderConfig.from_yaml(
        REPO_ROOT / "configs/examples/backtest_claims/grader.yaml"
    )
    config.finalize_and_validate()
    assert config.grader.type == "exact_match"


def test_composite_components_are_coerced():
    config = GraderConfig.from_str(_COMPOSITE)
    config.finalize_and_validate()
    first, second = config.grader.components
    assert isinstance(first, GraderParams) and first.weight == 3
    assert second.type == "exact_match"


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"id": "", "type": "exact_match"}, "not valid"),
        ({"id": "../x", "type": "exact_match"}, "not valid"),
        ({"id": "g", "type": ""}, "needs a type"),
        ({"id": "g", "type": "t", "version": " "}, "needs a version"),
        ({"id": "g", "type": "t", "pass_threshold": 1.5}, "pass_threshold"),
        ({"id": "g", "type": "t", "weight": -1}, "weight"),
        ({"id": "g", "type": "composite"}, "at least one component"),
        (
            {"id": "g", "type": "t", "components": [{"id": "a", "type": "t"}]},
            "only allowed",
        ),
        (
            {
                "id": "g",
                "type": "composite",
                "components": [{"id": "a", "type": "t"}, {"id": "a", "type": "t"}],
            },
            "duplicate component ids",
        ),
        (
            {
                "id": "g",
                "type": "composite",
                "components": [{"id": "a", "type": "t", "weight": 0}],
            },
            "add up to 0",
        ),
    ],
)
def test_validation(kwargs, match):
    with pytest.raises(ResurgoConfigError, match=match):
        GraderParams(**kwargs).finalize_and_validate()
