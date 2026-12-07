# Resurgo Backtesting: Implementation Guide

This guide describes how to build backtesting for AI workers inside Resurgo: take a company's finished human work, turn it into an exam, run any model or agent through that exam, and report with evidence whether the AI can do the work.

It is written for the developer of this repository and for coding agents working in it. Read sections 1 to 5 once. After that, work one step at a time from section 6 and follow the procedure in section 8 for every step.

Snapshot: the repository facts here were checked on 2026-11-21, at commit `1ddb744` plus the uncommitted working tree. No web sources were consulted while writing this guide. Statements about outside standards in section 5.7 come from general knowledge and must be confirmed before they are quoted to a customer.

**Implementation status (updated 2026-11-25).** Phases 0 to 3 are implemented, tested and committed on local branches; nothing has been pushed. Section 7 has the status table, and each step in section 6 carries a mark:

| Mark | Meaning |
|---|---|
| ✅ | Done, with tests |
| 🟡 | Partly done; the note under the step says what remains |
| ⬜ | Not started |

Where the code differs from the plan below, an **As built** note under the phase says how and why. Those notes win over the plan.

## Contents

1. What we are building
2. How this guide relates to the continual-learning guide
3. Where the repository stands today
4. Rules that keep the project unbroken
5. Target architecture
6. Phases
7. Milestones
8. How to work one step
9. Future parts and their extension points
10. Risks and open decisions
11. References

## 1. What we are building

### 1.1 The problem

Most companies have no AI agent in production for most of their work. The blocker is rarely the model. It is that nobody can show, with evidence the company trusts, that an AI does a specific piece of work as well as the people who do it now. The decision stays a matter of opinion, and pilots stall.

Every company already holds the evidence needed to settle the question: years of finished work. A closed ticket, a paid claim, a coded chart, a reviewed contract and an analyst's query each record what the person saw, what they decided, and often what happened afterwards.

### 1.2 The product

```text
 past human work ──► 1 import ──► 2 build exam ──► 3 run candidates ──► 4 score ──► 5 report
                                        │                                              │
                                        └──── training split ──► 6 train-to-pass ──────┘
                                                                        │
                                              7 forward test on new work ◄
```

1. **Import** work records from files: what the worker saw, what they decided, what happened later.
2. **Build an exam**: a frozen, versioned set of tasks from those records, split by time.
3. **Run candidates**: any model reachable through a Resurgo inference engine answers every task.
4. **Score**: compare each answer with the human decision and with the later outcome.
5. **Report**: one document that states how the candidate compares with the human team, where it fails, what it costs, and whether it meets the company's bar.
6. **Train-to-pass**: use the older records to train an open-weight model, then backtest it again on the same exam.
7. **Forward test**: once a candidate passes, run it beside the human team on new work and keep scoring.

The same idea made software engineering measurable for AI: benchmarks built from real issues and the fixes people wrote for them. This guide builds the engine that does it for any kind of work, privately, from each company's own history.

### 1.3 Terms used in this guide

| Term | Meaning |
|---|---|
| Work spec | The definition of one kind of work: its instructions, the shape of a decision, how records map to it. |
| Work record | One finished unit of human work: inputs, decision, outcome, time, worker. |
| Decision | What the worker produced: a label, a structured answer, text, or a query. |
| Outcome | What happened after the decision that shows whether it was right: upheld, overturned, reopened, paid. |
| Exam | A frozen set of tasks built from work records, with splits and a manifest. |
| Task | One exam item: a prompt, optional tools, a reference decision. |
| Candidate | An AI under test: a model, an inference engine, a prompt, sampling settings. |
| Attempt | One candidate's answer to one task. |
| Human baseline | How consistent and how accurate the human team itself was on the same work. |
| Backtest run | All candidates against one exam, producing one report. |
| Workspace | The directory holding records, exams, runs and reports for one project. |

The word "job" is not used for work definitions anywhere in code or config. In this repository `JobConfig` is the cloud launcher's configuration.

### 1.4 Scope

Version one covers decision work: the worker reads a case and produces a decision, optionally after read-only lookups. Classification, triage, coding, extraction, review and query-writing all fit.

Long interactive work, where each action changes what happens next, is outside version one. A recording cannot say how the world would have responded to a different action. Section 9 lists it as a future part.

## 2. How this guide relates to the continual-learning guide

[CONTINUAL_LEARNING_GUIDE.md](CONTINUAL_LEARNING_GUIDE.md) describes a loop that improves an agent already in production. This guide describes what comes before that: proving an AI can do the work at all. Build this guide first. The loop becomes the later part that keeps a passing candidate improving.

The two guides share components. Each shared component is built once, at the path below, to the design in the continual-learning guide. Where this guide needs less than the full design, the step says which subset to build.

| Shared component | Path | Defined in the other guide | Built here in | Status |
|---|---|---|---|---|
| Workspace helper | `src/resurgo/utils/workspace.py` | Section 4.4, step P1.2 | Phase 1 | ✅ Backtest paths; loop paths are added when the loop is built |
| Redaction | `src/resurgo/traces/redaction.py` | Step P1.5 | Phase 1 | ✅ Works on any JSON value; a `Trace` adapter comes with the trace type |
| Trace type | `src/resurgo/core/types/trace.py` | Section 4.3, step P1.1 | Phase 4 | ⬜ |
| Grade types and graders | `src/resurgo/core/types/grade.py`, `src/resurgo/graders/` | Phase 3 | Phase 3 | ✅ `GradeInput.item_id` replaces the other guide's `trace_id` |
| Bootstrap statistics | `src/resurgo/gates/statistics.py` | Step P7.3 | Phase 5 | ⬜ |
| Agent runner | `src/resurgo/agents/agent_runner.py` | Step P7.1 | Phase 7 | ⬜ |
| Replay environment | `src/resurgo/environments/replay_environment.py` | Steps P5.1, P5.2 | Phase 7 | ⬜ |

Phase 0 is identical in both guides. Do it once.

## 3. Where the repository stands today

### 3.1 What exists and how it maps to backtesting

| Backtest stage | Reusable code | Gap |
|---|---|---|
| Import | `DatasetReader` in [dataset_ingestion.py](src/resurgo/core/synthesis/dataset_ingestion.py) reads CSV, JSONL, JSON, Parquet, XLSX and Hugging Face datasets into rows; `DocumentReader` in [document_ingestion.py](src/resurgo/core/synthesis/document_ingestion.py) reads PDF, DOCX and text | No work-record type, no field roles, no look-ahead guard |
| Exam | `Conversation` in [conversation.py](src/resurgo/core/types/conversation.py) holds a prompt with tool definitions | No task type, no time-based split, no manifest |
| Candidates | More than 20 engines behind `build_inference_engine` in [inference_engines.py](src/resurgo/builders/inference_engines.py); every `*infer.yaml` under [configs/](configs/) is an `InferenceConfig`; batch `infer` with resume built into [base_inference_engine.py](src/resurgo/core/inference/base_inference_engine.py) | No notion of a candidate; no budget control |
| Structured answers | `GuidedDecodingParams` in [guided_decoding_params.py](src/resurgo/core/configs/params/guided_decoding_params.py) constrains output to a choice list, a JSON schema or a regular expression | Nothing parses an answer back into a decision |
| Scoring | Judges in [src/resurgo/judges/](src/resurgo/judges/); executable rewards such as [sql_execution_match.py](src/resurgo/datasets/grpo/rewards/sql_execution_match.py) | No grader interface, no agreement metrics, no confidence intervals, no human baseline |
| Cost | The remote engine stores token usage in `conversation.metadata["usage"]` | No price table, no cost per task |
| Tools | `lookup` and `database` environments in [src/resurgo/environments/](src/resurgo/environments/); `ToolRouter` in [tool_router.py](src/resurgo/core/synthesis/tool_router.py) | No environment built from records; no runner for model-and-tool loops outside synthesis and verl |
| Train-to-pass | TRL SFT and DPO, verl GRPO, LoRA; dataset classes `text_sft` and `text_dpo_jsonl` | No builder from work records |
| Report | None | Everything |

### 3.2 Facts verified on 2026-11-21

- The working tree is unchanged since 2026-11-20: branch `main`, one commit, 533 modified files, 7 deleted, 4 untracked. Phase 0 has not been done. *(Done on 2026-11-25; see the Phase 0 as-built note.)*
- A subset of unit tests passed on 2026-11-20: 469 tests across environments, judges, the registry and the CLI entry point. The full suite has not been run.
- The local virtual environment is Python 3.11.13 without `verl`, `vllm` or `fastmcp`. *(On 2026-11-25 the `dev`, `docs`, `gcp`, `mcp`, `synthesis`, `tune`, `torchdata` and `file_formats` extras and `boto3` were installed; `vllm`, `llama-cpp-python` and `verl` are still missing.)*
- Demo material already in the repository: the Spider NL2SQL example in [configs/examples/grpo_verl_nl2sql/](configs/examples/grpo_verl_nl2sql/) with its builder [build_spider_tool_agent.py](scripts/datasets/build_spider_tool_agent.py), and two synthetic health-record agents under [configs/examples/synthesis/](configs/examples/synthesis/).

### 3.3 Limits that affect this guide

- `DatasetReader.read` takes a `DatasetSource` from the synthesis parameters. Reuse it by constructing that object. Do not change its signature.
- Token usage is recorded by the remote engines. Local engines may not record it. Cost reporting must handle a missing value.
- `supports_native_tool_calling` in [native_tool_calling.py](src/resurgo/inference/native_tool_calling.py) lists the engines that can call tools. A candidate on another engine can only take tasks without tools.
- [src/resurgo/judge.py](src/resurgo/judge.py) accepts only two-message conversations in `judge_conversations_file`. Grading goes through the grader classes in phase 3, not through that function.
- `experimental_features_enabled()` in [src/resurgo/cli/main.py](src/resurgo/cli/main.py) is defined and unused. New commands hide behind it.

## 4. Rules that keep the project unbroken

Rules R1 to R14 are the same as in the continual-learning guide and are restated here so this guide stands alone. R15 to R18 are specific to backtesting.

**R1. Work on a branch.** The `no-commit-to-branch` hook rejects commits to `main` and `deploy`. One branch per step.

**R2. Do not publish without approval.** [AGENTS.md](AGENTS.md) forbids pushing, forking or opening a pull request without explicit approval for that publication.

**R3. Add, do not change.** New packages, config classes, registry types and CLI groups. Never rename or remove an existing field, function, registry name or flag. A new field on an existing dataclass has a default.

**R4. Keep the CLI import light.** [test_cli_speed_regression.py](tests/unit/cli/test_cli_speed_regression.py) fails if importing `resurgo.cli.main` loads `torch` or `resurgo.core`. CLI modules import `typer`, `rich` and `resurgo.cli.*` at module level and everything else inside the command function, as [src/resurgo/cli/synth.py](src/resurgo/cli/synth.py) does.

**R5. Keep the package root lazy.** Functions in [src/resurgo/__init__.py](src/resurgo/__init__.py) import their implementation inside the function body.

**R6. Every YAML under `configs/` must parse.** [test_parse_configs.py](tests/unit/core/configs/test_parse_configs.py) loads every `configs/**/*.yaml` against a fixed list of config classes. A new config class is exported from [src/resurgo/core/configs/__init__.py](src/resurgo/core/configs/__init__.py) and added to `valid_config_classes` in both tests of that file.

**R7. Use the right base type.** File and wire data are `pydantic.BaseModel` classes in `core/types/`. YAML configs are dataclasses extending `BaseConfig`, with groups extending `BaseParams` and validation in `__finalize_and_validate__`. Keep config field types simple, because configs pass through OmegaConf.

**R8. Extend the component registry safely.** Append new `RegistryType` members at the end. A name registers once. A new registrable package is imported by its builder before lookup.

**R9. Optional dependencies stay optional.** No additions to the core `dependencies` list in [pyproject.toml](pyproject.toml). Everything in phases 1 to 9 can be built with packages already in that list: `pandas`, `numpy`, `pydantic`, `jsonschema` and the standard library.

**R10. Follow the lint and type settings.** Ruff with Google docstrings, absolute imports, `pathlib`, 88 columns. Pyright basic mode.

**R11. Mirror the source tree in tests.** `src/resurgo/<package>/<module>.py` is tested in `tests/unit/<package>/test_<module>.py`. No network and no GPU in unit tests.

**R12. Treat records as sensitive data.** Work records hold customer and employee data. Workspaces live under the gitignored `output/` directory. Never commit real records. Fixtures are synthetic.

**R13. Document as you go.** Sphinx builds with `nitpick = True`. A new page needs a toctree entry in [docs/index.md](docs/index.md).

**R14. Know what the MCP server indexes.** It scans `configs/**/*.yaml`. Run `tests/unit/mcp/` after adding a config directory.

**R15. Never call a work definition a "job".** `JobConfig` and `JobResources` belong to the launcher. Use "work spec" in names, config keys and documentation.

**R16. Nothing from after the decision reaches a prompt.** A decision field, an outcome field, or any input stamped later than the decision time must never appear in a task prompt. This is enforced in code (phase 1) and by a test that plants sentinel values and searches every rendered prompt for them (phase 2).

**R17. An exam never changes.** Once built, an exam's tasks and manifest are read-only. A correction produces a new exam with a new id that names its parent.

**R18. A candidate is never tested on what it was trained on.** A candidate trained from records carries the ids of its training data. The runner refuses an exam that overlaps them.

## 5. Target architecture

### 5.1 Package map

```text
src/resurgo/
  core/
    types/
      work_record.py         # WorkRecord, RecordedToolCall
      exam.py                # ExamTask, ExamManifest, ReferenceQuality
      backtest_report.py     # BacktestReport, CandidateResult, StratumResult
      trace.py               # shared: attempts are stored as traces
      grade.py               # shared: GradeInput, GradeResult
    configs/
      work_spec_config.py    # WorkSpecConfig
      backtest_config.py     # BacktestConfig
      params/
        workspace_params.py  # shared: WorkspaceParams
        work_spec_params.py  # FieldMappingParams, DecisionParams, OutcomeParams,
                             # PromptParams, HumanCostParams
        backtest_params.py   # CandidateParams, BudgetParams, ThresholdParams,
                             # SplitParams
        grader_params.py     # shared
  backtest/
    records/
      importer.py            # source rows -> WorkRecord
      point_in_time.py       # look-ahead guards
      pseudonymize.py        # keyed hashing of worker and case ids
      profile.py             # data-quality profile
      record_store.py        # append-only JSONL store
    exams/
      prompt_renderer.py     # WorkRecord -> Conversation
      splitter.py            # time-based splits
      builder.py             # tasks, manifest, leakage checks
      human_baseline.py
    running/
      candidate.py           # CandidateParams -> inference engine
      budget.py              # cost estimate and limits
      runner.py              # resumable execution
    scoring/
      decision_parsing.py    # model text -> decision
      metrics.py             # agreement, validated accuracy, strata
      risk_coverage.py       # confidence versus error
      failure_analysis.py
    report/
      builder.py
      markdown_writer.py
    review/
      exporter.py            # disagreements out to experts
      importer.py            # adjudications back in
    training/
      dataset_builders.py    # records -> SFT, preference and RL rows
  graders/                   # shared
  agents/agent_runner.py     # shared
  gates/statistics.py        # shared
  environments/replay_environment.py   # shared
  traces/redaction.py        # shared
  utils/workspace.py         # shared
  cli/backtest.py
```

### 5.2 Dependency direction

```text
cli/backtest ──► package root (lazy) ──► backtest ──► graders, agents, gates, environments
                                             │
                                             ▼
                              builders ──► core/configs ──► core/types
```

`backtest/` depends on shared packages. Shared packages never import `backtest/`. `core/configs` never imports `resurgo.cli`.

As built, phases 1 to 3 added these files beyond the map in section 5.1: `backtest/hashing.py` (input hashes for duplicates and leaks), `backtest/records/sources.py` (lossless file reading), `backtest/exams/references.py` (reference rules), `backtest/exams/exam_store.py` (loading, integrity checks, sealed-use log), `core/configs/params/redaction_params.py` (shared redaction settings), `graders/comparison.py` and `graders/trajectory_rendering.py`. The exact-match and field-match graders share `graders/match_graders.py`.

### 5.3 Data model

Interface sketches. Field names are the contract. Write the final code with docstrings in the style of [tool_call.py](src/resurgo/core/types/tool_call.py), with `schema_version` and `extra="allow"` on every stored type.

```python
class RecordedToolCall(BaseModel):
    tool_name: str
    arguments: dict[str, JsonValue]
    result: JsonValue
    called_at: datetime | None = None


class WorkRecord(BaseModel):
    schema_version: int = 1
    record_id: str
    work_spec_id: str
    occurred_at: datetime                 # when the worker decided (UTC, aware)
    inputs: dict[str, JsonValue]          # only what was knowable at occurred_at
    decision: JsonValue                   # what the worker produced
    outcome: dict[str, JsonValue] | None = None  # outcome field -> value, if any
    outcome_at: datetime | None = None
    worker_id: str | None = None          # pseudonymized
    case_id: str | None = None            # groups repeat handling of one case
    strata: dict[str, str] = {}
    tool_calls: list[RecordedToolCall] = []
    metadata: dict[str, JsonValue] = {}


class ReferenceQuality(str, Enum):
    UNVALIDATED = "unvalidated"   # the human decision, no outcome known
    VALIDATED = "validated"       # the outcome confirms the human decision
    CORRECTED = "corrected"       # the outcome overturned it; reference is the outcome
    OVERTURNED = "overturned"     # overturned, no corrected decision; no reference
    ADJUDICATED = "adjudicated"   # an expert reviewed it in phase 6


class ExamTask(BaseModel):
    task_id: str
    record_id: str
    split: Literal["train", "calibration", "open", "sealed"]
    prompt: Conversation                  # system and user messages, tool definitions
    reference: JsonValue                  # the decision to compare against
    reference_quality: ReferenceQuality
    human_decision: JsonValue             # kept even when the reference was corrected
    strata: dict[str, str] = {}
    occurred_at: datetime
    environment_id: str | None = None     # set when the task has tools


class ExamManifest(BaseModel):
    exam_id: str
    parent_exam_id: str | None = None
    work_spec_id: str
    work_spec_hash: str
    created_at: datetime
    record_time_range: tuple[datetime, datetime]
    split_cutoffs: dict[str, datetime]
    task_counts: dict[str, int]
    reference_quality_counts: dict[str, dict[str, int]]  # split -> quality -> n
    excluded_counts: dict[str, int]       # reason -> records left out
    stratum_counts: dict[str, dict[str, dict[str, int]]]
    warnings: list[str]
    instructions_hash: str | None
    file_hashes: dict[str, str]           # task file -> SHA-256
    content_hash: str                     # hash over all task file hashes
    resurgo_version: str | None
    git_commit: str | None = None
```

As built, the sealed-split counter is not in the manifest, because the manifest is immutable. Each scoring of the sealed split appends a line to `exams/<exam_id>/usage/sealed_runs.jsonl` through `Exam.record_sealed_use`.

### 5.4 Configuration

Two config classes. A work spec describes the work and is written once per kind of work. A backtest config describes one run.

```yaml
# work_spec.yaml  ->  WorkSpecConfig
work_spec_id: claims_triage
description: Decide whether a claim is approved, denied or escalated.
instructions_path: policies/claims_procedure.md
records:
  path: data/claims_2025.csv
  fields:
    claim_id:        {role: id}
    decided_at:      {role: time}
    claim_text:      {role: input}
    amount:          {role: input}
    policy_type:     {role: stratum}
    adjuster:        {role: worker}
    decision:        {role: decision}
    appeal_result:   {role: outcome}
    appeal_date:     {role: outcome_time}
decision:
  type: choice                    # choice | json | text | sql
  choices: [approve, deny, escalate]
outcome:
  confirms_when:    {appeal_result: [none, upheld]}
  overturns_when:   {appeal_result: [overturned]}
  corrected_decision_field: null  # a column holding the corrected decision, if any
prompt:
  system_template: |
    You decide insurance claims. Follow this procedure:
    {instructions}
  user_template: |
    Claim: {claim_text}
    Amount: {amount}
human_cost:
  minutes_per_task: 12
  hourly_cost: 45
```

As built, a work spec has three more blocks, all optional (the working example is [configs/examples/backtest_claims/work_spec.yaml](configs/examples/backtest_claims/work_spec.yaml)):

```yaml
privacy:
  pseudonym_key_env: RESURGO_PSEUDONYM_KEY   # secret key for worker/case pseudonyms
  pseudonymize_record_ids: false
  redaction:
    enabled: true
    patterns: [email, credit_card, secret_key]   # also: phone, ip_address
    custom_patterns: {}
    drop_fields: []
exam:
  split: {train_share: 0.6, calibration_share: 0.1, open_share: 0.15, sealed_share: 0.15,
          min_tasks_per_stratum: 30}   # or train_until / calibration_until / open_until
  duplicate_inputs: drop                # or fail
  prompt_leak: fail                     # or drop, warn
workspace:
  workspace_dir: output/workspace       # project defaults to work_spec_id
```

Role, decision-type and policy names are written in lower case, as above. They are plain strings in the dataclasses, validated against the enums, because OmegaConf accepts only upper-case enum member names.

```yaml
# backtest.yaml  ->  BacktestConfig
workspace: {workspace_dir: output/workspace/claims, project: claims}
exam_id: claims_2025q4
split: open                       # open | sealed
candidates:
  - id: api-large
    inference_config_path: path/to/api_infer.yaml
  - id: open-small
    inference_config_path: path/to/small_infer.yaml
    samples_per_task: 5           # enables the risk-coverage curve
grader_config_path: grader.yaml
budget: {max_tasks: null, max_cost_usd: 50.0}
thresholds:
  min_agreement: 0.90
  min_validated_accuracy: 0.92
  max_gap_to_human_baseline: 0.02
  min_tasks_per_stratum: 30
seed: 17
```

A candidate points at an ordinary `InferenceConfig` file. Every engine and every existing inference recipe is therefore a candidate with no extra code.

### 5.5 Workspace layout

```text
<workspace_dir>/                         # default: output/workspace/<project>
  project.yaml
  records/<work_spec_id>/part-0001.jsonl
  records/<work_spec_id>/profile.json
  exams/<exam_id>/manifest.json
  exams/<exam_id>/tasks_train.jsonl, tasks_calibration.jsonl, tasks_open.jsonl, tasks_sealed.jsonl
  exams/<exam_id>/human_baseline.json
  runs/<run_id>/config_snapshot.yaml
  runs/<run_id>/attempts/<candidate_id>.jsonl
  runs/<run_id>/grades/<candidate_id>.jsonl
  runs/<run_id>/report.json, report.md
  review/<batch_id>/export.csv, adjudications.jsonl
  datasets/<dataset_id>/...              # phase 8
  environments/<environment_id>/...      # phase 7
```

`utils/workspace.py` owns this layout. No other module builds these paths.

### 5.6 CLI surface

One new command group, `resurgo backtest`, in a help panel named "Backtest". It is registered in `get_app()` only when `experimental_features_enabled()` is true.

| Command | Phase | Purpose |
|---|---|---|
| `resurgo backtest records import -c work_spec.yaml` | 1 | Read source files into work records |
| `resurgo backtest records profile` | 1 | Data-quality profile |
| `resurgo backtest exam build -c work_spec.yaml` | 2 | Build a frozen exam |
| `resurgo backtest exam show` | 2 | Print a manifest and sample tasks |
| `resurgo backtest run -c backtest.yaml` | 4 | Run candidates, resumable |
| `resurgo backtest report` | 5 | Score a run and write the report |
| `resurgo backtest compare` | 5 | Compare candidates or runs on one exam |
| `resurgo backtest review export, import` | 6 | Expert adjudication of disagreements |
| `resurgo backtest train-data` | 8 | Build training datasets from the train split |

### 5.7 Method standards the report must meet

A backtest is only worth what its method is worth. These are the practices the implementation must follow. Each one is tied to a step in section 6.

| Practice | What it prevents | Step |
|---|---|---|
| Point-in-time inputs | The candidate seeing information the worker did not have | P1.3, P2.6 |
| Time-based splits | Training and testing on the same period | P2.2 |
| Human baseline | Holding the AI to a standard the humans do not meet | P6.1 |
| Three reference standards | Treating a wrong human decision as truth | P2.4 |
| Confidence intervals | Reading noise as a difference | P5.2 |
| Minimum sample per stratum | Conclusions from a handful of cases | P5.3 |
| Open and sealed splits | Tuning a candidate to the exam | P2.3, P5.8 |
| Observability statement | Hiding which decisions have no known outcome | P1.6 |
| Fixed seeds and recorded versions | Results nobody can reproduce | P5.7 |
| Grader calibration | A grader that disagrees with experts | P3.6, P6.4 |

Related outside practice, for positioning only: regulated finance validates models independently before use and monitors them afterwards; the NIST AI Risk Management Framework, ISO/IEC 42001 and the EU AI Act each ask for measurement, records and human oversight of AI systems. These were not read while writing this guide. Confirm the specifics before quoting any of them.

## 6. Phases

Each phase lists its goal, dependencies, files added, existing files touched, ordered steps, tests and a completion check.

### Phase 0: Baseline and safety net

**Goal.** Start from a clean, committed, measured state.

**Steps.** Follow Phase 0 of [CONTINUAL_LEARNING_GUIDE.md](CONTINUAL_LEARNING_GUIDE.md), steps P0.1 to P0.9, without change. In short:

1. ✅ Create a branch; do not commit on `main`.
2. ✅ Classify the 540 uncommitted changes; 505 of them only remove the license header.
3. ✅ Restore `LICENSE`, `NOTICE`, `.license_header.txt` and the file headers. Resurgo is derived from an Apache 2.0 project and must keep its license text, copyright notices and attribution.
4. ✅ Fix the dangling references in [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/index.md](docs/index.md).
5. 🟡 Install the `ci_cpu` extra or record why parts of it cannot be installed.
6. ✅ Run pre-commit and the CI unit-test command; save the counts.
7. ✅ Commit on the branch.

**Completion check.** `git status` is clean and the baseline counts are written into the status table in section 7.

**As built (2026-11-25).**

- Before anything was changed, the whole uncommitted working tree was saved as the git ref `refs/backup/pre-phase0-worktree` and as `output/backups/pre-phase0-working-tree.patch`. Either one restores it exactly.
- The working tree had 540 changes, not all header-only. 516 files only removed a license header; in some of them the header was a third party's (HuggingFace, Bytedance, Jiayi Pan), which must be kept as well. All 516 were restored. `src/resurgo/datasets/sft/coalm.py` had a real docstring edit as well, so its header was restored by hand and the edit kept.
- The 20 real edits were kept and committed: logo assets, README header, dependabot assignees, Molmo recipe model names, the CoALM README, the Polaris script and one notebook.
- `CITATION.cff`, `CODE_OF_CONDUCT.md` and `SECURITY.md` stay deleted, as the working tree had them; nothing in the repository references them. Restore them from `refs/backup/pre-phase0-worktree^` if wanted.
- `CONTRIBUTING.md` now shows the header from `.license_header.txt`. The `development/agentic_synthesis_environments` toctree entry was removed; that page was never in any commit.
- Step 5: `vllm`, `llama-cpp-python` and `verl` were not installed (large native builds on macOS). Tests that need them skip.
- Step 6 found two failures that existed before any feature work, and both were fixed in their own commit: a long import line in `scripts/examples/batch_inference/bulk_infer.py`, and a pyright error in `src/resurgo/telemetry/manager.py` (now guarded; behavior unchanged). After the fix, `pre-commit run --all-files` passes.
- Run the unit tests with the `pytest` command, as CI does. `python -m pytest` from `tests/unit` puts that directory on `sys.path`, where the test package `mcp` hides the real `mcp` library, and the MCP tests then fail to import.
- P0.6 from the other guide (README claims) was done later, in the branding pass: the README no longer shows a PyPI badge, a Docker image, a test badge or inherited claims such as "Enterprise-Grade", and it says that Resurgo installs from source until it is on PyPI.

### Phase 1: Work records

**Goal.** Finished human work is imported into a typed, time-stamped, privacy-safe store, with a profile that says whether the data can support a backtest.

**Depends on.** Phase 0.

**Adds.**

- `src/resurgo/core/types/work_record.py`
- `src/resurgo/core/configs/work_spec_config.py`
- `src/resurgo/core/configs/params/work_spec_params.py`, `workspace_params.py`
- `src/resurgo/utils/workspace.py`
- `src/resurgo/traces/__init__.py`, `src/resurgo/traces/redaction.py`
- `src/resurgo/backtest/__init__.py` and `src/resurgo/backtest/records/`
- `src/resurgo/cli/backtest.py`
- `data/dataset_examples/work_records_example.csv` (synthetic)
- `docs/user_guides/backtest.md`

**Touches.**

- [src/resurgo/core/types/__init__.py](src/resurgo/core/types/__init__.py): export `WorkRecord`.
- [src/resurgo/core/configs/__init__.py](src/resurgo/core/configs/__init__.py): export `WorkSpecConfig`.
- [tests/unit/core/configs/test_parse_configs.py](tests/unit/core/configs/test_parse_configs.py): add `WorkSpecConfig` to both lists (R6).
- [src/resurgo/cli/main.py](src/resurgo/cli/main.py): register the `backtest` group behind the experimental flag.
- [docs/index.md](docs/index.md): toctree entry.

**Steps.**

1. ✅ **P1.1 Types.** Write `WorkRecord` and `RecordedToolCall` as in section 5.3, with `to_json` and `from_json`. Test round-trips and unknown-key preservation.

2. ✅ **P1.2 Work spec config.** `WorkSpecConfig` and its parameter groups as in section 5.4. `FieldMappingParams.role` is an enum: `id`, `time`, `input`, `decision`, `outcome`, `outcome_time`, `worker`, `case`, `stratum`, `ignore`. Validation in `__finalize_and_validate__` requires exactly one `id`, one `time` and one `decision` field, at least one `input` field, and a `decision.type` consistent with its other settings. It rejects a config in which a template mentions a field whose role is not `input`.

3. ✅ **P1.3 Point-in-time guard.** `point_in_time.py` holds the rules that implement R16:

   - Only fields with role `input` enter `WorkRecord.inputs`.
   - An input field may declare `available_at_field`, a column with the time that value became known. A value whose time is later than the decision time is dropped and counted.
   - A record whose decision time is missing or unparsable is rejected and counted.

   Every drop and rejection is reported by the importer. Nothing is silently discarded.

4. ✅ **P1.4 Pseudonymization and redaction.** Worker and case identifiers are replaced by a keyed hash (HMAC-SHA-256). The key comes from an environment variable and is never written to the workspace; the same key gives the same pseudonym, so records stay linkable across imports. Text inputs pass through the redactors in `traces/redaction.py` (build that module to step P1.5 of the other guide: a regular-expression redactor and a field-drop redactor).

5. ✅ **P1.5 Importer.** `importer.py` reads source rows with `DatasetReader` from [dataset_ingestion.py](src/resurgo/core/synthesis/dataset_ingestion.py) by constructing the `DatasetSource` it expects, applies the field mapping, the point-in-time guard and pseudonymization, and writes `WorkRecord` lines through `record_store.py`. Importing the same source twice does not duplicate records: `record_id` is the key.

6. ✅ **P1.6 Profile.** `profile.py` writes `profile.json` and prints a summary:

   - Record count and time range, with a count per month.
   - Missing-value rate per field.
   - Distribution of decisions.
   - Share of records with a known outcome, overall and per decision value. A decision value with almost no outcomes is flagged: its correctness cannot be observed, and the report must say so.
   - Number of cases handled more than once, which is the raw material for the human baseline.
   - Records per worker, as counts only.
   - Duplicate inputs with different decisions.

7. ✅ **P1.7 Workspace and CLI.** Build `utils/workspace.py` with the layout in section 5.5, including the refusal to place a workspace inside a git work tree unless the path is ignored. Add `resurgo backtest records import` and `records profile`, following [src/resurgo/cli/synth.py](src/resurgo/cli/synth.py) for delayed imports (R4).

**Tests.** `tests/unit/core/types/test_work_record.py`; `tests/unit/core/configs/test_work_spec_config.py` (each validation rule); `tests/unit/backtest/records/test_point_in_time.py`; `test_pseudonymize.py` (stable with one key, different with another, key absent from every output file); `test_importer.py` (re-import is idempotent; drops are counted); `test_profile.py`; `tests/unit/utils/test_workspace.py`; `tests/unit/cli/test_cli_backtest.py`.

**Completion check.** The synthetic example file imports, a second import adds nothing, and the profile reports the planted problems: one late-arriving input, one record without a decision time, one decision value with no outcomes.

**As built (2026-11-25).** Completion check passes: 36 rows read, 35 records written, a second import writes 0, and the profile reports all three planted problems (`tests/unit/backtest/records/test_profile.py` checks this on every run). Differences from the plan:

- **Lossless reading.** `DatasetReader` infers column types, which drops leading zeros from ids and turns `None`, `NA` and `null` into missing values. `backtest/records/sources.py` therefore reads CSV and TSV with every column as text (only an empty cell is missing) and JSON Lines and JSON with the standard library. Parquet, Excel and Hugging Face datasets still go through `DatasetReader`.
- **`WorkRecord.outcome`** is a dictionary of outcome field to value, or `None`, so a work spec can have several outcome fields (for example an appeal result and a corrected decision).
- **Config fields** for roles, decision types and policies are strings validated against the enums, so YAML can use lower-case names.
- **`privacy`** block in the work spec: the pseudonym key variable, optional record-id pseudonyms, and redaction settings. Redaction settings are in `core/configs/params/redaction_params.py` so the loop guide can reuse them.
- **`workspace`** block in the work spec; the project defaults to the work spec id.
- **Pseudonym key** is required only when the spec has a worker or case field, or record-id pseudonyms are on. Keys shorter than 16 characters are rejected.
- **Input availability.** An input with `available_at_field` is kept only when that time is known and at or before the decision time. A missing or unparsable availability time also drops the value, as the conservative choice; each drop is counted by reason.
- **Rows with no decision** are rejected and counted, like rows with no id or time.
- **Every import report** is appended to `records/<work_spec_id>/imports.jsonl`; the profile shows the last one.
- **Example files**: [configs/examples/backtest_claims/](configs/examples/backtest_claims/) (work spec, procedure) and [data/dataset_examples/work_records_example.csv](data/dataset_examples/work_records_example.csv) (36 synthetic rows, including one e-mail address that redaction removes).

### Phase 2: Exam builder

**Goal.** Work records become a frozen exam: tasks with prompts and references, split by time, with a manifest that makes the exam reproducible.

**Depends on.** Phase 1.

**Adds.** `src/resurgo/core/types/exam.py`; `src/resurgo/backtest/exams/`; `SplitParams` in `backtest_params.py`.

**Touches.** `core/types/__init__.py`; `cli/backtest.py` (`exam build`, `exam show`).

**Steps.**

1. ✅ **P2.1 Prompt renderer.** `prompt_renderer.py` turns a `WorkRecord` into a `Conversation`: a system message from `system_template` with the instructions file inlined, and a user message from `user_template`. Templates are filled only from `WorkRecord.inputs`. Read the instructions file with `DocumentReader` so PDF and DOCX procedures work. The renderer raises if a template names a key that is not an input.

2. ✅ **P2.2 Time-based splits.** `splitter.py` orders records by decision time and cuts them into four consecutive periods: `train` (oldest), `calibration`, `open`, `sealed` (newest). Default shares are 60, 10, 15 and 15 percent, configurable by share or by date. All records of one `case_id` go into the split of that case's earliest record, so one case never straddles two splits.

3. 🟡 **P2.3 Open and sealed.** The `open` split gives item-level results and is used while iterating. The `sealed` split gives aggregate results only, and every scoring of it increments `sealed_run_count` in the manifest. The final verdict in a report comes from the sealed split.

4. ✅ **P2.4 References.** For each record, set `reference` and `reference_quality` from the work spec's outcome rules:

   - Outcome confirms the decision: reference is the human decision, quality `validated`.
   - Outcome overturns it and a corrected decision is recorded: reference is the corrected decision, quality `corrected`.
   - Outcome overturns it with no corrected decision recorded: the task is kept out of accuracy metrics and counted.
   - No outcome: reference is the human decision, quality `unvalidated`.

   `human_decision` is always stored, so agreement with the humans can be computed separately from correctness.

5. ✅ **P2.5 Leakage checks.** The builder fails if a normalized input hash appears in both the training split and either exam split. It reports near-duplicates as a warning. It writes the list of training record ids so R18 can be enforced later.

6. ✅ **P2.6 Prompt safety check.** After rendering, the builder scans every prompt for the record's decision and outcome values where those values are distinctive strings of eight characters or more, and fails on a hit. This catches a decision copied into a free-text input field, which the field roles cannot see.

7. ✅ **P2.7 Manifest and freeze.** Write `manifest.json` as in section 5.3 with a content hash over the task files. Mark the directory read-only. A later build with the same id fails; a changed work spec produces a new exam id with `parent_exam_id` set (R17).

8. ✅ **P2.8 Sample-size report.** Print task counts per split and per stratum, and warn for each stratum below `min_tasks_per_stratum`.

**Tests.** `tests/unit/backtest/exams/test_prompt_renderer.py`; `test_splitter.py` (order, case grouping, no overlap); `test_builder.py` (each reference rule; leakage failure; frozen exam cannot be rebuilt); a sentinel test for R16 that plants unique marker strings in every non-input field of a fixture and asserts none appears in any rendered prompt.

**Completion check.** An exam builds from the example records, its manifest hash is identical on a second machine or a clean checkout, and the sentinel test passes.

**As built (2026-11-25).** Completion check passes: the example exam builds with 21 train, 4 calibration, 5 open and 5 sealed tasks, two builds of the same records give the same content hash, and the sentinel test (`tests/unit/backtest/exams/test_no_leak_sentinel.py`) passes. Differences from the plan:

- **P2.3 is partial.** The sealed split's use is logged by `Exam.record_sealed_use`, and `resurgo backtest exam show` refuses to print sealed tasks without `--allow-sealed`. Logging each scoring and limiting sealed results to aggregates belong to the report, phase 5.
- **Sealed-use counter.** It lives in `exams/<exam_id>/usage/sealed_runs.jsonl`, not in the manifest, because the manifest is immutable.
- **New reference quality `overturned`.** An overturned decision without a recorded correction keeps its task, with no reference. It counts toward agreement with the human team and is left out of accuracy. The plan dropped such records instead.
- **Duplicates of training inputs** are dropped from the scored splits by default (`exam.duplicate_inputs: drop`); `fail` stops the build, as the plan had it. Real work often contains identical requests, so failing by default would block most builds.
- **Prompt-leak scan** (P2.6) has a policy, `exam.prompt_leak`: `fail` (default), `drop` or `warn`. It skips choice labels and outcome-rule values, since those are shared labels, not answers, and it ignores the instructions text.
- **Task ids** equal record ids, so the content hash does not depend on the exam id.
- **Atomic write.** The exam is written to a staging directory and renamed into place; task files and the manifest are read-only, and `load_exam` checks every file hash.
- **Parent exam.** It is set explicitly with `--parent-exam-id`, or defaults to the newest exam of the same work spec.
- **Splits** without calibration are allowed (`calibration_share: 0`). Splits by date take three ISO 8601 cut-off times.

### Phase 3: Graders and decision parsing

**Goal.** A candidate's raw text becomes a decision, and one interface scores it against the reference for every decision type.

**Depends on.** Phase 2.

**Adds.** `src/resurgo/core/types/grade.py`; `src/resurgo/core/configs/params/grader_params.py`; `src/resurgo/core/configs/grader_config.py`; `src/resurgo/graders/`; `src/resurgo/builders/graders.py`; `src/resurgo/backtest/scoring/decision_parsing.py`.

**Touches.** [registry.py](src/resurgo/core/registry/registry.py): append `GRADER` and add `register_grader`. `core/configs/__init__.py`. `test_parse_configs.py`: add `GraderConfig`.

**Steps.**

1. ✅ **P3.1 Types.** `GradeInput` and `GradeResult` as in phase 3 of the other guide, with one change: `GradeInput` carries a `Conversation` and a `reference` directly, so it serves both traces and exam attempts. `GradeResult.score` is always in `[0, 1]`, and `failed=True` marks a grader failure as distinct from a score of zero.

2. ✅ **P3.2 Decision parsing.** `decision_parsing.py` extracts a decision from the last assistant message according to `decision.type`: an exact choice, a JSON object validated with `jsonschema` against the work spec's schema, free text, or a fenced SQL block. A response that cannot be parsed yields a decision of `None` and a parse-failure flag. Parse failures count against the candidate and are reported separately.

3. 🟡 **P3.3 Constrained output.** For `choice` and `json` decisions, the runner in phase 4 sets `GuidedDecodingParams` on the candidate's generation parameters, so engines that support it return valid output by construction. Parsing still runs, because not every engine honors the constraint.

4. ✅ **P3.4 Graders.** Build these, each registered under `GRADER`:

   - `exact_match`: normalized equality, for `choice` decisions.
   - `field_match`: per-field comparison for `json` decisions, with numeric tolerance and optional per-field weights; the score is the weighted share of matching fields.
   - `reward_function`: wraps a registered `REWARD_FUNCTION`. With `sql_execution_match` this grades `sql` decisions by running both queries.
   - `judge`: wraps `SimpleJudge`, `RubricJudge` or `RuleBasedJudge` from an existing `JudgeConfig`, for `text` decisions. Build the trajectory rendering from step P3.3 of the other guide here.
   - `composite`: a weighted sum of other graders.

5. ✅ **P3.5 Pass rule.** Each grader config has a `pass_threshold`. Agreement and accuracy metrics count passes, so a partial-credit grader still yields a clear rate.

6. ✅ **P3.6 Calibration hook.** A function that compares a grader's pass decisions with expert adjudications and returns accuracy and Cohen's kappa. It has no data until phase 6; build and test it now with fixtures.

**Tests.** `tests/unit/backtest/scoring/test_decision_parsing.py` (each type; malformed output); `tests/unit/graders/test_exact_match_grader.py`, `test_field_match_grader.py`, `test_reward_function_grader.py`, `test_judge_grader.py` (stub judge), `test_composite_grader.py`, `test_calibration.py`.

**Completion check.** One `GraderConfig` grades a `choice` exam with `exact_match`, and a second grades SQL answers with `sql_execution_match` through `reward_function`.

**As built (2026-11-25).** Completion check passes in `tests/unit/backtest/scoring/test_grading_end_to_end.py`, which grades the example exam with [configs/examples/backtest_claims/grader.yaml](configs/examples/backtest_claims/grader.yaml) and SQL answers against a real SQLite database. Differences from the plan:

- **P3.3 is partial.** `guided_decoding_for(decision)` returns the constraint for `choice` and `json` decisions. The runner in phase 4 must apply it to the candidate's generation settings.
- **`GradeInput.item_id`** names the graded item, an exam task or a trace. The loop guide called it `trace_id`; use `item_id` there too. `GradeInput` also has `response` (raw text, for reward functions) and `parse_failed`.
- **Composite failures.** By default a composite grader fails an item when any component fails on it (`on_component_failure: fail`), so a broken judge never moves scores silently. `ignore` renormalizes over the components that worked. The verl `combined_reward` instead counts a failed component as contributing nothing; that suits training but hides outages in a backtest.
- **Default pass thresholds**: 1.0 for `exact_match`, `field_match` and `reward_function`; 0.5 for `judge` and `composite`.
- **Judge placeholders** are filled by name (`request`, `response`, `reference`, `conversation` and synonyms) or through `kwargs.input_fields`. Rule-based judges run offline; the tests use the repository's `regex_match_phone` judge config.
- **Grader types are registered** under the new `RegistryType.GRADER`, appended at the end of the enum. `build_grader` in `src/resurgo/builders/graders.py` builds them from config.
- **`GraderConfig`** wraps one `grader:` block and is listed in the config parse test (R6).

### Phase 4: Candidates and the runner

**Goal.** Any model reachable through a Resurgo inference engine takes the exam, within a cost limit, and the run survives interruption.

**Depends on.** Phases 2 and 3.

**Adds.** `src/resurgo/core/types/trace.py`; `src/resurgo/core/configs/backtest_config.py`; `CandidateParams` and `BudgetParams` in `backtest_params.py`; `src/resurgo/backtest/running/`.

**Touches.** `core/types/__init__.py`; `core/configs/__init__.py`; `test_parse_configs.py` (add `BacktestConfig`); `cli/backtest.py` (`run`); [src/resurgo/__init__.py](src/resurgo/__init__.py) (lazy `backtest` function).

**Steps.**

1. ⬜ **P4.1 Trace type.** Build `Trace`, `TraceModelInfo` and `TraceUsage` from section 4.3 of the other guide. An attempt is a `Trace` with `source="eval"` and `metadata` holding `task_id`, `candidate_id`, `sample_index` and `run_id`.

2. ⬜ **P4.2 Candidate.** `candidate.py` loads the `InferenceConfig` named by `inference_config_path`, applies the candidate's overrides (system prompt, temperature, `samples_per_task`), and builds the engine with `build_inference_engine`. It checks `supports_native_tool_calling` and refuses an exam with tools for an engine that cannot call them.

3. ⬜ **P4.3 Recorded candidates.** A second candidate kind, `recorded`, reads answers from a JSONL file of `task_id` and response text. This lets an agent built outside Resurgo take the exam without any integration: export the prompts, run the agent, import the answers.

4. ⬜ **P4.4 Budget.** `budget.py` estimates cost before the run from prompt token counts, an expected completion length, and a price table in the config (`price_per_million_input_tokens`, `price_per_million_output_tokens` per candidate). The runner prints the estimate, stops if it exceeds `max_cost_usd`, and tracks actual cost from `conversation.metadata["usage"]` during the run. A candidate with no usage data reports cost as unknown, not as zero.

5. ⬜ **P4.5 Runner for tasks without tools.** For each candidate, pass the task prompts to the engine's `infer` in batches. The engine already handles concurrency, retries and rate limits. After each batch, append attempts to `runs/<run_id>/attempts/<candidate_id>.jsonl`. On restart, tasks that already have an attempt for that candidate and sample index are skipped.

6. ⬜ **P4.6 Samples.** With `samples_per_task` above one, the runner asks for that many answers per task at the configured temperature. The spread of answers is the confidence signal used in phase 5.

7. ⬜ **P4.7 Config snapshot.** At the start of a run, write the resolved `BacktestConfig`, every candidate's resolved `InferenceConfig`, the grader config and the exam's content hash to `config_snapshot.yaml`. API keys are never written; `RemoteParams.api_key` is blanked in the snapshot.

8. ⬜ **P4.8 Training-data guard.** If a candidate declares `trained_on_exam_id` or a list of training record ids, the runner compares them with the exam split it is about to run and refuses on overlap (R18).

**Tests.** `tests/unit/backtest/running/test_candidate.py`; `test_budget.py`; `test_runner.py` with a fake engine (resume after interruption, sample indexing, cost limit, snapshot contains no key, overlap refusal).

**Completion check.** A run against the example exam with a fake engine is interrupted halfway and resumed, and the attempt file ends with exactly one attempt per task and sample.

### Phase 5: Scoring and the report

**Goal.** One document answers the question the buyer asks: can this AI do this work, how do we know, and what does it cost.

**Depends on.** Phase 4.

**Adds.** `src/resurgo/core/types/backtest_report.py`; `src/resurgo/gates/__init__.py`, `src/resurgo/gates/statistics.py`; `src/resurgo/backtest/scoring/metrics.py`, `risk_coverage.py`, `failure_analysis.py`; `src/resurgo/backtest/report/`; `ThresholdParams`.

**Touches.** `cli/backtest.py` (`report`, `compare`).

**Steps.**

1. ⬜ **P5.1 Core metrics.** For each candidate, on the chosen split:

   - **Agreement with humans**: share of tasks where the candidate's decision passes the grader against `human_decision`.
   - **Validated accuracy**: the same against `reference`, over tasks whose quality is `validated`, `corrected` or `adjudicated`.
   - **Parse-failure rate** and **grader-failure rate**.
   - **Cost per task** and **latency** at the median and the 95th percentile, where data exists.

2. ⬜ **P5.2 Uncertainty.** `gates/statistics.py` provides a bootstrap over tasks with a fixed seed, resampling whole cases when tasks share a `case_id`, and a paired bootstrap for the difference between two candidates on the same tasks. Every rate in the report carries a 95 percent interval and its sample size.

3. ⬜ **P5.3 Strata.** The same metrics per stratum value. A stratum with fewer tasks than `min_tasks_per_stratum` is listed with its count and no rate.

4. ⬜ **P5.4 Risk and coverage.** With several samples per task, confidence is the share of samples that agree with the most common answer. Sort tasks by confidence and compute, for each threshold, the share of tasks above it (coverage) and the error rate among them. The report states the largest coverage at which the error rate stays under the company's limit: "the candidate can decide 62 percent of cases alone at an error rate under 2 percent; the rest go to people." Choose the threshold on the `calibration` split and report its effect on the exam split.

5. ⬜ **P5.5 Failure analysis.** Group failed tasks by stratum and by confusion pair (reference value against candidate value). For `text` decisions, optionally ask a judge to name the failure category. List the largest groups with counts and, when `include_examples` is on, a few redacted examples each.

6. ⬜ **P5.6 Economics.** From `human_cost` in the work spec and the candidate's cost per task: cost per task for each, and the saving at the coverage found in P5.4. State the inputs beside the result so the reader can check the arithmetic.

7. ⬜ **P5.7 Reproducibility block.** The report records the exam id and content hash, the split, each candidate's config hash, grader ids and versions, the seed, the Resurgo version, the git commit from [git_utils.py](src/resurgo/utils/git_utils.py), and start and end times.

8. ⬜ **P5.8 Verdict.** Compare the sealed-split results with `ThresholdParams` and give one of four verdicts per candidate: `ready`, `ready_with_routing` (meets the error limit only at partial coverage), `not_ready`, or `inconclusive` (too few tasks, or too many grader failures). Each verdict lists the rules that produced it. An open-split report is labeled as iteration results and gives no verdict.

9. ⬜ **P5.9 Writers.** `BacktestReport` is written as JSON and as Markdown. The Markdown report has a fixed order: verdict, headline table, comparison with the human baseline, risk and coverage, strata, failure analysis, economics, data limitations, reproducibility.

10. ⬜ **P5.10 Data limitations section.** Generated from the profile and the manifest: the share of tasks with no known outcome, decision values whose outcomes are never observed, the time range, the number of times the sealed split has been scored, and any stratum too small to report.

11. ⬜ **P5.11 Evaluation hook (optional).** Register an evaluation function named `backtest` with `register_evaluation_function`, taking `backtest_config_path` from `eval_kwargs`, so a run can also be started from `resurgo evaluate`.

**Tests.** `tests/unit/gates/test_statistics.py` (intervals on known distributions; case-level resampling; paired difference); `tests/unit/backtest/scoring/test_metrics.py`; `test_risk_coverage.py`; `test_failure_analysis.py`; `tests/unit/backtest/report/test_builder.py` (each verdict rule); a snapshot test of the Markdown report on a fixed fixture.

**Completion check.** The same run scored twice gives byte-identical JSON. The Markdown report for the example exam can be read top to bottom by someone who has not seen this guide.

### Phase 6: Human baseline and adjudication

**Goal.** The report compares the candidate with what people actually achieve, and disagreements between candidate and humans are settled by experts rather than assumed to be AI errors.

**Depends on.** Phase 5.

**Adds.** `src/resurgo/backtest/exams/human_baseline.py`; `src/resurgo/backtest/review/`.

**Touches.** `cli/backtest.py` (`review export`, `review import`); the report builder.

**Steps.**

1. ⬜ **P6.1 Human consistency.** For cases handled more than once, by a second worker or in a quality review, compute the agreement between the human decisions with the same grader used for candidates, plus Cohen's kappa for `choice` decisions. This is the ceiling: a candidate that agrees with one human more often than humans agree with each other has reached the limit of what agreement can measure.

2. ⬜ **P6.2 Human accuracy.** The share of human decisions with a known outcome that the outcome confirmed. Report it beside the candidate's validated accuracy on the same tasks.

3. ⬜ **P6.3 Review export.** Select a random sample of tasks where the candidate and the human decision differ, stratified by confusion pair, and write a file with the inputs, both decisions in random order without labels, and empty columns for the expert's choice and comment. Hiding which answer came from the AI keeps the review unbiased.

4. ⬜ **P6.4 Review import.** Read the completed file. Each adjudicated task gets quality `adjudicated` in a new exam that names its parent (R17). Recompute validated accuracy with the adjudications, and run the grader calibration from P3.6 against them.

5. ⬜ **P6.5 Report section.** Add: human consistency, human accuracy, the share of sampled disagreements in which the expert sided with the candidate, and an estimate of true accuracy with its interval based on that sample.

**Tests.** `tests/unit/backtest/exams/test_human_baseline.py`; `tests/unit/backtest/review/test_exporter.py` (blinding, stratification, reproducible sample with a seed); `test_importer.py` (child exam created, parent unchanged).

**Completion check.** On the example data, with repeat-handled cases planted, the report shows human consistency, and a completed review file changes the accuracy estimate and creates a child exam.

### Phase 7: Tasks with tools

**Goal.** Work that needed lookups can be backtested: the candidate calls the same tools the worker used and receives the recorded results.

**Depends on.** Phases 4 and 5.

**Adds.** `src/resurgo/environments/replay_environment.py`; `src/resurgo/agents/__init__.py`, `src/resurgo/agents/agent_runner.py`; an environment builder inside `src/resurgo/backtest/exams/builder.py`.

**Touches.** [src/resurgo/environments/__init__.py](src/resurgo/environments/__init__.py) (import and export the new type); the runner.

**Steps.**

1. ⬜ **P7.1 Replay environment.** Build it to steps P5.1 and P5.2 of the other guide: registered as `replay`, keyed by tool name and canonical arguments using the same canonicalization as `ToolLookupEntry.input_key` in [lookup_environment.py](src/resurgo/environments/lookup_environment.py). For backtesting the miss policy is `error`: a lookup the worker never made returns a tool error the model can read, and the miss is counted.

2. ⬜ **P7.2 Per-task tables.** Each task carries only its own record's tool calls. A candidate must not be able to read another case's lookups. The exam builder writes one lookup table per task and the runner passes it as per-sample `env_kwargs` through `ToolRouter.for_sample`.

3. ⬜ **P7.3 Database work.** Where the work is querying a database, the task uses the existing `database` environment with a read-only connection, as the NL2SQL example does. The database must reflect the time of the decision. If only today's database exists, the report's data limitations section says that results were computed against current data.

4. ⬜ **P7.4 Agent runner.** Build `AgentRunner` to step P7.1 of the other guide: an engine, a router and a turn limit; it returns a `Trace`. The backtest runner uses it for tasks with an `environment_id`, one task at a time with a bounded worker pool.

5. ⬜ **P7.5 Tool metrics.** Report tool calls per task, the miss rate, and the share of tasks in which the candidate made no lookup the worker made. A high miss rate means the candidate wanted information the recording does not hold, and the result for those tasks is a lower bound.

**Tests.** `tests/unit/environments/test_replay_environment.py`; `tests/unit/agents/test_agent_runner.py` with a scripted engine (stops on final answer, stops at turn limit, tool error is returned to the model); a runner test that one task cannot see another task's table.

**Completion check.** A tool exam built from fixture records runs end to end with a scripted engine, and the isolation test passes.

### Phase 8: Train-to-pass

**Goal.** When no candidate meets the bar, the older records train one, and the same exam shows whether it worked.

**Depends on.** Phases 5 and 6. Phase 7 for tool work.

**Prerequisite (added 2026-11-27).** `trl` is held below 1.7 (`pyproject.toml` and the ignore rule in [.github/dependabot.yml](.github/dependabot.yml)). `trl` 1.7 and later removed `DPOTrainer._tokenize`, which [trl_dpo_trainer.py](src/resurgo/core/trainers/trl_dpo_trainer.py) overrides for tool-call data. The FSDP reference-precompute override is verified only for `trl<1.7`. To use a newer `trl` for the preference data of P8.2:

1. Port both overrides to the new `trl` internals.
2. Get `tests/unit/core/trainers/test_trl_dpo_trainer.py` passing with the new version; on `trl` 1.14 seven of its tests fail.
3. Run one DPO training job with FSDP on a GPU.
4. Raise the bound in `pyproject.toml` and remove the Dependabot ignore rule.

Dependabot PR #5 proposed this bump and was closed for this reason.

**Adds.** `src/resurgo/backtest/training/dataset_builders.py`; an example training config under `configs/examples/backtest_nl2sql/`.

**Touches.** `cli/backtest.py` (`train-data`).

**Steps.**

1. ⬜ **P8.1 Supervised data.** From the `train` split, write `Conversation` JSONL for the `text_sft` dataset: the task prompt followed by the reference decision as the assistant message. Use only tasks with quality `validated`, `corrected` or `adjudicated` by default; add `unvalidated` tasks only by explicit option. This trains on what turned out to be right, not on everything people did.

2. ⬜ **P8.2 Preference data.** Each `corrected` task gives a pair: the overturned human decision is `rejected`, the corrected decision is `chosen`. Write rows for `text_dpo_jsonl`, which expects `prompt`, `chosen` and `rejected` already rendered through the chat template; render once with `build_tokenizer`.

3. ⬜ **P8.3 Reinforcement data.** Where a verifiable reward exists, write rows in the form `VerlGrpoTrainer` reads, with `metadata.agent_name`, `ground_truth` and `tools_kwargs`, as [build_spider_tool_agent.py](scripts/datasets/build_spider_tool_agent.py) does for Spider.

4. ⬜ **P8.4 Manifest.** Every dataset directory records the exam id, the split, the record ids and a content hash. This is the list that R18 checks.

5. ⬜ **P8.5 Train.** Training uses `resurgo train` with an existing recipe and the new dataset path. No trainer changes. Start with LoRA on a small model.

6. ⬜ **P8.6 Re-test.** The trained model becomes a candidate whose config declares `trained_on_exam_id`. Run it on the `open` split while iterating and on the `sealed` split once. `resurgo backtest compare` shows the paired difference from the base model with its interval.

**Tests.** `tests/unit/backtest/training/test_dataset_builders.py`: each output loads through the real dataset class (`TextSftJsonLinesDataset`, `TextDpoJsonlinesDataset`); the default filter excludes unvalidated tasks; the manifest lists every record id used.

**Completion check.** A model trained on the train split of the demo exam is compared with its base model on the open split, and the report states the difference with an interval. The runner refuses to run that model on the train split.

### Phase 9: Demonstrations and documentation

**Goal.** A newcomer runs a full backtest from the repository in under an hour.

**Depends on.** Phases 1 to 5 for the first demonstration; phases 7 and 8 for the second.

**Adds.** `configs/examples/backtest_claims/` and `configs/examples/backtest_nl2sql/`, each with `work_spec.yaml`, `backtest.yaml`, `grader.yaml` and a README; `scripts/examples/backtest/make_synthetic_claims.py`; `notebooks/Resurgo - Backtesting.ipynb`; the full `docs/user_guides/backtest.md`.

**Steps.**

1. ⬜ **P9.1 Synthetic decision work.** A script generates a few thousand synthetic claims with a written procedure, decisions from simulated workers with a known error rate, repeat-handled cases, and outcomes that overturn some decisions. Because the true answer is known, this data set proves the pipeline: the report's accuracy estimate should fall close to the planted truth. Label everything as synthetic.

2. ⬜ **P9.2 Analyst queries.** Treat Spider's development questions and reference queries as historical analyst work: the question is the input, the reference query is the decision, and execution against the database is the grader. State in the README that Spider is public and models may have seen it, so the numbers demonstrate the tool and say nothing about a real company. Check the data set's license before redistributing any of it.

3. ⬜ **P9.3 Walkthrough.** The README for each example gives the exact commands from import to report and shows an excerpt of the expected report.

4. ⬜ **P9.4 End-to-end test.** A test marked `e2e` runs the synthetic claims example with a fake engine that answers from a fixed rule, and checks the headline numbers against the planted truth within the interval.

**Completion check.** On a clean checkout with the experimental flag set, the claims example runs to a report using only the commands in its README.

### Phase 10: Forward test

**Goal.** After a candidate passes on past work, it runs beside the human team on new work, and the same report is produced continuously.

**Depends on.** Phase 5. This is where the continual-learning guide joins.

**Steps.**

1. ⬜ **P10.1 Incremental import.** `records import --since` adds new records. The profile compares the new period with the exam period and flags drift in the decision distribution and the strata.

2. ⬜ **P10.2 Rolling exam.** Build an exam from each new period. The candidate answers every task; the human decision already exists. No change to the runner or the report.

3. ⬜ **P10.3 Trend report.** A report across periods: agreement and validated accuracy over time for the candidate and for the humans.

4. ⬜ **P10.4 Live capture.** When the candidate starts answering live requests in shadow, record them with the trace recorder from phase 1 of the other guide, and join each trace with the human decision when it arrives.

5. ⬜ **P10.5 Stop rule.** Thresholds for the forward test. Falling below one produces a `not_ready` verdict for the period and a notice in the report.

**Completion check.** Three consecutive periods of the synthetic data produce a trend report, and a planted drop in quality in the third period triggers the stop rule.

### Phase 11: Certification and platform

**Goal.** Make results from one company's exam mean something to a third party. These are later parts; section 9 says where each attaches.

**Steps, in suggested order.**

1. ⬜ **P11.1 Signed reports.** Hash the report together with the exam manifest and config snapshot, and sign the hash, so a report can be shown to be unaltered.
2. ⬜ **P11.2 Blind evaluation of outside agents.** A vendor supplies an endpoint. The exam stays inside the company; the runner calls the endpoint and the vendor sees prompts but never references or results beyond the aggregate.
3. ⬜ **P11.3 Exam templates.** Reusable work specs and grader configs for common kinds of work, so a new company starts from a template.
4. ⬜ **P11.4 Connectors.** Direct import from the systems where work records live, each as one module under `backtest/records/`.
5. ⬜ **P11.5 Service and dashboard.** An HTTP service over the workspace and a web view of reports and review queues. [resurgo_style.md](resurgo_style.md) holds a design reference.
6. ⬜ **P11.6 Interactive work.** Simulated environments for multi-step work, built on the `simulated` environment and validated against recordings.

## 7. Milestones

Build the thinnest path to a first report, then make the numbers trustworthy, then widen.

| Milestone | Steps | What it proves | Status |
|---|---|---|---|
| M0 Clean baseline | Phase 0 | The starting state is known | ✅ |
| M1 First report | P1.1 to P1.3, P1.5, P1.7, P2.1, P2.2, P2.4, P2.7, P3.1, P3.2, P3.4 (`exact_match` only), P4.1, P4.2, P4.5, P4.7, P5.1, P5.2, P5.9 | Records in, a scored comparison out, for `choice` decisions | 🟡 Phases 1 to 3 done; P4.1, P4.2, P4.5, P4.7, P5.1, P5.2 and P5.9 remain |
| M2 Numbers you can defend | Rest of phases 1 to 5, all of phase 6 | Look-ahead guards, sealed split, human baseline, adjudication, verdict | 🟡 Phases 1 to 3 parts done |
| M3 Public demonstration | P9.1, P9.3, P9.4 | Anyone can reproduce a report | ⬜ |
| M4 Tools and queries | Phase 7, P9.2 | Work that needs lookups, and the SQL example | ⬜ |
| M5 Train-to-pass | Phase 8 | A trained model measurably beats its base on the same exam | ⬜ |
| M6 Forward test | Phase 10 | Results hold on new work | ⬜ |

Status table. Update it at the end of every step.

Each branch is stacked on the one before it, so `tanzil/backtest-phase3-graders` holds all of phases 0 to 3. Nothing has been pushed; publishing needs the developer's approval (R2).

| Phase | Status | Branch | Unit tests (pass / fail / skip) | Notes |
|---|---|---|---|---|
| 0 | ✅ Done 2026-11-25 | `tanzil/backtest-phase0-baseline` | 5470 / 0 / 127 (full CI suite, baseline) | License files and 516 headers restored; two pre-existing pre-commit failures fixed; `vllm`, `llama-cpp-python`, `verl` not installed |
| 1 | ✅ Done 2026-11-25 | `tanzil/backtest-phase1-work-records` | 169 new tests; CLI, registry, config-parse and MCP guards pass | Completion check passes on the example data |
| 2 | ✅ Done 2026-11-25 (P2.3 partial) | `tanzil/backtest-phase2-exam-builder` | 2114 / 0 / 0 across all suites the phase touches | Sealed-use logging in place; aggregate-only sealed results come with phase 5 |
| 3 | ✅ Done 2026-11-25 (P3.3 partial) | `tanzil/backtest-phase3-graders` | 5802 / 0 / 127 (full CI suite) | 332 tests more than baseline, none failing; `pre-commit run --all-files` passes; docs build has the same 2 warnings as baseline |
| 4 | Not started | | | |
| 5 | Not started | | | |
| 6 | Not started | | | |
| 7 | Not started | | | |
| 8 | Not started | | | |
| 9 | Not started | | | |
| 10 | Not started | | | |
| 11 | Not started | | | |

## 8. How to work one step

1. Read the files the step names and the existing module it tells you to follow.
2. Create a branch from the last completed step (R1).
3. Write the tests first, from the "Tests" line of the phase.
4. Implement. Keep the change to the files the phase lists.
5. Run the checks in this order:

   ```shell
   pytest tests/unit/<package> -q
   pytest tests/unit/cli/test_cli_speed_regression.py tests/unit/cli/test_cli_main.py -q
   pytest tests/unit/core/configs/test_parse_configs.py tests/unit/core/test_registry.py -q
   pre-commit run --all-files
   cd tests/unit && pytest -s -m "not e2e and not e2e_eternal and not single_gpu and not multi_gpu" --timeout=300
   ```

   Two things learned while building phases 0 to 3:

   - Use the `pytest` command, never `python -m pytest`, from `tests/unit`. The module form puts `tests/unit` on `sys.path`, where the test package `mcp` hides the real `mcp` library and the MCP tests fail to import.
   - To lint only what a step changed, stage it and run `git diff --cached --name-only -z | xargs -0 pre-commit run --files`. In zsh, passing an unquoted `$FILES` variable sends one argument, and pre-commit silently checks nothing.

6. Compare the full-suite counts with the baseline. A test that passed at baseline and fails now is a regression.
7. Confirm that `resurgo --help` without `RESURGO_ENABLE_EXPERIMENTAL_FEATURES` matches the baseline output.
8. Update the docs page and the status table.
9. Commit locally. Do not push or open a pull request without explicit approval (R2).

Checklist for a finished step:

- [ ] Only additive changes to existing files (R3)
- [ ] No module-level heavy import in `cli/backtest.py` (R4)
- [ ] New config class exported and added to both lists in `test_parse_configs.py` (R6)
- [ ] New registry members appended (R8)
- [ ] No new dependency (R9)
- [ ] Tests in the mirrored path, no network, no GPU (R11)
- [ ] No real records in the commit (R12)
- [ ] The word "job" does not name a work definition anywhere (R15)
- [ ] The sentinel test for prompts still passes (R16)
- [ ] Full unit suite counts match or exceed the baseline

## 9. Future parts and their extension points

| Future part | Attaches at | What it implements |
|---|---|---|
| New record source | `backtest/records/` | One function that yields source rows |
| New decision type | `decision.type` and `decision_parsing.py` | One parser and a matching grader |
| New grader | `GRADER` registry type | `BaseGrader` |
| New candidate kind | `CandidateParams.kind` and `running/candidate.py` | One adapter that returns attempts |
| New report format | `backtest/report/` | One writer over `BacktestReport` |
| New confidence signal | `scoring/risk_coverage.py` | One function from attempts to a score |
| Interactive work | `ENVIRONMENT` registry type and `AgentRunner` | A simulated environment validated against recordings |
| Continual learning | The other guide, joined at phase 10 | Capture, model registry, serving, loop |
| Certification | A new `certification/` package reading reports and manifests | Signing and blind evaluation |
| Service and dashboard | A new `server/` package over the workspace | No change to backtest code |

Two rules keep these honest. Stage code reads and writes through `utils/workspace.py` and the typed models, never through ad hoc paths. And every stored type carries `schema_version`, with a reader for every version ever written.

## 10. Risks and open decisions

### 10.1 Decisions to make

**D1. First kind of work.** Phase 9 demonstrates with synthetic claims and with SQL. The first real customer's work should have a clear decision, a recorded outcome for most decisions, and a written procedure. Choose it from the customers available, not from this list.

**D2. Where adjudication happens.** Phase 6 uses a file that experts fill in. A terminal or web review screen is faster for them. Build it once two real reviews have shown what experts need.

**D3. Product name.** "Backtest" is the working name for the command and the package. Decide the public name before the first release.

**D4. Repository and license.** Decided. Phase 0 restored the license files, and every repository URL in the README, docs, notebooks, configs and code now points at `tanzil7890/resurgo-main`. Code comments that linked to numbered upstream issues now state the reason instead. Still open: publishing the package on PyPI as `resurgo`, which the job configs, `install.sh` and the `Dockerfile` assume.

### 10.2 Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Records lack what the worker knew | The candidate looks worse than it would be with full context, or the task is impossible | Profile missing fields (P1.6); report tool misses (P7.5); list it in data limitations (P5.10) |
| Human decisions are inconsistent | Agreement has a low ceiling and understates a good candidate | Human baseline (P6.1); adjudication (P6.3, P6.4) |
| Outcomes exist only for some decisions | Accuracy is measured on a biased subset | Observability figures in the profile (P1.6) and the report (P5.10); never extrapolate silently |
| Information from after the decision leaks into prompts | Results are inflated and worthless | Field roles and time guard (P1.3); prompt scan (P2.6); sentinel test (R16) |
| The candidate is tuned to the exam | The verdict does not hold on new work | Open and sealed splits (P2.3); sealed run counter; forward test (phase 10) |
| The grader is wrong | Every number is wrong | Executable graders where possible; calibration against adjudications (P3.6, P6.4) |
| Public demonstration data was in a model's training | Demonstration numbers mislead | State it in the README (P9.2); rely on synthetic data with known truth for validation (P9.1) |
| Sensitive data leaves the company | Legal and trust damage | Self-hosted by design; pseudonymization and redaction at import (P1.4); gitignored workspace (R12); examples off by default in reports |
| Replay is used for interactive work | Results that mean nothing | Scope statement (section 1.4); miss policy `error` (P7.1) |
| Scope | No report ever ships | Milestone M1 first |

## 11. References

Repository files that define a contract this guide relies on:

- Conversation and tool types: [src/resurgo/core/types/conversation.py](src/resurgo/core/types/conversation.py), [src/resurgo/core/types/tool_call.py](src/resurgo/core/types/tool_call.py)
- Config base classes: [src/resurgo/core/configs/base_config.py](src/resurgo/core/configs/base_config.py), [src/resurgo/core/configs/params/base_params.py](src/resurgo/core/configs/params/base_params.py)
- Inference configuration and engines: [src/resurgo/core/configs/inference_config.py](src/resurgo/core/configs/inference_config.py), [src/resurgo/builders/inference_engines.py](src/resurgo/builders/inference_engines.py), [src/resurgo/core/inference/base_inference_engine.py](src/resurgo/core/inference/base_inference_engine.py)
- Structured output: [src/resurgo/core/configs/params/guided_decoding_params.py](src/resurgo/core/configs/params/guided_decoding_params.py)
- Record and document readers: [src/resurgo/core/synthesis/dataset_ingestion.py](src/resurgo/core/synthesis/dataset_ingestion.py), [src/resurgo/core/synthesis/document_ingestion.py](src/resurgo/core/synthesis/document_ingestion.py)
- Component registry: [src/resurgo/core/registry/registry.py](src/resurgo/core/registry/registry.py)
- Environments and router: [src/resurgo/environments/base_environment.py](src/resurgo/environments/base_environment.py), [src/resurgo/core/synthesis/tool_router.py](src/resurgo/core/synthesis/tool_router.py)
- Executable grading example: [src/resurgo/datasets/grpo/rewards/sql_execution_match.py](src/resurgo/datasets/grpo/rewards/sql_execution_match.py)
- Training row format: [src/resurgo/core/trainers/verl_grpo_trainer.py](src/resurgo/core/trainers/verl_grpo_trainer.py), [scripts/datasets/build_spider_tool_agent.py](scripts/datasets/build_spider_tool_agent.py)
- CLI assembly: [src/resurgo/cli/main.py](src/resurgo/cli/main.py)
- Guard tests: [tests/unit/cli/test_cli_speed_regression.py](tests/unit/cli/test_cli_speed_regression.py), [tests/unit/core/configs/test_parse_configs.py](tests/unit/core/configs/test_parse_configs.py)
- CI: [.github/workflows/pretest.yaml](.github/workflows/pretest.yaml)
- Companion guide: [CONTINUAL_LEARNING_GUIDE.md](CONTINUAL_LEARNING_GUIDE.md)
