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

"""Vision-Language datasets module."""

from resurgo.datasets.vision_language.coco_captions import COCOCaptionsDataset
from resurgo.datasets.vision_language.docmatix import DocmatixDataset
from resurgo.datasets.vision_language.flickr30k import Flickr30kDataset
from resurgo.datasets.vision_language.geometry3k import Geometry3kDataset
from resurgo.datasets.vision_language.huggingface import HuggingFaceVisionDataset
from resurgo.datasets.vision_language.llava_instruct_mix_vsft import (
    LlavaInstructMixVsftDataset,
)
from resurgo.datasets.vision_language.lmms_lab_multimodal_open_r1 import (
    LmmsLabMultimodalOpenR1Dataset,
)
from resurgo.datasets.vision_language.mnist_sft import MnistSftDataset
from resurgo.datasets.vision_language.pixmo_ask_model_anything import (
    PixmoAskModelAnythingDataset,
)
from resurgo.datasets.vision_language.pixmo_cap import PixmoCapDataset
from resurgo.datasets.vision_language.pixmo_cap_qa import PixmoCapQADataset
from resurgo.datasets.vision_language.rlaif_v import OpenbmbRlaifVDataset
from resurgo.datasets.vision_language.the_cauldron import TheCauldronDataset
from resurgo.datasets.vision_language.vision_dpo_jsonlines import (
    VisionDpoJsonlinesDataset,
)
from resurgo.datasets.vision_language.vision_jsonlines import VLJsonlinesDataset
from resurgo.datasets.vision_language.vqav2_small import Vqav2SmallDataset

__all__ = [
    "COCOCaptionsDataset",
    "DocmatixDataset",
    "Flickr30kDataset",
    "Geometry3kDataset",
    "HuggingFaceVisionDataset",
    "LlavaInstructMixVsftDataset",
    "LmmsLabMultimodalOpenR1Dataset",
    "MnistSftDataset",
    "OpenbmbRlaifVDataset",
    "PixmoAskModelAnythingDataset",
    "PixmoCapDataset",
    "PixmoCapQADataset",
    "TheCauldronDataset",
    "VisionDpoJsonlinesDataset",
    "VLJsonlinesDataset",
    "Vqav2SmallDataset",
]
