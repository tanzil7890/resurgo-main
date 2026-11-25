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

"""Where a project's workspace lives on disk."""

from dataclasses import dataclass

from resurgo.core.configs.params.base_params import BaseParams
from resurgo.exceptions import ResurgoConfigError
from resurgo.utils.workspace import is_valid_identifier


@dataclass
class WorkspaceParams(BaseParams):
    """Location of a project's workspace."""

    workspace_dir: str = "output/workspace"
    """Directory holding one folder per project. The default is ignored by git."""

    project: str = ""
    """Project name. When empty, the caller supplies a default, such as the
    work spec id."""

    allow_unignored_git_path: bool = False
    """Allow a workspace inside a git work tree that git does not ignore."""

    def __finalize_and_validate__(self) -> None:
        """Validates the directory and project name."""
        if not self.workspace_dir or not self.workspace_dir.strip():
            raise ResurgoConfigError("WorkspaceParams.workspace_dir cannot be empty.")
        if self.project and not is_valid_identifier(self.project):
            raise ResurgoConfigError(
                f"WorkspaceParams.project {self.project!r} is not a valid name: use "
                "letters, digits, '_', '.' or '-', starting with a letter or digit."
            )
