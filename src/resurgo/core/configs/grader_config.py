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

"""Configuration file describing a grader."""

from dataclasses import dataclass, field

from resurgo.core.configs.base_config import BaseConfig
from resurgo.core.configs.params.grader_params import GraderParams


@dataclass
class GraderConfig(BaseConfig):
    """A grader, as stored in a YAML file.

    Example:
        .. code-block:: yaml

            grader:
              id: sql_execution
              type: reward_function
              kwargs:
                function: sql_execution_match
    """

    grader: GraderParams = field(default_factory=GraderParams)
    """The grader."""
