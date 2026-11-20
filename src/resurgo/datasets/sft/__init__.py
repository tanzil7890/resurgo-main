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

"""Supervised fine-tuning datasets module."""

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

__all__ = [
    "AlpacaDataset",
    "ArgillaDollyDataset",
    "ArgillaMagpieUltraDataset",
    "AyaDataset",
    "ChatqaDataset",
    "ChatqaTatqaDataset",
    "ChatRAGBenchDataset",
    "CoALMDataset",
    "HuggingFaceDataset",
    "MagpieProDataset",
    "OpenO1SFTDataset",
    "PromptResponseDataset",
    "TextSftJsonLinesDataset",
    "Tulu3MixtureDataset",
    "UltrachatH4Dataset",
    "WildChatDataset",
]
