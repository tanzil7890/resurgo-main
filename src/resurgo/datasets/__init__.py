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

"""Datasets module for the Resurgo library.

This module provides various dataset implementations for use in the Resurgo framework.
These datasets are designed for different machine learning tasks and can be used
with the models and training pipelines provided by Resurgo.

For more information on the available datasets and their usage, see the
:mod:`resurgo.datasets` documentation.

Each dataset is implemented as a separate class, inheriting from appropriate base
classes in the :mod:`resurgo.core.datasets` module. For usage examples and more detailed
information on each dataset, please refer to their respective class documentation.

See Also:
    - :mod:`resurgo.models`: Compatible models for use with these datasets.
    - :mod:`resurgo.core.datasets`: Base classes for dataset implementations.

Example:
    >>> from resurgo.datasets import AlpacaDataset
    >>> from torch.utils.data import DataLoader
    >>> dataset = AlpacaDataset()
    >>> train_loader = DataLoader(dataset, batch_size=32)
"""

from resurgo.datasets.debug import (
    DebugClassificationDataset,
    DebugPretrainingDataset,
    DebugSftDataset,
)
from resurgo.datasets.evaluation import AlpacaEvalDataset
from resurgo.datasets.grpo.rar_dataset import (
    RaRMedicineDataset,
    RaRMedicineVerlGrpoDataset,
    RaRScienceDataset,
)
from resurgo.datasets.grpo.rlvr_rubric import RlvrRubricDataset
from resurgo.datasets.grpo.tldr import TldrGrpoDataset
from resurgo.datasets.preference_tuning.dpo_jsonlines import TextDpoJsonlinesDataset
from resurgo.datasets.preference_tuning.orpo_dpo_mix import OrpoDpoMix40kDataset
from resurgo.datasets.pretraining.c4 import C4Dataset
from resurgo.datasets.pretraining.dolma import DolmaDataset
from resurgo.datasets.pretraining.falcon_refinedweb import FalconRefinedWebDataset
from resurgo.datasets.pretraining.fineweb_edu import FineWebEduDataset
from resurgo.datasets.pretraining.pile import PileV1Dataset
from resurgo.datasets.pretraining.red_pajama_v1 import RedPajamaDataV1Dataset
from resurgo.datasets.pretraining.red_pajama_v2 import RedPajamaDataV2Dataset
from resurgo.datasets.pretraining.slim_pajama import SlimPajamaDataset
from resurgo.datasets.pretraining.starcoder import StarCoderDataset
from resurgo.datasets.pretraining.the_stack import TheStackDataset
from resurgo.datasets.pretraining.tiny_stories import TinyStoriesDataset
from resurgo.datasets.pretraining.tiny_textbooks import TinyTextbooksDataset
from resurgo.datasets.pretraining.wikipedia import WikipediaDataset
from resurgo.datasets.pretraining.wikitext import WikiTextDataset
from resurgo.datasets.pretraining.youtube_commons import YouTubeCommonsDataset
from resurgo.datasets.sft.alpaca import AlpacaDataset
from resurgo.datasets.sft.aya import AyaDataset
from resurgo.datasets.sft.chatqa import ChatqaDataset, ChatqaTatqaDataset
from resurgo.datasets.sft.chatrag_bench import ChatRAGBenchDataset
from resurgo.datasets.sft.coalm import CoALMDataset
from resurgo.datasets.sft.dolly import ArgillaDollyDataset
from resurgo.datasets.sft.huggingface import HuggingFaceDataset
from resurgo.datasets.sft.magpie import ArgillaMagpieUltraDataset, MagpieProDataset
from resurgo.datasets.sft.openo1_sft import OpenO1SFTDataset
from resurgo.datasets.sft.prompt_response import PromptResponseDataset
from resurgo.datasets.sft.sft_jsonlines import TextSftJsonLinesDataset
from resurgo.datasets.sft.tulu3_sft_mixture import Tulu3MixtureDataset
from resurgo.datasets.sft.ultrachat import UltrachatH4Dataset
from resurgo.datasets.sft.wildchat import WildChatDataset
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
    "AlpacaDataset",
    "AlpacaEvalDataset",
    "ArgillaDollyDataset",
    "ArgillaMagpieUltraDataset",
    "AyaDataset",
    "C4Dataset",
    "ChatqaDataset",
    "ChatqaTatqaDataset",
    "ChatRAGBenchDataset",
    "CoALMDataset",
    "COCOCaptionsDataset",
    "DebugClassificationDataset",
    "DebugPretrainingDataset",
    "DebugSftDataset",
    "DocmatixDataset",
    "DolmaDataset",
    "FalconRefinedWebDataset",
    "FineWebEduDataset",
    "Flickr30kDataset",
    "Flickr30kDataset",
    "Geometry3kDataset",
    "HuggingFaceDataset",
    "HuggingFaceVisionDataset",
    "LlavaInstructMixVsftDataset",
    "LmmsLabMultimodalOpenR1Dataset",
    "MagpieProDataset",
    "MnistSftDataset",
    "OpenbmbRlaifVDataset",
    "OpenO1SFTDataset",
    "OrpoDpoMix40kDataset",
    "PileV1Dataset",
    "PixmoAskModelAnythingDataset",
    "PixmoCapDataset",
    "PixmoCapQADataset",
    "PromptResponseDataset",
    "RaRMedicineDataset",
    "RaRMedicineVerlGrpoDataset",
    "RaRScienceDataset",
    "RedPajamaDataV1Dataset",
    "RedPajamaDataV2Dataset",
    "RlvrRubricDataset",
    "SlimPajamaDataset",
    "StarCoderDataset",
    "TextDpoJsonlinesDataset",
    "TextSftJsonLinesDataset",
    "TheCauldronDataset",
    "TheStackDataset",
    "TinyStoriesDataset",
    "TinyTextbooksDataset",
    "TldrGrpoDataset",
    "Tulu3MixtureDataset",
    "UltrachatH4Dataset",
    "VisionDpoJsonlinesDataset",
    "VLJsonlinesDataset",
    "Vqav2SmallDataset",
    "WikipediaDataset",
    "WikiTextDataset",
    "WildChatDataset",
    "YouTubeCommonsDataset",
]
