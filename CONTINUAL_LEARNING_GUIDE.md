# Resurgo Continual-Learning Loop: Implementation Guide

This guide describes how to turn Resurgo from a set of one-shot commands (`train`, `evaluate`, `infer`, `synth`, `judge`, `deploy`) into a closed loop in which a model that serves a production agent keeps improving from that agent's own traces.

It is written for the developer of this repository and for coding agents working in it. Read sections 1 to 4 once. After that, work one step at a time from section 5 and follow the procedure in section 7 for every step.

Snapshot: the facts in this guide were checked against the repository on 2026-11-20, at commit `1ddb744` plus the uncommitted working tree. Where a fact comes from outside the repository, the source is listed in section 10.

## Contents

1. What we are building
2. Where the repository stands today
3. Rules that keep the project unbroken
4. Target architecture
5. Phases
6. Milestones
7. How to work one step
8. Future parts and their extension points
9. Risks and open decisions
10. References

## 1. What we are building

### 1.1 The loop

```text
 production agent ──► 1 capture ──► 2 grade ──► 3 curate ──► 4 build environments
        ▲                                                            │
        │                                                            ▼
   8 serve  ◄──  7 promote  ◄──  6 gate  ◄──  5 train (SFT / DPO / GRPO)
```

1. **Capture**: record every agent run (messages, tool calls, tool results, model, usage) and any feedback that arrives later (scores, corrections, edits).
2. **Grade**: score each run with rule checks, executable checks, LLM judges, and human feedback.
3. **Curate**: turn graded runs into training and evaluation datasets with a recorded lineage.
4. **Build environments**: rebuild the agent's tools from recorded tool calls so a model can be trained and evaluated against them offline.
5. **Train**: fine-tune an open-weight model (LoRA by default) with the trainers Resurgo already has.
6. **Gate**: compare the candidate with the model now in production, and optionally with a frontier API model, on held-out data.
7. **Promote**: register the candidate as a model version and move the `production` alias, with a rollback path.
8. **Serve**: serve versions from infrastructure the user controls, and stamp every new trace with the version that produced it.

Then the loop runs again on the new traces.

### 1.2 Terms used in this guide

| Term | Meaning |
|---|---|
| Trace | One agent run: a multi-turn conversation with tool calls, plus model, usage, timing and status. Immutable once written. |
| Feedback | A signal attached to a trace after the fact: score, label, correction, edit, re-prompt, outcome. |
| Grader | A component that maps a trace to a score in `[0, 1]`. |
| Grade | The result of one grader on one trace. |
| Dataset manifest | A record of how a dataset was built: source traces, filters, graders, content hash. |
| Replay environment | A tool environment rebuilt from recorded tool calls. |
| Model version | A base model plus an adapter, with its lineage and stage. |
| Gate | The decision step that accepts or rejects a candidate model version. |
| Loop run | One pass through stages 1 to 8, with resumable state. |
| Workspace | The directory that holds traces, datasets, environments, model versions and loop state for one project. |
| Component registry | The existing code registry in `src/resurgo/core/registry/`. Not the model registry. |

### 1.3 Scope

This guide takes Resurgo to an open-source, self-hosted loop driven from the CLI and the Python API, proven end to end on the NL2SQL tool agent already in the repository.

Out of scope for phases 0 to 10, and listed as future parts in section 8: a hosted multi-tenant service, a dashboard, authentication, and billing. Two research topics are marked experimental wherever they appear: graders learned from expert examples, and updating a model after every single interaction.

## 2. Where the repository stands today

### 2.1 What exists and how it maps to the loop

| Loop stage | Reusable code | Gap |
|---|---|---|
| Capture | `Conversation`, `Message`, `ToolCall` in [src/resurgo/core/types/](src/resurgo/core/types/) already model multi-turn tool-use conversations and round-trip unknown keys | No trace type, no store, no capture API, no feedback |
| Grade | Judges in [src/resurgo/judges/](src/resurgo/judges/) (simple, rubric, rule-based); reward registry (`RegistryType.REWARD_FUNCTION`); weighted reward combination in [verl_grpo_rewards.py](src/resurgo/core/trainers/verl_grpo_rewards.py) | No single grader interface; judge-as-reward exists only for one dataset ([rar_medicine_reward.py](src/resurgo/datasets/grpo/rewards/rar_medicine_reward.py)); no grader calibration |
| Curate | Dataset classes `text_sft`, `text_dpo_jsonl`; synthesis pipeline in [src/resurgo/core/synthesis/](src/resurgo/core/synthesis/) | No trace-to-dataset builders, no manifests, no leakage control |
| Environments | `lookup`, `simulated`, `endpoint`, `database` environments in [src/resurgo/environments/](src/resurgo/environments/); `ToolRouter` with per-sample isolation in [tool_router.py](src/resurgo/core/synthesis/tool_router.py) | Every environment is a hand-written YAML; nothing builds one from traces |
| Train | TRL SFT, DPO, GRPO; verl GRPO with a multi-turn `tool_agent` loop in [verl_grpo_trainer.py](src/resurgo/core/trainers/verl_grpo_trainer.py); verl-to-Resurgo tool bridge in [resurgo_verl_tool.py](src/resurgo/core/trainers/verl_agentic/resurgo_verl_tool.py); LoRA via `PeftParams`; warm start via `ModelParams.adapter_model` and `adapter_trainable` | Nothing missing for a first loop |
| Gate | `Evaluator` with custom evaluation functions in [evaluator.py](src/resurgo/core/evaluation/evaluator.py); more than 20 inference engines in [src/resurgo/inference/](src/resurgo/inference/) | No candidate-versus-baseline comparison, no statistics, no decision record, no agent rollout runner for evaluation |
| Promote | None | No model registry |
| Serve | `BaseDeploymentClient` in [base_client.py](src/resurgo/deploy/base_client.py) with Fireworks and Parasail clients; vLLM engine for local inference | No self-hosted serving of versioned adapters, no rollback |
| Orchestration | Job launcher in [src/resurgo/launcher/](src/resurgo/launcher/); MCP job service in [src/resurgo/mcp/](src/resurgo/mcp/) | Every command is one-shot; no loop, no persistent state |

### 2.2 Facts verified on 2026-11-20

- Source: 423 Python files under `src/resurgo`, about 89,000 lines. Tests: 284 files. Configs: 510 YAML files under `configs/`.
- A subset of unit tests (`tests/unit/environments`, `tests/unit/judges`, `tests/unit/core/test_registry.py`, `tests/unit/cli/test_cli_main.py`) passes: 469 tests. The full suite was not run.
- The local virtual environment is Python 3.11.13 and does not have `verl`, `vllm` or `fastmcp` installed, so local results will differ from CI, which installs the `ci_cpu` extra.
- `import resurgo.core.types.conversation` takes about 1.5 seconds and loads `transformers`, because importing any `resurgo` module runs [src/resurgo/__init__.py](src/resurgo/__init__.py).
- `mlflow` 3.18 is installed as a core dependency and brings `opentelemetry-api` and `opentelemetry-sdk` with it.

### 2.3 Limits found while reading the code

Each of these affects a later phase.

- [src/resurgo/judge.py](src/resurgo/judge.py): `_convert_conversations_to_dataset` rejects any conversation that does not have exactly two messages. Judging a multi-turn trace needs a new rendering path (phase 3).
- The tool schema is written twice for verl training, once in the verl tool config and once in the environment config, as in [configs/examples/grpo_verl_nl2sql/](configs/examples/grpo_verl_nl2sql/). `ResurgoVerlTool` checks that the names match. Generating both files from one source removes this duplication (phase 5).
- The agentic tool loop in [conversation_synthesizer.py](src/resurgo/core/synthesis/conversation_synthesizer.py) (`_run_assistant_agentic_loop`, `_dispatch_tool_calls`) is private to synthesis. Evaluation needs its own small runner (phase 7). Do not refactor the synthesizer to share it.
- [src/resurgo/core/configs/judge_config.py](src/resurgo/core/configs/judge_config.py) imports from `resurgo.cli`. That is a layering inversion. Do not copy it in new config classes.
- `experimental_features_enabled()` is defined in [src/resurgo/cli/main.py](src/resurgo/cli/main.py) and reads `RESURGO_ENABLE_EXPERIMENTAL_FEATURES`, but nothing calls it. This guide uses it to hide new commands until they are stable.
- [docs/index.md](docs/index.md) lists `development/agentic_synthesis_environments` in a toctree, and that file is not in the repository. This predates the current working tree.
- The only persistent state Resurgo keeps today is under `~/.resurgo/` (fetched configs, telemetry settings, MCP job data).

## 3. Rules that keep the project unbroken

Every step in section 5 must satisfy all of these. They are numbered so steps can refer to them.

**R1. Work on a branch.** The pre-commit hook `no-commit-to-branch` rejects commits to `main` and `deploy`. Use one branch per step, named `<username>/<phase>-<topic>`.

**R2. Do not publish without approval.** [AGENTS.md](AGENTS.md) forbids pushing, forking, or opening a pull request without the developer's explicit approval for that specific publication.

**R3. Add, do not change.** New packages, new config classes, new registry types, new CLI groups. Do not rename or remove an existing config field, function, registry name or CLI flag: 510 YAML configs and every user config depend on them. A new field on an existing dataclass must have a default. When something must be renamed, keep the old name as an alias, as `environments` does with `@register_environment("deterministic")`.

**R4. Keep the CLI import light.** [tests/unit/cli/test_cli_speed_regression.py](tests/unit/cli/test_cli_speed_regression.py) fails if importing `resurgo.cli.main` loads `torch` or `resurgo.core`. A CLI module may import `typer`, `rich` and `resurgo.cli.*` at module level. Everything else is imported inside the command function under a `# Delayed imports` comment, as in [src/resurgo/cli/synth.py](src/resurgo/cli/synth.py).

**R5. Keep the package root lazy.** Functions in [src/resurgo/__init__.py](src/resurgo/__init__.py) import their implementation inside the function body. New public functions follow the same pattern.

**R6. Every YAML under `configs/` must parse.** [tests/unit/core/configs/test_parse_configs.py](tests/unit/core/configs/test_parse_configs.py) loads every `configs/**/*.yaml` and requires it to parse as one of a fixed list of config classes, unless its path is in the exclusion set. When you add a config class, export it from [src/resurgo/core/configs/__init__.py](src/resurgo/core/configs/__init__.py) and add it to `valid_config_classes` in both tests in that file. When you add a YAML that is not a Resurgo config, add its suffix to both exclusion sets.

**R7. Use the right base type.** Data that crosses a file or network boundary is a `pydantic.BaseModel` in `core/types/`, as `Conversation` is. A YAML config is a `@dataclass` that extends `BaseConfig`, with leaf groups extending `BaseParams` and validation in `__finalize_and_validate__`. Structured configs go through OmegaConf, so keep field types simple: `str`, `int`, `float`, `bool`, `Enum`, `list`, `dict`, optional, or another dataclass. Where a field holds mixed types, follow `EnvironmentParams`: declare `list[Any]` and coerce in `__post_init__`.

**R8. Extend the component registry safely.** `RegistryType` uses `auto()`; append new members at the end. Registering a name twice raises `ValueError`. The registry only auto-imports `resurgo.core.analyze`, `resurgo.datasets`, `resurgo.launcher` and `resurgo.models`. A new registrable package is imported by its builder before lookup, the way `resolve_reward_functions` imports `resurgo.datasets.grpo.rewards`. Do not add imports to `_register_dependencies`.

**R9. Optional dependencies stay optional.** Do not add to the core `dependencies` list in [pyproject.toml](pyproject.toml) unless a step says so. Put new third-party packages in an extra, guard the import with a helper in [src/resurgo/utils/packaging.py](src/resurgo/utils/packaging.py), and add the extra to `ci_cpu` so CI installs it.

**R10. Follow the lint and type settings.** Ruff with Google docstrings, absolute imports only, `pathlib` instead of `os.path`, 88-column lines. Pyright in basic mode over `src/resurgo` and `tests`. Test files are named `test_*.py`.

**R11. Mirror the source tree in tests.** Code in `src/resurgo/<package>/<module>.py` is tested in `tests/unit/<package>/test_<module>.py`. Unit tests make no network calls and need no GPU; use `responses` or `aioresponses` as existing tests do. Slow tests carry the `e2e` marker.

**R12. Treat traces as sensitive data.** Traces hold end-user content. Workspaces live under the gitignored `output/` directory by default. Never commit real traces. Test fixtures are synthetic. The `gitleaks` and `check-added-large-files` (500 kB) hooks apply to every commit.

**R13. Document as you go.** Docs build with Sphinx and `nitpick = True`. A new page needs a toctree entry in [docs/index.md](docs/index.md). API reference pages are generated from docstrings, so public classes and functions need them.

**R14. Know what the MCP server indexes.** [src/resurgo/mcp/config_service.py](src/resurgo/mcp/config_service.py) scans `configs/**/*.yaml` and infers a task type from each path. New config directories will show up in MCP search. Run `tests/unit/mcp/` after adding any.

## 4. Target architecture

### 4.1 Package map

New code lives beside existing code and follows the same layering.

```text
src/resurgo/
  core/
    types/
      trace.py               # Trace, TraceFeedback, TraceUsage, TraceModelInfo
      grade.py               # GradeInput, GradeResult
      dataset_manifest.py    # DatasetManifest
      model_version.py       # ModelVersion, ModelStage
      gate_report.py         # GateReport, GateDecision
    configs/
      grader_config.py       # GraderConfig
      curation_config.py     # CurationConfig
      gate_config.py         # GateConfig
      loop_config.py         # LoopConfig
      params/
        workspace_params.py  # WorkspaceParams (shared by all four configs)
        trace_params.py      # TraceStoreParams, RedactionParams, CaptureParams
        grader_params.py
        curation_params.py
        gate_params.py
        loop_params.py
  traces/                    # phase 1 and 2
    recorder.py              # TraceRecorder, capture()
    redaction.py
    stores/
      base_trace_store.py
      jsonl_trace_store.py
    interop/
      openai_chat.py
      otel_genai.py
      resurgo_conversations.py
  graders/                   # phase 3
    base_grader.py
    judge_grader.py
    reward_function_grader.py
    feedback_grader.py
    composite_grader.py
    trajectory_rendering.py
    calibration.py
  curation/                  # phase 4 and 5
    selection.py
    dedup.py
    splits.py
    manifest.py
    builders/
      sft_builder.py
      preference_builder.py
      rl_task_builder.py
    environment_builder.py
  environments/
    replay_environment.py    # phase 5, new env_type "replay"
  model_registry/            # phase 6
    base_model_registry.py
    local_model_registry.py
  agents/                    # phase 7
    agent_runner.py
  gates/                     # phase 7
    statistics.py
    gate.py
  deploy/
    vllm_client.py           # phase 8, new provider
  loop/                      # phase 9
    state.py
    runner.py
    stages/
  builders/
    trace_stores.py
    graders.py
    model_registries.py
  cli/
    traces.py  grade.py  curate.py  envs.py  models.py  gate.py  loop.py
  utils/
    workspace.py             # workspace path layout
```

### 4.2 Dependency direction

```text
cli  ──►  package root (lazy)  ──►  loop  ──►  gates, curation, graders, traces, model_registry
                                                      │
                                                      ▼
                                   builders  ──►  core/configs  ──►  core/types
```

A lower layer never imports a higher one. `core/configs` never imports `resurgo.cli`. `traces/` imports only `core/types`, `utils` and the standard library, because it is the part that will one day be split into a thin client (decision D1 in section 9).

### 4.3 Data model

Interface sketch for `core/types/trace.py`. Field names are the contract; write the final code with docstrings in the style of [tool_call.py](src/resurgo/core/types/tool_call.py).

```python
class FeedbackKind(str, Enum):
    SCORE = "score"            # numeric, normalized to [0, 1] by the grader
    LABEL = "label"            # accept / reject, thumbs
    CORRECTION = "correction"  # a corrected assistant message
    EDIT = "edit"              # the user edited the output
    REPROMPT = "reprompt"      # the user asked again
    OUTCOME = "outcome"        # downstream business result


class TraceFeedback(BaseModel):
    feedback_id: str
    trace_id: str
    kind: FeedbackKind
    value: JsonValue = None
    correction: Message | None = None
    target_message_index: int | None = None
    source: str                # "human:<role>", "system:<name>"
    comment: str | None = None
    created_at: datetime


class TraceModelInfo(BaseModel):
    provider: str | None = None
    request_model: str | None = None
    response_model: str | None = None
    model_version_id: str | None = None   # Resurgo model registry id


class TraceUsage(BaseModel):
    input_tokens: int | None = None
    output_tokens: int | None = None
    cache_read_input_tokens: int | None = None
    reasoning_output_tokens: int | None = None


class Trace(BaseModel):
    model_config = ConfigDict(extra="allow")

    schema_version: int = 1
    trace_id: str
    project: str
    agent_name: str
    agent_version: str | None = None
    session_id: str | None = None
    conversation: Conversation            # messages and tool definitions
    model: TraceModelInfo = TraceModelInfo()
    usage: TraceUsage | None = None
    started_at: datetime
    ended_at: datetime | None = None
    status: Literal["ok", "error"] = "ok"
    error_type: str | None = None
    source: Literal["production", "eval", "synthetic", "import"] = "production"
    tags: dict[str, str] = {}
    metadata: dict[str, JsonValue] = {}
```

Design rules for this model:

- A trace is one agent run, not one model call. Its `conversation` is what trainers consume.
- A trace is immutable. Feedback and grades are separate append-only records keyed by `trace_id`, so late feedback never rewrites a trace file.
- `model.model_version_id` ties each trace to the model version that produced it. Without it, the gate cannot attribute a change in quality to a change in model.
- `source` keeps evaluation rollouts and synthetic data out of production statistics.
- `schema_version` plus `extra="allow"` lets later parts add fields without breaking old files.

### 4.4 Workspace layout

```text
<workspace_dir>/                     # default: output/workspace/<project>
  project.yaml                       # project name, schema versions
  traces/2026/11/20/part-0001.jsonl  # append-only, partitioned by day
  feedback/2026/11/20/part-0001.jsonl
  grades/<grader_id>/part-0001.jsonl
  index.sqlite                       # trace_id -> file offset, filter columns
  datasets/<dataset_id>/manifest.json, train.jsonl, val.jsonl
  environments/<env_id>/environment_config.yaml, verl_tool_config.yaml
  models/<version_id>/manifest.json, adapter/
  gates/<report_id>/report.json, report.md
  loop/runs/<run_id>/state.json
```

One helper, `utils/workspace.py`, owns this layout. No other module builds these paths by hand.

### 4.5 Component-registry additions

Append to `RegistryType` in this order, one per phase, with a matching `register_*` helper beside the existing ones:

| Member | Phase | Registers |
|---|---|---|
| `TRACE_STORE` | 1 | `BaseTraceStore` subclasses |
| `GRADER` | 3 | `BaseGrader` subclasses |
| `MODEL_REGISTRY` | 6 | `BaseModelRegistry` subclasses |
| `LOOP_STAGE` | 9 | loop stage classes |

The new environment type `replay` uses the existing `ENVIRONMENT` member.

### 4.6 CLI surface

Seven new command groups in a new help panel named "Loop". All are registered in `get_app()` only when `experimental_features_enabled()` returns true, so the default CLI is unchanged until the feature is declared stable.

| Command | Phase | Purpose |
|---|---|---|
| `resurgo traces import, ls, show, feedback, export, stats` | 1, 2 | Manage traces and feedback |
| `resurgo grade run, calibrate` | 3 | Grade traces; measure a grader against human labels |
| `resurgo curate` | 4 | Build datasets from graded traces |
| `resurgo envs build, check` | 5 | Build and verify replay environments |
| `resurgo models ls, show, register, promote, rollback` | 6 | Model registry |
| `resurgo gate` | 7 | Compare candidate and baseline |
| `resurgo loop run, status, approve` | 9 | Run and inspect the loop |

### 4.7 Standards alignment

**OpenTelemetry GenAI semantic conventions.** These define how agent and model calls are described in telemetry. As read on 2026-11-20, every GenAI page is marked "Development", and the conventions live in the `open-telemetry/semantic-conventions-genai` repository. Resurgo keeps its own trace schema as the source of truth and maps to and from OpenTelemetry in a single module, `traces/interop/otel_genai.py`, so a change in the conventions touches one file.

| Resurgo field | OpenTelemetry attribute |
|---|---|
| `agent_name`, `agent_version` | `gen_ai.agent.name`, `gen_ai.agent.version` |
| `session_id` | `gen_ai.conversation.id` |
| `model.provider` | `gen_ai.provider.name` |
| `model.request_model`, `model.response_model` | `gen_ai.request.model`, `gen_ai.response.model` |
| `usage.input_tokens`, `usage.output_tokens` | `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens` |
| `usage.cache_read_input_tokens` | `gen_ai.usage.cache_read.input_tokens` |
| `usage.reasoning_output_tokens` | `gen_ai.usage.reasoning.output_tokens` |
| system message | `gen_ai.system_instructions` |
| other messages | `gen_ai.input.messages`, `gen_ai.output.messages` (objects with `role` and `parts`; part types `text`, `tool_call`, `tool_call_response`) |
| `conversation.tools` | `gen_ai.tool.definitions` |
| tool call and result | `execute_tool` span: `gen_ai.tool.name`, `gen_ai.tool.call.id`, `gen_ai.tool.call.arguments`, `gen_ai.tool.call.result` |
| `error_type` | `error.type` |
| feedback, grades | No convention was found in the pages read. Keep these under a `resurgo.*` namespace. |

OpenTelemetry treats message content as opt-in, controlled by `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT`. Resurgo's importer must therefore handle spans that carry no content and report them as unusable for training rather than failing.

**OpenAI chat format.** `Conversation` already serializes to this format, and [conversation_utils.py](src/resurgo/utils/conversation_utils.py) has the converters. Use them; do not call private methods of the inference engines.

**vLLM adapter serving.** Phase 8 depends on vLLM's LoRA support. Check the documentation for the installed vLLM version before coding, because the runtime-loading behavior differs between versions.

**verl.** Phases 4 and 5 produce the row format and tool config that the existing verl integration already consumes. No change to verl usage is needed.

## 5. Phases

Each phase lists its goal, what it depends on, the files it adds, the existing files it touches, ordered steps, tests, and a completion check. A phase is finished only when its completion check passes and the procedure in section 7 has been followed for every step.

### Phase 0: Baseline and safety net

**Goal.** Start feature work from a clean, committed, measured state. No features are added in this phase.

**Why first.** The working tree has 540 uncommitted changed files on `main`. Until that is resolved, every feature diff is buried and no one can tell which test failures are new.

**Steps.**

1. **P0.1 Branch.** Create `<username>/phase0-baseline`. Do not commit on `main` (R1).

2. **P0.2 Classify the working tree.** As of 2026-11-20 the uncommitted changes are:

   - 505 files whose only change is the removal of the 13-line Apache license header (`git diff --numstat` shows `2 13` for each).
   - About 10 more source and test files with the same header removed and a slightly different line count.
   - Deleted files: `LICENSE`, `NOTICE`, `.license_header.txt`, `CITATION.cff`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `docs/about/license.md`.
   - Real edits: `README.md`, `CONTRIBUTING.md`, `.github/dependabot.yml`, `docs/_doclinks.config`, logo assets, four Molmo config files, `configs/projects/coalm/README.md`, one notebook, `scripts/polaris/jobs/vllm_worker.sh`, three Modal launcher tests, `src/resurgo/datasets/sft/coalm.py`.

   List the header-only files and review the list before acting on it:

   ```shell
   git diff --numstat | awk '$1==2 && $2==13 {print $3}' > /tmp/header_only.txt
   wc -l /tmp/header_only.txt
   ```

3. **P0.3 Restore the license files and headers.** Resurgo is derived from Oumi, which is licensed under Apache 2.0. Section 4 of that license requires a redistributed copy to include the license text, to keep existing copyright notices, and to carry the attribution in `NOTICE`. The committed state meets this; the working tree does not. Restore these before anything is published. This is an engineering note, not legal advice.

   ```shell
   git restore LICENSE NOTICE .license_header.txt docs/about/license.md
   xargs git restore -- < /tmp/header_only.txt
   ```

   The second command discards the header removal in every listed file. Handle the remaining header-stripped files one at a time with `git diff <file>`.

   Restoring these also repairs four references that currently point at missing files: the `insert-license` hook in [.pre-commit-config.yaml](.pre-commit-config.yaml) reads `.license_header.txt`; [pyproject.toml](pyproject.toml) names `LICENSE` as the license file and as package data; [README.md](README.md) links to `LICENSE`; [docs/index.md](docs/index.md) lists `about/license`.

4. **P0.4 Decide on the other deleted files.** `CITATION.cff`, `CODE_OF_CONDUCT.md` and `SECURITY.md` are not required by the license. Keep them deleted or restore them, but make the choice explicit. If `CODE_OF_CONDUCT.md` stays deleted, check that `docs/development/code_of_conduct.md` does not depend on it.

5. **P0.5 Fix the two loose ends.** In [CONTRIBUTING.md](CONTRIBUTING.md) the "Copyright & License Headers" section now shows an empty code block; restore the header text. In [docs/index.md](docs/index.md) remove or satisfy the `development/agentic_synthesis_environments` toctree entry.

6. ✅ **P0.6 Review README claims.** [README.md](README.md) carried statements inherited from the upstream project: the PyPI badge, the Docker image at `ghcr.io`, the documentation site, and "Enterprise-Grade: Built and validated by teams training models at scale". Done: the README now keeps only what is true for Resurgo today, and says what is not available yet.

7. **P0.7 Match the CI environment.** CI installs `.[ci_cpu]`. Try the same locally:

   ```shell
   uv pip install -e '.[ci_cpu]'
   ```

   On macOS, `vllm` and `llama-cpp-python` may not install. If they do not, install `.[dev,docs,mcp,synthesis,tune,file_formats]` and write down which tests are skipped or fail for that reason.

8. **P0.8 Record the baseline.** Run the exact CI commands and save the output under `output/baseline/`, which is gitignored:

   ```shell
   pre-commit run --all-files --show-diff-on-failure
   cd tests/unit
   pytest -s -m "not e2e and not e2e_eternal and not single_gpu and not multi_gpu" --durations=50 --timeout=300
   ```

   Record the pass, fail and skip counts in the status table in section 6. Any failure present now is a known baseline failure, not a regression.

9. **P0.9 Commit.** Commit the cleaned tree on the branch in logical pieces: branding assets, real edits, restored files.

**Completion check.** `git status` is clean. The baseline counts are recorded. `pre-commit run --all-files` passes, or each failing hook is written down with its reason.

### Phase 1: Trace schema, store and capture

**Goal.** Resurgo can record an agent run, store it durably, attach feedback to it later, and read it back with filters.

**Depends on.** Phase 0.

**Adds.**

- `src/resurgo/core/types/trace.py`
- `src/resurgo/core/configs/params/workspace_params.py`, `trace_params.py`
- `src/resurgo/utils/workspace.py`
- `src/resurgo/traces/__init__.py`, `recorder.py`, `redaction.py`
- `src/resurgo/traces/stores/base_trace_store.py`, `jsonl_trace_store.py`
- `src/resurgo/builders/trace_stores.py`
- `src/resurgo/cli/traces.py`
- `data/dataset_examples/trace_format.jsonl` (synthetic)
- `docs/user_guides/traces.md`

**Touches.**

- [src/resurgo/core/registry/registry.py](src/resurgo/core/registry/registry.py): append `TRACE_STORE`; add `register_trace_store`; export it from the package `__init__`.
- [src/resurgo/core/types/__init__.py](src/resurgo/core/types/__init__.py): export the new types.
- [src/resurgo/builders/__init__.py](src/resurgo/builders/__init__.py): export `build_trace_store`.
- [src/resurgo/__init__.py](src/resurgo/__init__.py): add a lazy `capture` function and list it in `__all__`.
- [src/resurgo/cli/main.py](src/resurgo/cli/main.py): register the `traces` group behind the experimental flag.
- [src/resurgo/cli/env.py](src/resurgo/cli/env.py): list any new environment variables.
- [docs/index.md](docs/index.md): toctree entry.

**Steps.**

1. **P1.1 Types.** Write `Trace`, `TraceFeedback`, `TraceModelInfo`, `TraceUsage` as in section 4.3. Add `to_json` and `from_json` in the style of `Conversation`. Test round-trips, unknown-key preservation, and that a trace containing tool calls keeps `arguments` as a JSON string.

2. **P1.2 Workspace helper.** `Workspace(workspace_dir, project)` returns every path in section 4.4 and creates directories on demand. It refuses a `workspace_dir` inside a git work tree unless the path is ignored, and logs a warning, so traces are not committed by accident (R12).

3. **P1.3 Store interface.** `BaseTraceStore` is an abstract class with these methods. Include the grade methods now so the interface does not change in phase 3.

   ```python
   class BaseTraceStore(ABC):
       def append(self, traces: Sequence[Trace]) -> None: ...
       def get(self, trace_id: str) -> Trace | None: ...
       def query(self, query: TraceQuery) -> Iterator[Trace]: ...
       def count(self, query: TraceQuery) -> int: ...
       def append_feedback(self, feedback: Sequence[TraceFeedback]) -> None: ...
       def get_feedback(self, trace_ids: Sequence[str]) -> dict[str, list[TraceFeedback]]: ...
       def append_grades(self, grades: Sequence[GradeResult]) -> None: ...
       def get_grades(self, trace_ids: Sequence[str], grader_id: str | None = None) -> dict[str, list[GradeResult]]: ...
       def close(self) -> None: ...
   ```

   `TraceQuery` filters on time range, agent, model version, source, status, tags, and presence of feedback.

4. **P1.4 JSONL store.** Register it as `jsonl`. Requirements:

   - Append-only files partitioned by UTC day, rolled at a size limit.
   - Each append is one `write` call of whole lines, under an exclusive file lock, so concurrent writers cannot interleave.
   - A SQLite index (standard-library `sqlite3`, already used in `environments/`) maps `trace_id` to file and offset and holds the filter columns. The index is a cache: a `rebuild_index` method recreates it from the JSONL files.
   - Appending a `trace_id` that already exists is a no-op, so retries are safe.
   - A reader tolerates a truncated final line.

5. **P1.5 Redaction.** `Redactor` is a callable `Trace -> Trace`. Ship two: a regular-expression redactor for emails, phone numbers and common key formats, and a field-drop redactor. A `content_mode` setting of `full`, `redacted` or `none` controls what is kept. Redaction runs before the first write; nothing unredacted reaches disk.

6. **P1.6 Recorder.** `TraceRecorder` is the capture API.

   ```python
   recorder = TraceRecorder(project="nl2sql-agent", workspace_dir="output/workspace/nl2sql")

   with recorder.trace(agent_name="sql-agent", model="Qwen/Qwen2.5-3B-Instruct") as run:
       run.set_conversation(conversation)   # Conversation or OpenAI-format messages
       run.set_usage(input_tokens=812, output_tokens=96)

   recorder.add_feedback(run.trace_id, kind="correction", correction=fixed_message)
   ```

   Requirements for code that runs inside someone's production application:

   - It never raises into the caller. A failure to record is logged and counted.
   - Writes go through a bounded background queue, flushed on exit. When the queue is full, the recorder drops the trace and counts the drop.
   - A `sample_rate` setting.
   - An exception inside the `with` block is recorded as `status="error"` with `error_type` set, and then re-raised unchanged.

7. **P1.7 Registry, builder, public function.** Append `TRACE_STORE`, add `build_trace_store(params)`, add the lazy `resurgo.capture`.

8. **P1.8 CLI.** `resurgo traces ls`, `show`, `stats`, `feedback`. Follow [src/resurgo/cli/synth.py](src/resurgo/cli/synth.py) for delayed imports and Rich tables (R4). Register the group in `get_app()` inside `if experimental_features_enabled():`.

9. **P1.9 Docs and example data.** One user guide page and one synthetic example file.

**Tests.** `tests/unit/core/types/test_trace.py`; `tests/unit/utils/test_workspace.py`; `tests/unit/traces/test_jsonl_trace_store.py` (concurrent appends from several processes, duplicate ids, truncated line, index rebuild); `tests/unit/traces/test_redaction.py`; `tests/unit/traces/test_recorder.py` (never raises, queue overflow, error status); `tests/unit/cli/test_cli_traces.py`; a new case in `test_cli_main.py` showing the group is absent without the flag and present with it.

**Completion check.** A script records 1,000 traces from four processes, adds feedback to 100 of them, and `resurgo traces stats` reports exactly 1,000 traces and 100 with feedback. The CLI speed regression test still passes. `resurgo --help` without the flag is identical to the baseline.

### Phase 2: Interoperability and bootstrap import

**Goal.** Traces can come from systems that already exist, so a user does not need to change their application to start.

**Depends on.** Phase 1.

**Adds.**

- `src/resurgo/traces/interop/resurgo_conversations.py`: import the JSONL written by `resurgo infer` and by `resurgo synth`.
- `src/resurgo/traces/interop/openai_chat.py`: OpenAI chat request and response dictionaries to and from `Trace`.
- `src/resurgo/traces/interop/otel_genai.py`: OTLP JSON spans to and from `Trace`, using the mapping in section 4.7.
- `tests/testdata/traces/`: synthetic fixtures for each format.

**Touches.** `src/resurgo/cli/traces.py`: add `import` and `export` with a `--format` option.

**Steps.**

1. **P2.1 Conversation import.** This is the cheapest bootstrap: any existing inference output becomes traces with `source="import"`.
2. **P2.2 OpenAI chat import and export.** Reuse `create_list_of_message_json_dicts` from [conversation_utils.py](src/resurgo/utils/conversation_utils.py). Test against the canonical conversation in [canonical_tool_conversations.py](src/resurgo/utils/canonical_tool_conversations.py), which covers parallel tool calls.
3. **P2.3 OpenTelemetry import and export.** Group spans by trace id; build the conversation from the `chat` spans and attach results from `execute_tool` spans. Record the commit of the conventions repository you coded against in the module docstring. Spans without message content are counted and skipped.
4. **P2.4 Feedback import.** A CSV or JSONL of `trace_id, kind, value, source` rows, for teams whose feedback lives in another system.
5. **P2.5 Client wrapper (optional).** A wrapper for an OpenAI-compatible client object that records each call. Use duck typing; do not import the `openai` package at module level.

**Tests.** `tests/unit/traces/interop/test_*.py`, one per format, each with a round-trip test (`Trace` to format to `Trace`) and a fixture-file test.

**Completion check.** The output of `resurgo infer` on any recipe imports with no loss, and exporting those traces to OpenAI format and importing them again yields equal traces.

### Phase 3: Graders

**Goal.** One interface scores a trace, whether the score comes from a rule, an executable check, an LLM judge, or human feedback. Any grader can also serve as an RL reward.

**Depends on.** Phase 1.

**Adds.**

- `src/resurgo/core/types/grade.py`
- `src/resurgo/core/configs/params/grader_params.py`, `src/resurgo/core/configs/grader_config.py`
- `src/resurgo/graders/` (files in section 4.1)
- `src/resurgo/builders/graders.py`
- `src/resurgo/datasets/grpo/rewards/grader_reward.py`
- `src/resurgo/cli/grade.py`
- `docs/user_guides/graders.md`

**Touches.** Registry (`GRADER`); `core/configs/__init__.py`; [rewards/__init__.py](src/resurgo/datasets/grpo/rewards/__init__.py) (export the new reward); `cli/main.py`; `test_parse_configs.py` (add `GraderConfig`).

**Steps.**

1. **P3.1 Types.**

   ```python
   class GradeInput(BaseModel):
       trace: Trace
       reference: JsonValue = None       # gold answer, when one exists
       feedback: list[TraceFeedback] = []


   class GradeResult(BaseModel):
       trace_id: str
       grader_id: str
       grader_version: str
       score: float                      # always in [0, 1]
       passed: bool | None = None
       explanation: str | None = None
       details: dict[str, JsonValue] = {}
       failed: bool = False              # the grader itself failed
       created_at: datetime
   ```

   `failed=True` is distinct from a score of zero. A grader outage must not look like a bad model.

2. **P3.2 Base class.** `BaseGrader.grade(inputs) -> list[GradeResult]`, batch in and batch out, order preserved, one result per input.

3. **P3.3 Trajectory rendering.** Render a multi-turn trace, tool calls included, into text for a judge prompt. This replaces the two-message limit noted in section 2.3. It offers placeholders `{trajectory}`, `{final_response}`, `{first_user_message}` and `{reference}`. Add a token budget with middle truncation that keeps the first user turn and the final assistant turn.

4. **P3.4 Adapters.**

   - `JudgeGrader` wraps `SimpleJudge`, `RubricJudge` or `RuleBasedJudge` from a `JudgeConfig` and reads the score from `JudgeOutput.field_scores`. Existing judge YAMLs work unchanged.
   - `RewardFunctionGrader` wraps a registered `REWARD_FUNCTION`, for example `sql_execution_match`, for offline grading.
   - `FeedbackGrader` maps human feedback to a score with a configurable table.
   - `CompositeGrader` is a weighted sum with the same rules as `combined_reward`: a missing weight is 1 and a failed component contributes nothing.

5. **P3.5 Grader as reward.** Register `resurgo_grader` as a `REWARD_FUNCTION` with the verl signature `(data_source, solution_str, ground_truth, extra_info, **kwargs)` and a `grader_config_path` argument. Follow [rar_medicine_reward.py](src/resurgo/datasets/grpo/rewards/rar_medicine_reward.py): one process-wide grader built under a lock, a bounded semaphore, retry with backoff. Unlike that file, count failures and raise once the failure rate passes a configured threshold, because silent zero rewards corrupt training.

6. **P3.6 Calibration.** `resurgo grade calibrate` compares a grader with human labels on the same traces and reports accuracy, Cohen's kappa and rank correlation. `GraderConfig` carries a minimum agreement; the loop refuses to use a grader as a reward below it.

7. **P3.7 CLI.** `resurgo grade run -c grader.yaml` reads traces by query, writes grades through `append_grades`, and is resumable: traces already graded by the same grader id and version are skipped.

**Tests.** `tests/unit/graders/test_*.py` per module with a stub judge; `tests/unit/datasets/grpo/rewards/test_grader_reward.py`; a test that an existing judge YAML from `configs/projects/judges/` loads through `JudgeGrader`.

**Completion check.** The NL2SQL traces are graded by `sql_execution_match` through `RewardFunctionGrader` and by a rubric judge through `JudgeGrader`, both through one `GraderConfig`. Calibration output on a labeled sample is produced.

### Phase 4: Curation

**Goal.** Graded traces become training and evaluation datasets that the existing trainers load without modification, each with a manifest.

**Depends on.** Phases 1 and 3.

**Adds.** `src/resurgo/core/types/dataset_manifest.py`; `core/configs/curation_config.py` and params; `src/resurgo/curation/` except `environment_builder.py`; `src/resurgo/cli/curate.py`; `docs/user_guides/curation.md`.

**Touches.** `core/configs/__init__.py`; `cli/main.py`; `test_parse_configs.py`.

**Steps.**

1. **P4.1 Selection.** Filter traces by query, grade thresholds per grader, and feedback kinds.
2. **P4.2 Deduplication.** Hash a normalized form of the prompt. Keep one trace per hash, preferring the highest grade.
3. **P4.3 Splits.** Split by time, not at random: training uses traces up to a cutoff, evaluation uses traces after it. Record the cutoff in the manifest. A named evaluation set, once created, is frozen.
4. **P4.4 Leakage check.** Fail the build if any prompt hash in a training split appears in any frozen evaluation set of the workspace.
5. **P4.5 SFT builder.** High-grade traces, and traces with a correction where the corrected message replaces the original, written as `Conversation` JSONL for the `text_sft` dataset.
6. **P4.6 Preference builder.** A correction gives a pair: the original output is `rejected`, the correction is `chosen`. `text_dpo_jsonl` expects `prompt`, `chosen` and `rejected` as strings already rendered through the chat template, so this builder takes a model name and renders each exactly once using `build_tokenizer`.
7. **P4.7 RL task builder.** Write rows in the form `VerlGrpoTrainer` reads: the prompt is the conversation up to and including the last user or tool message, and `metadata` holds `agent_name: tool_agent`, `ground_truth`, `ability` and `tools_kwargs`. Read `_create_verl_data_entry_from_conversation` in [verl_grpo_trainer.py](src/resurgo/core/trainers/verl_grpo_trainer.py) first; that function defines the contract.
8. **P4.8 Manifest.** Every dataset directory gets a `manifest.json`: dataset id, builder, query, grader ids and versions, cutoff, row counts, a content hash, and parent dataset ids.

**Tests.** `tests/unit/curation/test_*.py`. For each builder, a round-trip test that loads the written file through the real dataset class (`TextSftJsonLinesDataset`, `TextDpoJsonlinesDataset`) and, for RL rows, passes a row through `_create_verl_data_entry_from_conversation`. A leakage test that must fail the build.

**Completion check.** From one set of graded NL2SQL traces, `resurgo curate` writes an SFT set, a preference set and an RL task set, and an existing training config pointed at each one starts training without a data error.

### Phase 5: Environments from traces

**Goal.** The tools an agent used in production are rebuilt as an offline environment, with the tool schema written in one place.

**Depends on.** Phases 1 and 4.

**Adds.** `src/resurgo/environments/replay_environment.py`; `src/resurgo/curation/environment_builder.py`; `src/resurgo/cli/envs.py`; a section in `docs/user_guides/train/`.

**Touches.** [src/resurgo/environments/__init__.py](src/resurgo/environments/__init__.py) (import and export, which also registers the type); `cli/main.py`.

**Steps.**

1. **P5.1 Replay environment.** `@register_environment("replay")`, a `BaseEnvironment` subclass with a `from_params` classmethod like the others. It holds a table from tool id and canonical arguments to recorded output. Reuse the argument canonicalization of `ToolLookupEntry.input_key` in [lookup_environment.py](src/resurgo/environments/lookup_environment.py) so the two environments agree on equality. A `miss_policy` setting decides what happens for arguments never seen: `error` returns a tool error the model can read, and `simulate` delegates to a `SimulatedEnvironment` seeded with recorded examples for that tool.
2. **P5.2 State.** Tools that only read are safe to replay. Tools that write are not: replaying a recorded result does not reproduce the state change. Mark each tool `read_only` from configuration and refuse `miss_policy: simulate` for a tool that is not read-only unless the user opts in. Return `requires_isolation() -> True` when any tool is stateful.
3. **P5.3 Builder.** From a trace query, collect tool definitions from `conversation.tools` and tool call and result pairs from the messages. Write `environment_config.yaml` and `verl_tool_config.yaml` together from that one source. The verl file uses `class_name: resurgo.core.trainers.verl_agentic.resurgo_verl_tool.ResurgoVerlTool`, as in [verl_tool_config.yaml](configs/examples/grpo_verl_nl2sql/verl_tool_config.yaml).
4. **P5.4 Fidelity check.** `resurgo envs check` replays every source trace's tool calls through the built environment and reports the share that return the recorded output. Anything under 100 percent for read-only tools is a bug in canonicalization.
5. **P5.5 Coverage report.** Report, per tool, how many distinct argument sets were recorded. Low coverage tells the user the environment will mostly hit the miss policy.

**Tests.** `tests/unit/environments/test_replay_environment.py`, modeled on `test_lookup_environment.py`; `tests/unit/curation/test_environment_builder.py`, which loads the generated YAML through `EnvironmentConfig.from_yaml` and `ToolRouter.from_environment_config`.

**Completion check.** An environment built from NL2SQL traces passes the fidelity check, and `ToolRouter` routes a recorded call to the recorded result.

### Phase 6: Model registry

**Goal.** Every trained model is a versioned record with lineage, and `production` is an alias that can move forward and back.

**Depends on.** Phase 0. Independent of phases 1 to 5.

**Adds.** `src/resurgo/core/types/model_version.py`; `src/resurgo/model_registry/`; `src/resurgo/builders/model_registries.py`; `src/resurgo/cli/models.py`; `docs/user_guides/model_registry.md`.

**Touches.** Registry (`MODEL_REGISTRY`); `cli/main.py`.

**Steps.**

1. **P6.1 Type.** `ModelVersion` holds: version id, base model, adapter location, parent version id, stage (`candidate`, `staging`, `production`, `archived`, `rejected`), training config snapshot, dataset manifest ids, grader ids and versions, gate report id, the git commit from [git_utils.py](src/resurgo/utils/git_utils.py), the Resurgo version, and timestamps.
2. **P6.2 Interface.** `register`, `get`, `list`, `set_stage`, `set_alias`, `resolve_alias`, `history`.
3. **P6.3 Local registry.** One directory per version with a `manifest.json`. Aliases live in one file, updated by writing a temporary file and renaming it, under a lock. Every alias change appends to an audit log with who, when, and from which version to which.
4. **P6.4 Registration is explicit.** `resurgo models register --from <training output_dir>` reads the output directory and copies or links the adapter. Do not modify [src/resurgo/train.py](src/resurgo/train.py) to register automatically; the loop runner calls registration after training.
5. **P6.5 Promote and rollback.** `promote` requires an accepted gate report unless `--force` is passed, and `--force` is logged. `rollback` moves `production` to the previous production version from the audit log.

**Tests.** `tests/unit/model_registry/test_local_model_registry.py`: concurrent alias updates, rollback order, promotion refused without a gate report.

**Completion check.** Two versions are registered, the second is promoted, `rollback` restores the first, and the audit log shows three entries.

### Phase 7: Evaluation gate

**Goal.** A candidate is accepted or rejected by a recorded, repeatable comparison on data it was not trained on.

**Depends on.** Phases 3, 4, 5 and 6.

**Adds.** `src/resurgo/agents/agent_runner.py`; `src/resurgo/gates/`; `core/types/gate_report.py`; `core/configs/gate_config.py` and params; `src/resurgo/cli/gate.py`; `docs/user_guides/gate.md`.

**Touches.** `core/configs/__init__.py`; `cli/main.py`; `test_parse_configs.py`.

**Steps.**

1. **P7.1 Agent runner.** A small class that takes a `BaseInferenceEngine`, a `ToolRouter` and a task, and runs the model-and-tools loop until the model stops calling tools or a turn limit is reached. It returns a `Trace` with `source="eval"`. Call `router.for_sample()` for each task and `close()` it afterwards, as the synthesizer does. This is new code; leave the synthesizer untouched.
2. **P7.2 Arms.** A gate has a candidate, a baseline (the current `production` alias) and an optional reference, which may be a frontier API model through any existing engine. Each arm runs the same tasks in the same environment, and the same graders score all arms.
3. **P7.3 Statistics.** Scores are paired by task. Compute the mean difference and a confidence interval by paired bootstrap using `numpy`. Fix the random seed and record it.
4. **P7.4 Rules.** `GateConfig` holds the decision rules: a minimum candidate score; a minimum improvement over the baseline, tested on the lower bound of the interval; no regression on each named regression set; optional limits on latency and tokens per task; a maximum grader failure rate, above which the gate returns `inconclusive` rather than a decision.
5. **P7.5 Report.** `GateReport` records every arm's score, the intervals, each rule with its result, the decision (`accept`, `reject`, `inconclusive`), the dataset manifest ids, and the grader versions. Write it as JSON and as a readable Markdown file.
6. **P7.6 Refuse contaminated data.** The gate checks the candidate's lineage and fails if an evaluation set it is about to use appears among the candidate's training datasets.

**Tests.** `tests/unit/agents/test_agent_runner.py` with a scripted fake engine; `tests/unit/gates/test_statistics.py` against known distributions; `tests/unit/gates/test_gate.py` for each rule and for the contamination refusal.

**Completion check.** On the NL2SQL held-out set, the gate produces a report comparing a fine-tuned adapter with its base model, and running it twice with the same seed gives identical numbers.

### Phase 8: Self-hosted serving

**Goal.** Model versions are served from infrastructure the user controls, the `production` alias decides which one answers, and rollback takes one command.

**Depends on.** Phase 6.

**Adds.** `src/resurgo/deploy/vllm_client.py`; an example config under `configs/examples/deploy/` whose name ends in `_deploy.yaml` so the config-parse test skips it (R6); a section in [docs/user_guides/deploy.md](docs/user_guides/deploy.md).

**Touches.** [base_client.py](src/resurgo/deploy/base_client.py): append `VLLM = "vllm"` to `DeploymentProvider`. [src/resurgo/cli/deploy.py](src/resurgo/cli/deploy.py): one new branch in the provider selection near line 125. [src/resurgo/deploy/__init__.py](src/resurgo/deploy/__init__.py): export.

**Steps.**

1. **P8.1 Read the vLLM documentation for the pinned version.** The `ci_cpu` extra pins `vllm>=0.14,<0.24`. The published documentation describes `--enable-lora` and `--lora-modules name=path` at startup, and `/v1/load_lora_adapter` and `/v1/unload_lora_adapter` at runtime. Some versions require `VLLM_ALLOW_RUNTIME_LORA_UPDATING=True` for the runtime endpoints, and the documentation warns against runtime loading outside a trusted environment. Confirm each of these for the version in use before writing code.
2. **P8.2 Client.** `VllmDeploymentClient` implements `BaseDeploymentClient`. `upload_model` records an adapter location. `create_endpoint` starts a vLLM server for a base model, either as a local process or as a job through the existing launcher. `update_endpoint` loads or unloads adapters. Each adapter is served under its model version id.
3. **P8.3 Alias.** Serving the `production` alias means loading the production adapter under the stable name `production`, so clients never change their request. Promotion reloads that name; rollback reloads the previous adapter.
4. **P8.4 Attribution.** The capture path records which version answered. Document that clients must send the version id or alias as the `model`, and that the recorder resolves an alias to a version id at capture time.
5. **P8.5 Staged rollout (later step).** Shadow mode sends a copy of each request to the candidate and records the result without returning it. Canary mode sends a fixed share of traffic to the candidate. Both need a routing layer in front of vLLM; design it with the HTTP service in section 8 rather than here.

**Tests.** `tests/unit/deploy/test_vllm_client.py` with mocked HTTP in the style of the Fireworks client tests. No test starts a real server.

**Completion check.** On a GPU machine, two adapters of one base model are served, the alias is switched from one to the other and back, and a request to `production` returns a response from the expected adapter each time.

### Phase 9: Loop orchestrator

**Goal.** One command runs stages 1 to 8 in order, can be stopped and resumed, and leaves a complete record.

**Depends on.** Phases 1 to 7. Phase 8 is needed only for the deploy stage.

**Adds.** `core/configs/loop_config.py` and params; `src/resurgo/loop/`; `src/resurgo/cli/loop.py`; `configs/examples/loop_nl2sql/` with `loop.yaml`, `grader.yaml`, `curation.yaml`, `gate.yaml` and a README; `scripts/examples/loop_demo/simulate_production.py`; `docs/user_guides/loop.md`.

**Touches.** Registry (`LOOP_STAGE`); `core/configs/__init__.py`; [src/resurgo/__init__.py](src/resurgo/__init__.py) (lazy `run_loop`); `cli/main.py`; `test_parse_configs.py` (add `LoopConfig`).

**Steps.**

1. **P9.1 Stage contract.**

   ```python
   class BaseLoopStage(ABC):
       name: str

       def inputs_fingerprint(self, context: LoopContext) -> str: ...
       def run(self, context: LoopContext) -> StageResult: ...
   ```

   A stage reads from the workspace and the results of earlier stages, and writes to the workspace. It calls only public functions: `resurgo.train`, `resurgo.evaluate`, the graders, the builders, the registry. It never shells out to the `resurgo` CLI.

2. **P9.2 State.** `loop/runs/<run_id>/state.json` holds, per stage, the status, the input fingerprint, the result, and timestamps. It is written by temporary file and rename after every stage.

3. **P9.3 Runner.** Stages run in order. A stage whose fingerprint matches a completed entry is skipped. `--resume <run_id>` continues after the last completed stage. `--until <stage>` stops early. `--dry-run` prints what would run. A failed stage stops the run and leaves the state readable.

4. **P9.4 Stages.** `ingest`, `grade`, `curate`, `build_environment`, `train`, `register`, `gate`, `promote`, `deploy`. The `train` stage loads an existing `TrainingConfig` YAML, applies overrides for dataset paths and output directory, and calls `resurgo.train`, or submits a `JobConfig` through the launcher when a cloud is configured.

5. **P9.5 Approval.** `promote` has a mode of `auto` or `manual`. In manual mode the run pauses with status `awaiting_approval`, and `resurgo loop approve <run_id>` continues it. The approver and time are written to the registry audit log.

6. **P9.6 Example and demo.** `simulate_production.py` plays the role of the production agent: it runs a base model on Spider development questions through the agent runner and records traces. The README walks through one full loop run and what to expect.

7. **P9.7 End-to-end test.** A test marked `e2e` runs the loop on CPU with SmolLM-135M and the SFT path only, on a handful of synthetic traces. The GRPO path needs GPUs and verl and is exercised manually; write the manual procedure in the example README.

**Tests.** `tests/unit/loop/test_runner.py` with fake stages (skip on matching fingerprint, resume, stop on failure, approval pause); `tests/unit/loop/test_state.py`; `tests/e2e/test_loop_e2e.py`.

**Completion check.** The demo completes two consecutive loop runs on NL2SQL. The second run trains on traces produced by the model the first run promoted, and the gate report of the second run compares against the first run's model.

### Phase 10: Continual-learning quality

**Goal.** Repeated loop runs make the model better at new cases without making it worse at old ones.

**Depends on.** Phase 9.

**Steps.**

1. **P10.1 Rehearsal.** Each training run mixes a share of earlier datasets with the new one, using the dataset mixture support that `DataParams` already has. `CurationConfig` gets a `rehearsal` block: which earlier manifests and what proportion.
2. **P10.2 Initialization policy.** `LoopConfig.train.init_from` is `base` (retrain the adapter from the base model on all data so far) or `previous` (continue from the previous adapter with `ModelParams.adapter_model` and `adapter_trainable`). Default to `base`: it is slower and does not accumulate drift. Document the trade-off.
3. **P10.3 Forgetting metric.** The gate evaluates every candidate on all earlier frozen evaluation sets and reports the change per set. A rule `max_regression_per_set` rejects a candidate that drops too far on any of them.
4. **P10.4 Triggers.** `resurgo loop run --if-needed` starts a run only when a condition holds: enough new traces since the last run, or a drop in the rolling production grade. Scheduling itself stays outside Resurgo (cron, CI, or the launcher).
5. **P10.5 Grader drift.** Re-run calibration on fresh human labels on a schedule and block the loop when agreement falls below the configured minimum.
6. **P10.6 Experimental: learned graders.** Propose a rubric from a small set of expert-graded traces, then calibrate it like any other grader. Gate this behind its own flag; it is research, and its output must pass calibration before use.
7. **P10.7 Experimental: small-batch updates.** Training on very small groups of new traces. Keep it behind a flag and never promote its output without the gate.

**Completion check.** Across five simulated loop runs, the report shows the score on the newest evaluation set and on the first one, and the regression rule has been shown to reject a deliberately degraded candidate.

### Phase 11: Platform surface

**Goal.** Make the loop usable by a team rather than by one person at a terminal. These are the "more parts" to add later; section 8 lists where each one attaches.

**Steps, in suggested order.**

1. **P11.1 MCP tools.** Add trace, grade, model and loop tools to [src/resurgo/mcp/server.py](src/resurgo/mcp/server.py), each backed by a service module beside the existing ones.
2. **P11.2 HTTP service.** An ingestion endpoint for traces and feedback, read endpoints for everything in the workspace, and the routing layer for shadow and canary traffic. This needs a web framework; add it as a new extra (R9).
3. **P11.3 Storage backends.** A database-backed `BaseTraceStore` and `BaseModelRegistry`, and object storage for adapters.
4. **P11.4 Dashboard.** Built on the HTTP service. [resurgo_style.md](resurgo_style.md) holds a design reference for it.
5. **P11.5 Access control and audit.** Projects, roles, API keys, and an audit trail across all operations.
6. **P11.6 Connectors.** Direct import from observability tools, each as one module under `traces/interop/`.

## 6. Milestones

The phases are ordered by dependency, but the first working loop does not need all of every phase. Build the thinnest path first, then widen it.

| Milestone | Steps | What it proves |
|---|---|---|
| M0 Clean baseline | Phase 0 | The starting state is known |
| M1 Traces in, datasets out | P1.1 to P1.8, P2.1, P3.1 to P3.4, P3.7, P4.1 to P4.5, P4.8 | Recorded runs become an SFT dataset that trains |
| M2 Measured improvement | P6.1 to P6.4, P7.1 to P7.5 | A trained adapter is compared with its base model and recorded |
| M3 One-command loop | P9.1 to P9.4, P9.6 | Two consecutive loop runs on NL2SQL with SFT |
| M4 RL in the loop | P3.5, P4.7, P5.1 to P5.4 | The loop trains with GRPO against a replay environment |
| M5 Served and reversible | Phase 8, P6.5, P9.5 | Promotion and rollback against a live endpoint |
| M6 Safe over many runs | Phase 10 | No forgetting across five runs |

Status table. Update it at the end of every step.

| Phase | Status | Branch | Unit tests (pass / fail / skip) | Notes |
|---|---|---|---|---|
| 0 | Not started | | | |
| 1 | Not started | | | |
| 2 | Not started | | | |
| 3 | Not started | | | |
| 4 | Not started | | | |
| 5 | Not started | | | |
| 6 | Not started | | | |
| 7 | Not started | | | |
| 8 | Not started | | | |
| 9 | Not started | | | |
| 10 | Not started | | | |
| 11 | Not started | | | |

## 7. How to work one step

Follow this for every step in section 5.

1. Read the files the step names. Read the existing module the step tells you to follow as a pattern.
2. Create a branch from the last completed step (R1).
3. Write the tests first, from the "Tests" line of the phase.
4. Implement. Keep the change to the files the phase lists. If a step seems to need a change elsewhere, stop and reconsider: the phases were designed so that it does not.
5. Run the checks, in this order:

   ```shell
   pytest tests/unit/<package> -q
   pytest tests/unit/cli/test_cli_speed_regression.py tests/unit/cli/test_cli_main.py -q
   pytest tests/unit/core/configs/test_parse_configs.py tests/unit/core/test_registry.py -q
   pre-commit run --all-files
   cd tests/unit && pytest -s -m "not e2e and not e2e_eternal and not single_gpu and not multi_gpu" --timeout=300
   ```

6. Compare the full-suite counts with the baseline in section 6. A test that passed at baseline and fails now is a regression; fix it before going on.
7. Confirm the default CLI is unchanged: `resurgo --help` without `RESURGO_ENABLE_EXPERIMENTAL_FEATURES` matches the baseline output.
8. Update the docs page for the phase and the status table.
9. Commit locally. Do not push or open a pull request without explicit approval (R2).

Checklist for a finished step:

- [ ] Only additive changes to existing files (R3)
- [ ] No module-level heavy import in any `cli/` file (R4)
- [ ] New config class exported and added to both lists in `test_parse_configs.py` (R6)
- [ ] New registry members appended, not inserted (R8)
- [ ] No new core dependency (R9)
- [ ] Unit tests added in the mirrored path, no network, no GPU (R11)
- [ ] No real trace data in the commit (R12)
- [ ] Public classes and functions have Google-style docstrings (R13)
- [ ] Full unit suite counts match or exceed the baseline

## 8. Future parts and their extension points

The architecture leaves a defined place for each later addition, so adding it does not require changing what is already built.

| Future part | Attaches at | What it implements |
|---|---|---|
| New trace source (an observability tool, a message queue) | `traces/interop/` | One import function returning `Trace` objects |
| New storage backend | `TRACE_STORE`, `MODEL_REGISTRY` registry types | `BaseTraceStore`, `BaseModelRegistry` |
| New grader kind | `GRADER` registry type | `BaseGrader` |
| New training method | `TrainerType` and `build_trainer`, as today | A curation builder that writes its row format |
| New environment kind | `ENVIRONMENT` registry type | `BaseEnvironment` with `from_params` |
| New serving target | `DeploymentProvider` and `BaseDeploymentClient` | One client class |
| New loop stage | `LOOP_STAGE` registry type | `BaseLoopStage` |
| HTTP service, dashboard | A new `server/` package that reads through the same store and registry interfaces | No change to the loop |
| Thin capture client | `traces/` split into its own distribution (decision D1) | The `Trace` JSON schema is the contract |
| Multi-tenant hosting | `Workspace` gains a tenant dimension; stores gain access checks | No change to stage code |

Two rules keep these extension points honest. Stage code depends on the abstract interfaces, never on the JSONL store or the local registry directly. And the on-disk formats carry a `schema_version`, with a reader for every version ever written.

## 9. Risks and open decisions

### 9.1 Decisions to make

**D1. How production applications capture traces.** Importing `resurgo` loads `transformers` and takes about 1.5 seconds, and installing it pulls in `torch`, `skypilot` and the rest of the core dependencies. Few teams will add that to a production service. Three options:

- Record in the application with the in-package recorder and accept the weight. Simple, but heavy.
- Do not put Resurgo in the application at all: export traces from the existing observability stack or log OpenAI-format requests, and import them. No application change. This is what phase 2 enables, and it is the recommended starting point.
- Publish a thin client as a separate distribution that depends only on `pydantic`. Best experience, but a second package to release. Section 4.2 keeps `traces/` free of heavy imports so this stays possible.

**D2. Where the model registry lives.** A local directory is the default in phase 6. MLflow is already a core dependency and has a model registry. An MLflow-backed `BaseModelRegistry` is a reasonable second implementation; check the MLflow 3 API before committing to it.

**D3. Default initialization policy.** Phase 10 defaults to retraining the adapter from the base model on every run. Continuing from the previous adapter is cheaper. Revisit once there are measurements from five or more runs.

**D4. Project and repository naming.** Decided: the package is `resurgo` and the repository is `tanzil7890/resurgo-main`; the README, docs, notebooks, configs and `cli_utils.py` all use it. Still open: publishing on PyPI as `resurgo`.

### 9.2 Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Grader is wrong | The loop optimizes the wrong thing and the gate agrees with it, since both use the grader | Calibration against human labels (P3.6); at least one grader in the gate that is not used as the training reward; periodic re-calibration (P10.5) |
| Evaluation data leaks into training | Gate scores are inflated | Time-based splits (P4.3), leakage check (P4.4), lineage check in the gate (P7.6) |
| Replay environment diverges from the real tools | The model learns behavior that fails in production | Fidelity and coverage reports (P5.4, P5.5); read-only restriction (P5.2); shadow traffic before full promotion (P8.5) |
| Feedback loop on model-generated data | Each model trains on the previous model's outputs and quality drifts | Train on corrections and high-grade traces only; rehearsal on earlier data (P10.1); forgetting metric (P10.3) |
| Sensitive data in traces | Privacy and compliance exposure | Redaction before write (P1.5); gitignored workspace (R12); `content_mode` |
| OpenTelemetry GenAI conventions change | Importer breaks | Mapping isolated in one module with the source commit recorded (P2.3) |
| verl and vLLM version drift | RL training or serving breaks on upgrade | Version checks in `utils/packaging.py`, as the code already does for verl 0.7 |
| Scope | The loop is never finished because every phase is built to completion | Follow the milestones in section 6: thin path first |

## 10. References

Repository files that define a contract this guide relies on:

- Conversation and tool types: [src/resurgo/core/types/conversation.py](src/resurgo/core/types/conversation.py), [src/resurgo/core/types/tool_call.py](src/resurgo/core/types/tool_call.py)
- Config base classes: [src/resurgo/core/configs/base_config.py](src/resurgo/core/configs/base_config.py), [src/resurgo/core/configs/params/base_params.py](src/resurgo/core/configs/params/base_params.py)
- Component registry: [src/resurgo/core/registry/registry.py](src/resurgo/core/registry/registry.py)
- Environment base and router: [src/resurgo/environments/base_environment.py](src/resurgo/environments/base_environment.py), [src/resurgo/core/synthesis/tool_router.py](src/resurgo/core/synthesis/tool_router.py)
- verl row format and rewards: [src/resurgo/core/trainers/verl_grpo_trainer.py](src/resurgo/core/trainers/verl_grpo_trainer.py), [src/resurgo/core/trainers/verl_grpo_rewards.py](src/resurgo/core/trainers/verl_grpo_rewards.py)
- Tool-agent RL example: [configs/examples/grpo_verl_nl2sql/](configs/examples/grpo_verl_nl2sql/)
- Deployment interface: [src/resurgo/deploy/base_client.py](src/resurgo/deploy/base_client.py)
- CLI assembly: [src/resurgo/cli/main.py](src/resurgo/cli/main.py)
- Guard tests: [tests/unit/cli/test_cli_speed_regression.py](tests/unit/cli/test_cli_speed_regression.py), [tests/unit/core/configs/test_parse_configs.py](tests/unit/core/configs/test_parse_configs.py)
- CI: [.github/workflows/pretest.yaml](.github/workflows/pretest.yaml)

External sources, read on 2026-11-20:

- OpenTelemetry GenAI semantic conventions, spans: <https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-spans.md>
- OpenTelemetry GenAI semantic conventions, agent spans: <https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-agent-spans.md>
- vLLM LoRA adapter documentation: <https://docs.vllm.ai/en/stable/features/lora.html>
- verl multi-turn rollout documentation: <https://verl.readthedocs.io/en/latest/sglang_multiturn/multiturn.html>
- verl extension guide: <https://verl.readthedocs.io/en/latest/extend_guide.html>
- Trajectory: <https://www.trajectory.ai/>
- Remanence: <https://www.remanencelabs.ai/>

The vLLM and verl details in this guide come from search summaries of those pages, not from a full reading. Confirm them against the documentation for the installed version before coding phases 5 and 8.
