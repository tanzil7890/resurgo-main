#! /bin/bash

set -xe

# Summarize datasets classes into markdown tables
python docs/_summarize_module.py summarize-module "resurgo.datasets.vision_language" --filter-type "class" --output-file docs/api/summary/vl_sft_datasets.md
python docs/_summarize_module.py summarize-module "resurgo.datasets.pretraining" --filter-type "class" --output-file docs/api/summary/pretraining_datasets.md
python docs/_summarize_module.py summarize-module "resurgo.datasets.sft" --filter-type "class" --output-file docs/api/summary/sft_datasets.md
python docs/_summarize_module.py summarize-module "resurgo.datasets.preference_tuning" --filter-type "class" --output-file docs/api/summary/preference_tuning_datasets.md
python docs/_summarize_module.py summarize-module "resurgo.inference" --parent-class "resurgo.core.inference.BaseInferenceEngine" --filter-type "class" --output-file docs/api/summary/inference_engines.md
# python docs/_summarize_module.py summarize-module "resurgo.judges.judge_court"  --filter-type "function" --exclude-imported --output-file docs/api/summary/judges.md # Not currently used in the docs
