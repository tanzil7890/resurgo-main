# Deploying Models

Resurgo provides a top-level `resurgo deploy` command for taking a trained or downloaded model and standing it up as a managed inference endpoint on a third-party provider. Today it supports **Fireworks AI** and **Parasail.io**.

```{admonition} Related
:class: note
- To *launch training* on remote clusters, see {doc}`/user_guides/launch/launch`.
- To *call* a deployed endpoint, see {doc}`/user_guides/infer/inference_engines`.
```

## Overview

The deploy workflow has three stages, each exposed as a sub-command:

1. **Upload** — push the model (full weights or a LoRA adapter) to the provider.
2. **Create endpoint** — provision hardware and start serving the uploaded model.
3. **Test / use** — smoke-test the endpoint and then call it with any inference engine.

For the common case, `resurgo deploy up` runs all three stages end-to-end from a single YAML config.

## Prerequisites

- A provider account and API key exported in your shell:
  - Fireworks: `FIREWORKS_API_KEY`
  - Parasail:  `PARASAIL_API_KEY`
- For Fireworks, the model must exist on your local disk (HuggingFace download or a Resurgo training output).

## Quick Start: End-to-End Deploy

```bash
resurgo deploy up --config configs/examples/deploy/fireworks_deploy.yaml
```

The `--config` YAML matches the {py:class}`~resurgo.deploy.deploy_config.DeploymentConfig` schema:

```yaml
# configs/examples/deploy/fireworks_deploy.yaml
model_source: /path/to/my-finetuned-model/   # local directory
provider: fireworks                           # fireworks | parasail
model_name: my-finetuned-model-v1             # display name on the provider
model_type: full                              # full | adapter
# base_model: accounts/fireworks/models/llama-v3p1-8b-instruct  # required if adapter

hardware:
  accelerator: nvidia_h100_80gb               # see `resurgo deploy list-hardware`
  count: 2

autoscaling:
  min_replicas: 1
  max_replicas: 4

test_prompts:
  - "Hello, how are you?"
```

Any of `model_source`, `provider`, and `hardware` can be overridden on the CLI, e.g.:

```bash
resurgo deploy up \
  --config fireworks_deploy.yaml \
  --model-path /tmp/llama3-8b \
  --hardware nvidia_a100_80gb
```

`resurgo deploy up` will upload the model, wait for it to be ready, create an endpoint, optionally run any `test_prompts`, and print the endpoint URL.

## Sub-Commands

| Command                         | What it does                                                         |
|---------------------------------|----------------------------------------------------------------------|
| `resurgo deploy up`                | Full pipeline: upload → create endpoint → test                        |
| `resurgo deploy upload`            | Upload a model only                                                   |
| `resurgo deploy create-endpoint`   | Create an endpoint for a previously uploaded model                    |
| `resurgo deploy list`              | List all deployments on the provider                                  |
| `resurgo deploy list-models`       | List uploaded models                                                  |
| `resurgo deploy list-hardware`     | List hardware options available for a provider                        |
| `resurgo deploy status`            | Show endpoint state, replica counts, URL                              |
| `resurgo deploy start` / `stop`    | Start or stop an existing endpoint (pause to save cost)               |
| `resurgo deploy delete`            | Delete an endpoint                                                    |
| `resurgo deploy delete-model`      | Delete an uploaded model                                              |
| `resurgo deploy test`              | Send a sample request to an endpoint                                  |

Add `--help` to any sub-command for the exact flags it accepts, or see {doc}`/cli/commands`.

## Using a Deployed Endpoint

Once `resurgo deploy up` reports `RUNNING`, point any Resurgo inference engine at the returned URL. For Fireworks:

```python
from resurgo.inference import FireworksInferenceEngine
from resurgo.core.configs import ModelParams

engine = FireworksInferenceEngine(
    model_params=ModelParams(model_name="my-finetuned-model-v1")
)
```

For Parasail:

```python
from resurgo.inference import ParasailInferenceEngine
from resurgo.core.configs import ModelParams

engine = ParasailInferenceEngine(
    model_params=ModelParams(model_name="my-finetuned-model-v1")
)
```

Both engines are documented in {doc}`/user_guides/infer/inference_engines`.

## Tips

- **Cost control.** Use `resurgo deploy stop <endpoint>` to pause an endpoint without deleting it; `start` brings it back online. Set `autoscaling.min_replicas: 0` if the provider supports scale-to-zero.
- **LoRA adapters.** Set `model_type: adapter` and a matching `base_model` to deploy a LoRA adapter on top of a hosted base model. This is usually cheaper than a full model.
- **Smoke tests.** `test_prompts` at the bottom of the YAML run automatically after `resurgo deploy up` finishes — quick sanity check before sending real traffic.

## See Also

- {doc}`/user_guides/infer/inference_engines` — calling the deployed endpoint
- {doc}`/user_guides/launch/launch` — launching training jobs on remote clusters
- {doc}`/cli/commands` — CLI reference
