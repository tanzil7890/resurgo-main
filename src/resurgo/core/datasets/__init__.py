# Copyright 2025 - Oumi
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

"""Core datasets module for the Resurgo library.

This module provides base classes for different types of datasets used in
the Resurgo framework. These base classes serve as foundations for creating custom
datasets for various machine learning tasks.

These base classes can be extended to create custom datasets tailored to specific
machine learning tasks within the Resurgo framework.

For more detailed information on each class, please refer to their respective
documentation.
"""

from resurgo.core.datasets.base_dpo_dataset import (
    BaseDpoDataset,
    BaseExperimentalDpoDataset,
)
from resurgo.core.datasets.base_grpo_dataset import BaseExperimentalGrpoDataset
from resurgo.core.datasets.base_iterable_dataset import BaseIterableDataset
from resurgo.core.datasets.base_kto_dataset import BaseExperimentalKtoDataset
from resurgo.core.datasets.base_map_dataset import BaseMapDataset
from resurgo.core.datasets.base_pretraining_dataset import BasePretrainingDataset
from resurgo.core.datasets.base_rubric_dataset import BaseRubricDataset
from resurgo.core.datasets.base_sft_dataset import BaseSftDataset
from resurgo.core.datasets.packed_sft_dataset import PackedSftDataset
from resurgo.core.datasets.pretraining_async_text_dataset import (
    PretrainingAsyncTextDataset,
)
from resurgo.core.datasets.vision_language_dataset import VisionLanguageSftDataset
from resurgo.core.datasets.vision_language_dpo_dataset import VisionLanguageDpoDataset

__all__ = [
    "BaseDpoDataset",
    "BaseExperimentalDpoDataset",
    "BaseExperimentalGrpoDataset",
    "BaseIterableDataset",
    "BaseExperimentalKtoDataset",
    "BaseMapDataset",
    "BasePretrainingDataset",
    "BaseRubricDataset",
    "BaseSftDataset",
    "PackedSftDataset",
    "PretrainingAsyncTextDataset",
    "VisionLanguageSftDataset",
    "VisionLanguageDpoDataset",
]
