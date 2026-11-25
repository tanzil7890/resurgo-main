# Copyright 2026 - Resurgo
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Build graders from config."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from resurgo.core.configs.grader_config import GraderConfig
from resurgo.core.configs.params.grader_params import GraderParams
from resurgo.core.registry import REGISTRY, RegistryType
from resurgo.exceptions import ResurgoConfigError

if TYPE_CHECKING:
    from resurgo.graders.base_grader import BaseGrader


def build_grader(params: GraderParams | GraderConfig) -> BaseGrader:
    """Constructs the grader described by ``params``.

    Raises:
        ResurgoConfigError: If the config is invalid or names an unknown type.
    """
    # Importing the package registers the built-in graders.
    import resurgo.graders  # noqa: F401

    if isinstance(params, GraderConfig):
        params = params.grader
    params.finalize_and_validate()
    cls = REGISTRY.get(params.type, RegistryType.GRADER)
    if cls is None:
        known = sorted(REGISTRY.get_all(RegistryType.GRADER))
        raise ResurgoConfigError(
            f"Unknown grader type {params.type!r}. Known types: {known}."
        )
    from resurgo.graders.base_grader import BaseGrader

    grader_cls = cast(type[BaseGrader], cls)
    try:
        return grader_cls.from_params(params)
    except TypeError as e:
        raise ResurgoConfigError(
            f"Grader {params.id!r} ({params.type}): invalid kwargs: {e}"
        ) from e
