# GOLD Trainer Examples

This directory contains example configurations for training with the GOLD (General On-Policy Logit Distillation) trainer.

## Overview

GOLD extends GKD (Generalized Knowledge Distillation) to support:
- **Cross-tokenizer distillation** through Universal Logit Distillation (ULD)
- **vLLM acceleration** for faster on-policy generation
- **Standard same-tokenizer distillation** like GKD


## References

- GOLD blog post (Hugging Face, October 2025): [Unlocking On-Policy Distillation for Any Model Family](https://huggingface.co/spaces/HuggingFaceH4/on-policy-distillation)
- TRL Documentation: https://huggingface.co/docs/trl
- vLLM Documentation: https://docs.vllm.ai/
