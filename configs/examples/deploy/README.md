# Resurgo Deploy - Model Deployment CLI

Deploy trained models to inference providers for production use.

**Currently supported provider**: Fireworks.ai (additional providers planned).

## Quick Start

### Deploy a model with config file

```bash
resurgo deploy up --config configs/examples/deploy/fireworks_deploy.yaml
```

### Deploy a model with CLI arguments

```bash
resurgo deploy up \
  --model-path /path/to/my-model/ \
  --provider fireworks \
  --hardware nvidia_a100_80gb
```

## Commands

### Upload a model

```bash
resurgo deploy upload \
  --model-path /path/to/my-model/ \
  --provider fireworks \
  --model-name "my-model" \
  --wait
```

### Create an endpoint

```bash
resurgo deploy create-endpoint \
  --model-id "accounts/my-account/models/my-model" \
  --provider fireworks \
  --hardware nvidia_a100_80gb \
  --gpu-count 2 \
  --min-replicas 1 \
  --max-replicas 4 \
  --wait
```

### Check deployment status

```bash
# Get status once
resurgo deploy status \
  --endpoint-id "ep-123" \
  --provider fireworks

# Watch until ready
resurgo deploy status \
  --endpoint-id "ep-123" \
  --provider fireworks \
  --watch
```

### List all deployments

```bash
resurgo deploy list --provider fireworks
```

### List all uploaded models

```bash
# List models from Fireworks
resurgo deploy list-models --provider fireworks

# Include public platform models too
resurgo deploy list-models --provider fireworks --all

# List only ongoing uploads (pending/processing)
resurgo deploy list-models --provider fireworks --status pending

# List ready models
resurgo deploy list-models --provider fireworks --status ready
```

### Delete an endpoint

```bash
resurgo deploy delete \
  --endpoint-id "ep-123" \
  --provider fireworks

# Force delete (skip confirmation and bypass safety checks)
resurgo deploy delete \
  --endpoint-id "ep-123" \
  --provider fireworks \
  --force
```

### Delete an uploaded model

```bash
# Delete a Fireworks model
resurgo deploy delete-model \
  --model-id "my-model" \
  --provider fireworks

# Delete with auto-confirmation
resurgo deploy delete-model \
  --model-id "my-model" \
  --provider fireworks \
  --force
```

### List available hardware

```bash
resurgo deploy list-hardware --provider fireworks

# Filter by model compatibility
resurgo deploy list-hardware \
  --provider fireworks \
  --model-id "my-model-id"
```

**Note:** Fireworks hardware list is hardcoded (version `2026-01`). Run the
command above to see the current set of supported accelerators.

### Test endpoint

```bash
resurgo deploy test \
  --endpoint-id "ep-123" \
  --provider fireworks \
  --prompt "Hello, how are you?" \
  --max-tokens 100
```

The test command sends an OpenAI-compatible chat completion request to the
deployed endpoint and prints the response.

### One-command deploy

```bash
# Deploy with config file
resurgo deploy up --config configs/examples/deploy/fireworks_deploy.yaml

# Deploy with CLI args
resurgo deploy up \
  --model-path /path/to/my-model/ \
  --provider fireworks \
  --hardware nvidia_a100_80gb \
  --wait
```

## Configuration File Format

```yaml
# Model source (required) — local directory path
model_source: /path/to/my-finetuned-model/

# Provider (required): "fireworks"
provider: fireworks

# Model name (required)
model_name: my-finetuned-model-v1

# Model type: "full" or "adapter"
model_type: full

# Base model (required if model_type is "adapter")
# base_model: accounts/fireworks/models/llama-v3p1-8b-instruct

# Hardware configuration (required)
hardware:
  accelerator: nvidia_a100_80gb
  count: 1

# Autoscaling configuration (required)
autoscaling:
  min_replicas: 1
  max_replicas: 2

# Optional: test prompts to run after deployment
test_prompts:
  - "Test prompt 1"
  - "Test prompt 2"
```

## Provider Setup

### Fireworks.ai

```bash
export FIREWORKS_API_KEY="your-api-key"
export FIREWORKS_ACCOUNT_ID="your-account-id"
```

**Model Source Restrictions:** Fireworks only supports uploading models from
**local disk**. This includes:
- A HuggingFace model previously downloaded to a local directory
  (e.g., via `huggingface-cli download`)
- A Resurgo training checkpoint stored in the local filesystem

Remote sources (S3, GCS, HuggingFace repo IDs/URLs) are **not** supported
for Fireworks uploads. Download the model locally first.

**Available Hardware:**
- nvidia_a100_80gb
- nvidia_h100_80gb
- nvidia_h200_141gb
- amd_mi300x_192gb
- (Run `resurgo deploy list-hardware --provider fireworks` for full list)

## Common Workflows

### Deploy a fine-tuned model

1. Train your model using `resurgo train`
2. Deploy directly from the output checkpoint directory:

```bash
resurgo deploy up \
  --model-path ./output/checkpoints/step-1000/ \
  --provider fireworks \
  --hardware nvidia_a100_80gb \
  --wait
```

### Deploy a HuggingFace model (Fireworks)

Since Fireworks requires a local directory, download the model first:

```bash
huggingface-cli download meta-llama/Llama-3-8B --local-dir /tmp/llama3-8b

resurgo deploy up \
  --model-path /tmp/llama3-8b \
  --provider fireworks \
  --hardware nvidia_h100_80gb \
  --wait
```

### Clean up

```bash
# Delete endpoint first
resurgo deploy delete \
  --endpoint-id "ep-123" \
  --provider fireworks \
  --force

# Then delete model
resurgo deploy delete-model \
  --model-id "my-model" \
  --provider fireworks \
  --force
```

## Examples

See the example config files in this directory:
- `fireworks_deploy.yaml` - Full model deployment to Fireworks.ai

## Troubleshooting

### Authentication errors

Make sure your API keys are set:
```bash
export FIREWORKS_API_KEY="your-key"
export FIREWORKS_ACCOUNT_ID="your-account-id"
```

### Model upload fails

- Check that the model path is a **local directory** (Fireworks does not
  support S3, GCS, or HuggingFace URLs directly)
- Ensure the directory contains a valid `config.json`
- If uploading a HuggingFace model, download it first with
  `huggingface-cli download <model-id> --local-dir /path/to/dir`
- Check model size limits for the provider

### Endpoint creation fails

- Verify model is ready (use `--wait` when uploading)
- Check hardware availability with `resurgo deploy list-hardware --provider fireworks`
- Review provider-specific requirements

### Start/stop not supported

The `start` and `stop` commands are available in the CLI but are not yet
implemented for Fireworks. They will raise a `NotImplementedError`. These
commands are planned for providers that support scaling to zero replicas.
