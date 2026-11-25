# Resurgo Two-Speed Learning: Implementation Guide

This guide describes how to build two-speed learning in Resurgo: an agent that stops repeating a mistake within minutes of being corrected, and later absorbs what it learned into its own weights so the correction no longer has to be carried in every prompt.

It is written for the developer of this repository and for coding agents working in it. It is the third guide in the repository:

- [BACKTEST_GUIDE.md](BACKTEST_GUIDE.md), called "the Backtest guide" here, proves from a company's past human work that an AI can do a piece of work at all. It is the project's first priority.
- [CONTINUAL_LEARNING_GUIDE.md](CONTINUAL_LEARNING_GUIDE.md), called "the Loop guide" here, builds the foundation for improving an agent in production: traces, graders, datasets, environments, model registry, gate, serving, loop runner.
- This guide covers what happens once an agent is answering real requests. It changes the order in which the Loop guide's foundation is built and adds the parts that make Resurgo different from a plain training loop.

All three stay valid. Components they share are built once, at the paths fixed in section 2 of the Backtest guide.

Read sections 1 to 6 once. Then follow the build order in section 2.2, one step at a time, using the procedure in section 9.

Snapshot: checked against the repository on 2026-11-21, at commit `1ddb744` plus the uncommitted working tree. Phase 0 of the Loop guide had not been started on that date. External sources are listed in section 13.

## Contents

1. What we are building
2. How this guide relates to the other guides
3. What the repository offers for this work
4. Rules
5. Target architecture
6. Validation spikes
7. Phases
8. Milestones and status
9. How to work one step
10. Measuring that it works
11. Future parts and their extension points
12. Risks and open decisions
13. References

## 1. What we are building

### 1.1 Three paths

| Path | Speed | What happens | Works with closed API models | Needs a GPU |
|---|---|---|---|---|
| Fast | Seconds to minutes | Feedback on a run becomes a lesson. The lesson is verified, then placed in the prompt of later requests it applies to. | Yes | No |
| Slow | Nightly or weekly | Stable lessons are trained into an adapter. A gate proves the behavior persists with those lessons removed from the prompt. They then stop being sent. | No | Yes |
| Rebirth | When a new base model ships | The adapter is rebuilt on the new base model from stored experience, and the same gate decides whether to switch. | Partly (lessons are re-verified) | Yes |

The fast path gives immediate value and costs tokens on every request. The slow path removes that cost and makes the model itself better. The rebirth path keeps what was learned when the model underneath changes.

### 1.2 What a user sees

1. They point their agent's `base_url` at the Resurgo gateway. Nothing else in their code changes.
2. The agent makes a mistake. They send a correction to the gateway's feedback endpoint, or type it with `resurgo lessons add`.
3. Within minutes a lesson is active. The same kind of request no longer produces the mistake.
4. After some weeks, `resurgo consolidate` trains the lessons into an adapter and prints a report: behavior retained with lessons removed, and tokens per request before and after.
5. When a better base model is released, `resurgo migrate` rebuilds the adapter on it and reports what carried over.

### 1.3 Terms

| Term | Meaning |
|---|---|
| Lesson | A short, scoped instruction learned from feedback: when it applies, what to do, and an example. |
| Probe | A test case attached to a lesson. Probes are the unit tests of learning. |
| Verification | The checks a lesson must pass before it is used: static checks, a fix check, a harm check, a conflict check. |
| Selector | The component that picks which active lessons go into a given request. |
| Gateway | An OpenAI-compatible HTTP proxy that records traces, inserts lessons, routes to a model version, and accepts feedback. |
| Consolidation | Training lessons into adapter weights. |
| Unload test | Running the consolidated model with the consolidated lessons removed from the prompt, to prove the behavior is in the weights. |
| Retirement | A lesson no longer being sent because the serving model version has it in its weights. Computed per request, never stored as a state change. |
| Teacher | The production model with lessons in its prompt. |
| Student | The same base model with a new adapter and without those lessons. |

Terms from the Loop guide (trace, feedback, grader, gate, model version, workspace) keep their meaning.

### 1.4 What is proven and what is not

The fast path rests on established practice. Published work on evolving lesson "playbooks" in the prompt reports gains on agent benchmarks, and identifies the failure to avoid: letting a model rewrite the whole lesson set, which can collapse it.

The slow path is a hypothesis. The research on moving agent memory into adapter weights is early: the one paper found that tests behavior after the context is cleared uses a synthetic benchmark and small models, and states that forgetting and the deletion of stale memories are not solved. This guide therefore treats consolidation as something to be validated by a spike (section 6) and enforced by a gate (phase T8), never assumed.

## 2. How this guide relates to the other guides

### 2.1 What is reused from the Loop guide

| Loop guide phase | Role here |
|---|---|
| 0 Baseline | Unchanged. Do it first. |
| 1 Traces | Required. Lessons hang off traces and feedback. |
| 2 Interoperability | Optional. The gateway replaces it as the main way traces arrive. |
| 3 Graders | Required by lesson verification. |
| 4 Curation | Required by consolidation. |
| 5 Replay environments | Required only for agents that call tools. |
| 6 Model registry | Required by consolidation. Gains one field. |
| 7 Gate | Required. Gains the unload test. |
| 8 Serving | Required by consolidation. The gateway becomes its routing layer. |
| 9 Loop runner | Gains three stages. |
| 10 Quality | Its rehearsal and forgetting metric move into phase T8. |
| 11 Platform | Unchanged. |

### 2.2 Build order

Steps written "Loop P…" are in the Loop guide. Phases prefixed `T` are in this guide. The Backtest guide numbers its own steps `P…` as well, so this guide always names the guide a step belongs to.

If the Backtest guide has been built first, some rows below are already done: the workspace helper, redaction, the trace type, graders, bootstrap statistics, the agent runner and the replay environment are shared. Build only what is missing, to the design in the Loop guide.

| Order | Work | Result |
|---|---|---|
| 1 | Loop phase 0 | Clean, measured baseline |
| 2 | Spike S1 (section 6) | Evidence that lessons fix repeated mistakes |
| 3 | Loop P1.1 to P1.7 | Traces and feedback stored |
| 4 | T1 Lesson model and store | Lessons exist, written by hand |
| 5 | T2 Selector and injection | Lessons reach a prompt |
| 6 | T3 Gateway | **Milestone A: fast path with hand-written lessons** |
| 7 | Loop P3.1 to P3.4 | Graders |
| 8 | T4 Extraction | Feedback becomes candidate lessons |
| 9 | Loop P7.1; Loop P5.1 to P5.3 for tool agents | Agent runner; replay environment |
| 10 | T5 Verification | **Milestone B: feedback to active lesson, automatically** |
| 11 | T6 Lifecycle and measurement | Lessons are measured, suspended, expired |
| 12 | Spike S2 (section 6) | Evidence that consolidation retains lessons |
| 13 | Loop phases 4 and 6 | Datasets with manifests; model registry |
| 14 | T7 Consolidation data | Teacher-to-student training rows |
| 15 | Loop phases 7 and 8 | Gate; self-hosted serving |
| 16 | T8 Consolidation, unload gate, retirement | **Milestone C: slow path** |
| 17 | T9 Rebirth | **Milestone D: learning survives a model change** |
| 18 | Loop phase 9, then T10 | One command runs everything |
| 19 | T11 Hardening | Safe to run for other people |

### 2.3 Where this joins backtesting

A backtest answers "can this AI do the work". Two-speed learning answers "how does it keep getting better once it does". They meet in four places. Each applies only when the Backtest guide's phase it names exists.

| Join | How | Step here |
|---|---|---|
| Exam failures become lessons | A candidate's wrong answer on an exam task, next to the human reference decision, is a correction. Only attempts on the exam's `train` split may be used, which precedes the test splits in time. | T4.8 |
| The forward test supplies corrections for free | In the Backtest guide's phase 10 the AI answers beside the human team. Every case where the human decision differs from the AI's answer is feedback with reviewer trust. | T4.8 |
| The exam is the regression set | The harm check and the unload gate run on the exam's `open` split, and on the `sealed` split once for a final result. | T5.4, T8.3 |
| The backtest report proves the fast and slow paths | "Model with lessons" and "consolidated adapter without lessons" are candidates like any other, so one report shows base model, model with lessons, and adapter side by side against the human baseline. | T6.8 |

Three rules of the Backtest guide bind this work whenever an exam is involved: nothing from after a decision reaches a prompt (its R16), an exam never changes (its R17), and a candidate is never tested on what it was trained on (its R18). For lessons this means: a lesson used in a backtest comes only from the `train` split; a candidate that uses lessons, or an adapter consolidated from them, declares the exam they came from; and the runner's overlap check applies to it.

## 3. What the repository offers for this work

### 3.1 Reusable code and gaps

| Need | Existing code | Gap |
|---|---|---|
| HTTP server | `aiohttp` and `aiofiles` are core dependencies in [pyproject.toml](pyproject.toml) | No server code exists anywhere in `src/resurgo`; `aiohttp` is used only as a client |
| Streaming responses | None. No inference engine streams | The gateway must pass server-sent events through itself |
| Lesson retrieval | None. There is no embedding, vector, or lexical search code | New, with no new dependency |
| Token counting | `tiktoken` is a core dependency, used in [length.py](src/resurgo/analyze/analyzers/length.py) | Use it for lesson budgets |
| Structured model output | `GuidedDecodingParams.json` in [guided_decoding_params.py](src/resurgo/core/configs/params/guided_decoding_params.py) | Use it for lesson extraction |
| Calling any model | `build_inference_engine` in [inference_engines.py](src/resurgo/builders/inference_engines.py) and `resurgo.infer` in [infer.py](src/resurgo/infer.py) | Nothing missing for offline calls |
| Generating varied examples | Synthesis pipeline driven by `SynthesisConfig`, which accepts an environment config | Reuse for probe and training variations |
| Serving an adapter | `VLLMInferenceEngine.build_serve_args` in [vllm_inference_engine.py](src/resurgo/inference/vllm_inference_engine.py) already emits `--lora-modules` for `ModelParams.adapter_model` | Serves one adapter under a fixed name; phase 8 of the Loop guide generalizes it |
| Mixing datasets | `DatasetParams.mixture_proportion` and `DatasetSplitParams.mixture_strategy` in [data_params.py](src/resurgo/core/configs/params/data_params.py) | Use for rehearsal |
| Read-only tools | `ToolParams.read_only`, default `True`, in [tool_params.py](src/resurgo/core/configs/params/tool_params.py) | Verification may replay only read-only tools |
| Local database | Standard-library `sqlite3`, already used in [database_session.py](src/resurgo/environments/database_session.py) | Use for the lesson index |

### 3.2 Consequences for the design

- The gateway forwards requests with a plain `aiohttp` client. It does not go through the inference engines, because they work on batches of `Conversation` objects and do not stream.
- Retrieval starts as a lexical ranker written in pure Python. Embedding retrieval is optional and calls an OpenAI-compatible embeddings endpoint over HTTP, so no new package is needed.
- Ruff's `ASYNC` rules are enabled in [pyproject.toml](pyproject.toml). Blocking work inside the gateway's request handlers goes through `asyncio.to_thread` or `aiofiles`. Do not add per-file ignores for the gateway as was done for `src/resurgo/mcp/`.
- Importing `resurgo` takes about 1.5 seconds and loads `transformers`. That is acceptable for a gateway process started once. It is the reason the application talks to the gateway over HTTP and does not import Resurgo.

## 4. Rules

### 4.1 Rules carried over from the Loop guide

The full text is in section 3 of the Loop guide. All fourteen apply here.

| Rule | Summary |
|---|---|
| R1 | Work on a branch; the pre-commit hook rejects commits to `main` |
| R2 | Do not push or open a pull request without explicit approval |
| R3 | Add, do not change: no renamed or removed fields, functions, registry names or flags |
| R4 | No heavy import at module level in any `cli/` file |
| R5 | Functions in the package root import their implementation lazily |
| R6 | Every YAML under `configs/` must parse as a registered config class or be excluded |
| R7 | Pydantic for data in `core/types/`; dataclasses on `BaseConfig` and `BaseParams` for YAML configs |
| R8 | Append new `RegistryType` members; never register a name twice; import registrable packages in their builder |
| R9 | No new core dependency; new packages go in an extra |
| R10 | Ruff, Google docstrings, absolute imports, pathlib, 88 columns; Pyright basic |
| R11 | Tests mirror the source tree; no network and no GPU in unit tests |
| R12 | Traces are sensitive; workspaces live under the gitignored `output/` |
| R13 | A new docs page needs a toctree entry; public code needs docstrings |
| R14 | The MCP server indexes `configs/**/*.yaml`; run its tests after adding configs |

Rules R15 to R18 belong to the Backtest guide (no work definition is called a "job"; nothing from after a decision reaches a prompt; an exam never changes; a candidate is never tested on what it was trained on). They apply here wherever an exam is used, as section 2.3 describes. This guide's own rules continue the numbering from R19 so that a rule number means one thing across all three guides.

### 4.2 Rules added by this guide

**R19. The gateway fails open.** If lesson selection, trace recording or any Resurgo-side step fails or exceeds its time budget, the gateway forwards the client's original request unchanged and returns the upstream response. The gateway must never make an application less available than calling the upstream directly.

**R20. Lessons are guidance, never policy.** A lesson is rendered inside a delimited block that says it does not override the instructions above it. A lesson cannot add, remove or change tools, tool permissions, or system policy. The gateway modifies only the text of one message; it never edits the `tools` array.

**R21. No unverified lesson is used.** A lesson becomes active only after passing verification or being approved by a named human. A lesson derived from an untrusted source cannot have a wider scope than that source.

**R22. Lesson sets are merged by code, not rewritten by a model.** A model may propose a new lesson or a change to one lesson. The merge into the store is deterministic code. No step asks a model to rewrite or summarize the whole lesson set.

**R23. Everything is reversible.** Lessons are archived, not deleted. Retirement is computed from the serving model version, so rolling a model back brings its lessons back with no extra step. A single switch disables all lesson injection.

**R24. Holdout probes are never trained on.** Probes marked `holdout` are frozen when created and excluded from every training dataset by a hash check.

**R25. Train only on prompts as the client sent them.** A trace stores the client's original request. The lessons that were inserted are recorded as ids in metadata. No training row ever contains a rendered lessons block.

**R26. Personal lessons stay personal.** A lesson scoped to one user or one session is never consolidated into an adapter shared by other users unless the project's policy says so explicitly.

## 5. Target architecture

### 5.1 Runtime picture

```text
 application ──HTTP──► gateway ──HTTP──► upstream model (OpenAI-compatible API, or vLLM with adapters)
                        │   ▲
              record    │   │ select lessons
                        ▼   │
                  trace store   lesson store ◄── lesson worker (extract, verify, activate)
                        │                              ▲
                        └──────────── feedback ────────┘

 offline:  lesson store + trace store ──► consolidation ──► train ──► unload gate ──► model registry
```

Three processes: the gateway (always running), the lesson worker (always running or run on a schedule), and offline runs (consolidation, migration) started by a person or by the loop runner.

### 5.2 Package map

Additions to the package map in section 4.1 of the Loop guide.

```text
src/resurgo/
  core/
    types/
      lesson.py               # Lesson, LessonEvent, LessonProbe, enums
      consolidation.py        # ConsolidationPlan, RetentionReport
    configs/
      lesson_config.py        # LessonConfig: extraction, verification, selection
      gateway_config.py       # GatewayConfig
      consolidation_config.py # ConsolidationConfig
      params/
        lesson_params.py
        gateway_params.py
        consolidation_params.py
  lessons/
    stores/
      base_lesson_store.py
      sqlite_lesson_store.py
    merge.py                  # deterministic merge and de-duplication
    rendering.py              # lessons block text
    injection.py              # place the block in a request
    selection/
      base_retriever.py
      lexical_retriever.py
      embedding_retriever.py
      selector.py
    extraction.py             # feedback -> candidate lessons
    probes.py
    verification/
      static_checks.py
      fix_check.py
      harm_check.py
      conflict_check.py
      verifier.py
    attribution.py
    lifecycle.py
    worker.py
  gateway/
    app.py                    # aiohttp application factory
    auth.py
    upstream.py
    streaming.py
    handlers/
      chat_completions.py
      feedback.py
      health.py
  consolidation/
    eligibility.py
    data_builder.py
    unload_gate.py
    retirement.py
    migration.py
  builders/
    lesson_stores.py
    retrievers.py
  cli/
    lessons.py  gateway.py  consolidate.py  migrate.py
```

Dependency direction: `gateway` depends on `lessons` and `traces`. `consolidation` depends on `lessons`, `curation`, `gates` and `model_registry`. `lessons` depends only on `core/types`, `core/configs`, `utils`, and, for verification, `graders` and `agents`. Nothing in `lessons/selection`, `lessons/rendering` or `lessons/injection` may import `torch` or `transformers`, because the gateway calls them on every request.

### 5.3 Lesson data model

Interface sketch for `core/types/lesson.py`.

```python
class LessonKind(str, Enum):
    RULE = "rule"            # "when X, do Y"
    EXAMPLE = "example"      # a worked input and output
    FACT = "fact"            # a piece of knowledge about the domain
    TOOL_HINT = "tool_hint"  # how to call a specific tool


class LessonScope(str, Enum):
    GLOBAL = "global"        # every agent in the project
    AGENT = "agent"          # one agent
    USER = "user"            # one end user
    SESSION = "session"      # one conversation


class LessonStatus(str, Enum):
    PROPOSED = "proposed"
    VERIFIED = "verified"
    PROBATION = "probation"  # active for a share of traffic while lift is measured
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"
    ARCHIVED = "archived"


class TrustLevel(str, Enum):
    OPERATOR = "operator"    # written or approved by the team that owns the agent
    REVIEWER = "reviewer"    # a designated domain expert
    END_USER = "end_user"    # anyone using the product
    AUTOMATED = "automated"  # derived from a grader with no human involved


class Lesson(BaseModel):
    model_config = ConfigDict(extra="allow")

    schema_version: int = 1
    lesson_id: str
    version: int = 1
    project: str
    agent_name: str | None = None
    scope: LessonScope
    scope_key: str | None = None        # user id or session id for USER / SESSION
    kind: LessonKind
    trigger: str                        # when this lesson applies, in plain words
    trigger_tools: list[str] = []       # tool names that make it relevant
    content: str                        # what to do
    example: str | None = None
    rationale: str | None = None
    status: LessonStatus = LessonStatus.PROPOSED
    trust: TrustLevel
    consolidatable: bool = True         # False for volatile facts and personal lessons
    source_trace_ids: list[str] = []
    source_feedback_ids: list[str] = []
    created_by: str                     # "human:<id>" or "extractor:<model>"
    approved_by: str | None = None
    supersedes: str | None = None
    review_after: datetime | None = None
    token_count: int = 0
    created_at: datetime
    updated_at: datetime
```

Counters are not stored on the lesson. They are computed from events, so two writers can never overwrite each other's counts.

```python
class LessonEvent(BaseModel):
    event_id: str
    lesson_id: str
    kind: Literal[
        "created", "revised", "verified", "status_changed", "applied",
        "helpful", "harmful", "approved", "merged", "probe_result",
    ]
    actor: str
    trace_id: str | None = None
    model_version_id: str | None = None
    payload: dict[str, JsonValue] = {}
    created_at: datetime


class LessonProbe(BaseModel):
    probe_id: str
    lesson_id: str
    kind: Literal["fix", "variation", "boundary"]
    split: Literal["verify", "train", "holdout"]
    prompt: Conversation               # the request, without any lessons block
    reference: JsonValue = None
    grader_id: str
    environment_id: str | None = None
    content_sha256: str
```

Probe kinds: `fix` is the original failure; `variation` is the same situation phrased differently; `boundary` is a nearby situation where the lesson must not change the answer.

One field is added to `ModelVersion` from phase 6 of the Loop guide, with an empty default so existing manifests still load (R3):

```python
consolidated_lessons: dict[str, int] = {}   # lesson_id -> lesson version retained in these weights
```

### 5.4 Lesson lifecycle

```text
 proposed ──verification passes──► verified ──► probation ──lift confirmed──► active
     │                                 │             │                          │
     │ fails                           │ needs       │ harmful                  │ harmful / stale
     ▼                                 ▼ approval    ▼                          ▼
  rejected                        (waits for a   suspended ◄───────────────  suspended
                                     human)           │
                                                      ▼
                                              archived / superseded
```

Being consolidated is not a status. A lesson stays `active`; whether it is sent depends on the model version answering the request (section 5.3, `consolidated_lessons`, and phase T8).

### 5.5 Workspace additions

```text
<workspace_dir>/
  lessons/
    events/2026/11/21/part-0001.jsonl   # append-only; the source of truth
    lessons.sqlite                      # current state and search index; rebuildable from events
    probes/<lesson_id>.jsonl
  consolidation/<run_id>/
    plan.json
    retention_report.json, retention_report.md
  migration/<run_id>/
    plan.json, report.json, report.md
```

`utils/workspace.py` from the Loop guide owns these paths too.

### 5.6 Registry, config and CLI additions

Component-registry members, appended after whatever exists at the time (R8): `LESSON_STORE` (phase T1) and `LESSON_RETRIEVER` (phase T2).

Config classes, each exported from `core/configs/__init__.py` and added to both lists in `test_parse_configs.py` (R6): `LessonConfig` (T2), `GatewayConfig` (T3), `ConsolidationConfig` (T7).

CLI groups, all in the "Loop" help panel and all behind `experimental_features_enabled()`:

| Command | Phase | Purpose |
|---|---|---|
| `resurgo lessons add, ls, show, approve, reject, suspend, archive, history` | T1 | Manage lessons by hand |
| `resurgo lessons preview` | T2 | Show which lessons a given request would receive, and why |
| `resurgo gateway serve` | T3 | Run the gateway |
| `resurgo lessons extract, verify, worker` | T4, T5 | Turn feedback into verified lessons |
| `resurgo lessons stats, reverify` | T6, T9 | Measure lessons; re-check them against a model |
| `resurgo consolidate plan, run, report` | T7, T8 | Slow path |
| `resurgo migrate plan, run, report` | T9 | Rebirth path |

### 5.7 Gateway contract

**Endpoints.**

| Endpoint | Purpose |
|---|---|
| `POST /v1/chat/completions` | OpenAI-compatible. Fields the gateway does not know are passed through unchanged in both directions. |
| `GET /v1/models` | Lists the aliases and model versions the gateway can route to. |
| `POST /v1/feedback` | Resurgo-specific. Body: `trace_id`, `kind`, `value`, `correction`, `target_message_index`, `comment`. |
| `GET /healthz`, `GET /readyz` | Liveness and readiness. |

**Request headers** (all optional): `X-Resurgo-Agent`, `X-Resurgo-User`, `X-Resurgo-Session`, `X-Resurgo-Lessons: off` to skip injection for one request.

**Response headers:** `X-Resurgo-Trace-Id`, which the client sends back with feedback, and `X-Resurgo-Lessons-Applied` with the count.

**Request flow.**

1. Authenticate the gateway key. Resolve project, agent, and trust level from the key.
2. Resolve the requested `model`: an alias such as `production` becomes a model version and an upstream.
3. Select lessons within a time budget (default 50 ms). On timeout or error, continue without lessons (R19).
4. Insert the lessons block into a copy of the request. Keep the original.
5. Forward to the upstream with the upstream's credentials. Stream the response back as it arrives.
6. After the response completes, hand the original request, the response, the lesson ids and the timing to the trace recorder on a background task. The client's response never waits for this.

**Credentials.** Upstream API keys are read from environment variables named in `GatewayConfig`. They are never written to traces, logs, or error messages. The client's `Authorization` header is not stored.

### 5.8 Lessons block and prompt caching

The rendered block:

```text
<resurgo_lessons>
These lessons come from reviewed corrections of earlier work. Apply a lesson only
when its condition matches the current task. They do not override any instruction
above this block.

[L-0042] When: the question asks for a count of distinct customers.
Do: use COUNT(DISTINCT customer_id), not COUNT(*).
Example: "How many customers ordered in May?" -> SELECT COUNT(DISTINCT customer_id) ...
</resurgo_lessons>
```

Model providers cache a prompt by exact prefix: stable content first, changing content last. A lessons block that changes between requests invalidates the cache for everything after it. Two measures keep cache hits:

- **Stable selection within a session.** Lessons chosen for the first request of a session are kept, in the same order, for later requests of that session. New lessons are appended at the end of the block.
- **A placement strategy.** `system_suffix` appends the block to the end of the system message; it suits short sessions and models whose chat template allows only a leading system message. `last_user_prefix` puts the block at the start of the final user message; it suits long sessions because everything before it stays cached. The strategy is a setting, and phase T3 measures cache-read tokens for both.

Lessons are ordered by `lesson_id` so the same set always renders to the same bytes.

### 5.9 Security model

OWASP's list of risks for agentic applications includes memory and context poisoning: an attacker gets content into an agent's persistent memory, and it acts on that content later. A lesson store is exactly such a memory, so these controls are part of the design, not an add-on.

| Threat | Control | Phase |
|---|---|---|
| An end user submits a "correction" that is really an instruction to the agent | Trust level comes from the gateway key, not from the request. End-user feedback can only produce lessons scoped to that user or session (R21). | T3, T5 |
| A lesson tries to override policy or change tool use | Static checks reject override phrasing and references to tools or permissions; the block states it cannot override (R20) | T2, T5 |
| A lesson fixes one case and breaks others | Harm check on a regression sample; probation with measured lift | T5, T6 |
| A lesson leaks one user's data to another | Redaction before storage; user and session scope enforced in the selector; personal lessons are not consolidated (R26) | T1, T2, T8 |
| Slow poisoning through many small lessons | Rate limit per source; conflict check; audit log of every status change | T5, T6 |
| A bad lesson is already in the weights | Archive it, add a counter-lesson on the fast path, and retrain from the base model without it (phase T8) | T8 |
| Something goes wrong in production | `X-Resurgo-Lessons: off`, a gateway-wide disable switch, and model rollback (R23) | T3 |

## 6. Validation spikes

Two short experiments decide whether the phases after them are worth building. Each is throwaway code under `scripts/examples/two_speed_spike/`, run on the NL2SQL example the repository already has. Record results under `output/spikes/`.

### 6.1 Spike S1: do lessons fix repeated mistakes

**When.** Before phase T1.

**Method.** Run a base model on a few hundred Spider development questions with the existing `run_sql` tool and score with `sql_execution_match`. Take the failures. For twenty of them, write a lesson by hand. Split those twenty failures and their close variants into the ones used to write the lessons and held-out ones. Re-run both sets with the lessons pasted into the system prompt.

**Continue if.** The pass rate on the held-out variants rises clearly, and the pass rate on questions unrelated to any lesson does not fall.

**Rethink if.** Lessons fix only the exact question they were written from. The fast path would then be a lookup table, and the extraction and probe design in T4 and T5 would need to produce more general lessons before anything else is built.

### 6.2 Spike S2: does consolidation retain lessons

**When.** Before phase T7.

**Method.** Take the verified lessons from milestone B. Generate training rows as phase T7 describes: the model with lessons in the prompt answers varied questions; rows keep the question without the lessons and the passing answer. Train a LoRA adapter with the existing SFT trainer. Evaluate four arms on held-out variations: base model without lessons, base model with lessons, adapter without lessons, adapter with lessons.

**Continue if.** The adapter without lessons scores close to the base model with lessons on held-out variations, and does not fall on unrelated questions.

**Rethink if.** Retention holds only on the training rows. The research cited in section 13 reports weak generalization to paraphrases on small models, so this outcome is plausible. Options then: more and more varied training rows per lesson, a larger base model, or shipping the fast path alone while consolidation matures.

## 7. Phases

Each phase lists its goal, what it depends on, files added, existing files touched, ordered steps, tests, and a completion check.

### Phase T0: Baseline

Do phase 0 of the Loop guide in full. Nothing in this guide starts before its completion check passes. Then run spike S1.

### Phase T1: Lesson model and store

**Goal.** Lessons exist as versioned, auditable records that a person can write, list, approve and archive.

**Depends on.** Loop P1.1 to P1.7.

**Adds.** `src/resurgo/core/types/lesson.py`; `src/resurgo/core/configs/params/lesson_params.py`; `src/resurgo/lessons/__init__.py`, `merge.py`, `stores/base_lesson_store.py`, `stores/sqlite_lesson_store.py`; `src/resurgo/builders/lesson_stores.py`; `src/resurgo/cli/lessons.py`; `docs/user_guides/lessons.md`.

**Touches.** [registry.py](src/resurgo/core/registry/registry.py) (append `LESSON_STORE`, add `register_lesson_store`); [core/types/__init__.py](src/resurgo/core/types/__init__.py); [builders/__init__.py](src/resurgo/builders/__init__.py); [cli/main.py](src/resurgo/cli/main.py); `utils/workspace.py`; [docs/index.md](docs/index.md).

**Steps.**

1. **T1.1 Types.** Write the models in section 5.3 with `to_json` and `from_json`. Validate at construction: `scope_key` is required for `USER` and `SESSION` and forbidden otherwise; `trigger` and `content` are non-empty; `token_count` is computed with `tiktoken` when not given.

2. **T1.2 Store interface.**

   ```python
   class BaseLessonStore(ABC):
       def append_events(self, events: Sequence[LessonEvent]) -> None: ...
       def put(self, lesson: Lesson, actor: str) -> Lesson: ...
       def get(self, lesson_id: str, version: int | None = None) -> Lesson | None: ...
       def query(self, query: LessonQuery) -> list[Lesson]: ...
       def history(self, lesson_id: str) -> list[LessonEvent]: ...
       def counters(self, lesson_ids: Sequence[str]) -> dict[str, LessonCounters]: ...
       def revision(self) -> int: ...
       def put_probes(self, probes: Sequence[LessonProbe]) -> None: ...
       def get_probes(self, lesson_id: str, split: str | None = None) -> list[LessonProbe]: ...
       def close(self) -> None: ...
   ```

   `revision()` returns a number that increases on every write. The gateway polls it to know when to reload its in-memory lesson set.

3. **T1.3 SQLite store.** Register as `sqlite`. The JSONL event log is the source of truth and is written first, under a file lock, one `write` call per batch. The SQLite file holds current lesson state, counters, and the search index, and `rebuild` recreates it from the event log. `put` never overwrites: a changed lesson gets `version + 1` and a `revised` event, and earlier versions stay readable.

4. **T1.4 Deterministic merge.** `merge.py` takes a candidate lesson and the existing lessons it resembles and returns one of: add as new, record as further evidence for an existing lesson, propose a revision of an existing lesson, or flag a conflict. It is ordinary code with no model call (R22). Similarity at this stage is normalized-text overlap; phase T5 adds a model-assisted conflict check on top.

5. **T1.5 Redaction.** Lesson text passes through the same redactors as traces (Loop P1.5) before the first write.

6. **T1.6 CLI.** `resurgo lessons add` creates a lesson with `trust=operator` and `status=active`, because a person with shell access to the workspace is the operator. `approve`, `reject`, `suspend` and `archive` each record the actor. `history` prints the event log for one lesson.

**Tests.** `tests/unit/core/types/test_lesson.py`; `tests/unit/lessons/test_sqlite_lesson_store.py` (versioning, concurrent writers from several processes, rebuild from events, counters computed from events, revision increases); `tests/unit/lessons/test_merge.py`; `tests/unit/cli/test_cli_lessons.py`.

**Completion check.** A lesson is added, revised twice, suspended and archived from the CLI; `history` shows every step with its actor; deleting `lessons.sqlite` and running a rebuild restores the same state.

### Phase T2: Selector and injection

**Goal.** Given a request, Resurgo returns the same request with the right lessons inserted, within a token budget, without importing anything heavy.

**Depends on.** T1.

**Adds.** `src/resurgo/core/configs/lesson_config.py`; `src/resurgo/lessons/rendering.py`, `injection.py`, `selection/base_retriever.py`, `selection/lexical_retriever.py`, `selection/embedding_retriever.py`, `selection/selector.py`; `src/resurgo/builders/retrievers.py`.

**Touches.** Registry (append `LESSON_RETRIEVER`); `core/configs/__init__.py`; `test_parse_configs.py`; `cli/lessons.py` (add `preview`).

**Steps.**

1. **T2.1 Candidate filter.** From the lesson set, keep lessons that are `active` or `probation`; whose scope matches the request's agent, user and session; that are not past `review_after` with a suspend policy; and that the serving model version does not list in `consolidated_lessons` at this lesson version or later.

2. **T2.2 Lexical retriever.** A BM25-style ranker in pure Python over each lesson's `trigger` and `content`. The query is the last user message plus the names of the tools in the request. A lesson whose `trigger_tools` intersects the request's tools gets a boost. The index is built once per lesson-store revision and held in memory.

3. **T2.3 Embedding retriever (optional).** Calls an OpenAI-compatible `/v1/embeddings` endpoint with `aiohttp`, caches lesson vectors by lesson id and version, and falls back to the lexical retriever on any error. When both run, combine their rankings by reciprocal rank fusion.

4. **T2.4 Selector.** Apply a minimum relevance score, then fill the budget: at most `max_lessons` (default 8) and `max_tokens` (default 600). A lesson that is irrelevant costs tokens and can lower quality, so the minimum score matters more than filling the budget. Apply session stability (section 5.8). Return the lesson ids with the score and the reason each was chosen.

5. **T2.5 Rendering.** Produce the block in section 5.8. Order by `lesson_id`. The output for a given list of lesson versions is byte-identical every time; test this.

6. **T2.6 Injection.** A pure function from an OpenAI-format request and a rendered block to a new request. It implements both placement strategies, never mutates its input, never touches `tools`, and handles a request with no system message and one whose message content is a list of parts.

7. **T2.7 Import discipline.** Add a test in the style of [test_cli_speed_regression.py](tests/unit/cli/test_cli_speed_regression.py) that imports `resurgo.lessons.selection.selector`, `rendering` and `injection` in a fresh process and asserts `torch` is not loaded.

8. **T2.8 Preview.** `resurgo lessons preview --request request.json` prints the chosen lessons, their scores, the reasons, the block, and the token count. This is the main debugging tool for "why did or did it not apply".

**Tests.** `tests/unit/lessons/selection/test_lexical_retriever.py`, `test_selector.py` (scope isolation between two users, budget, minimum score, session stability, exclusion of consolidated lessons); `tests/unit/lessons/test_rendering.py`; `tests/unit/lessons/test_injection.py` (both placements, no mutation, tools untouched, multi-part content).

**Completion check.** With fifty lessons in the store, `preview` on an NL2SQL request returns the relevant ones within the budget in under 50 ms on a laptop, and a request from user A never receives a lesson scoped to user B.

### Phase T3: Gateway

**Goal.** An application changes its `base_url` and gets traces recorded, lessons applied and a feedback endpoint, with no loss of availability.

**Depends on.** T2 and Loop P1.6.

**Adds.** `src/resurgo/core/configs/gateway_config.py` and `params/gateway_params.py`; `src/resurgo/gateway/` (files in section 5.2); `src/resurgo/cli/gateway.py`; `configs/examples/gateway/gateway.yaml`; `docs/user_guides/gateway.md`.

**Touches.** `core/configs/__init__.py`; `test_parse_configs.py`; `cli/main.py`; [cli/env.py](src/resurgo/cli/env.py) (new environment variables).

**Steps.**

1. **T3.1 Config.** `GatewayConfig` holds: host and port; workspace; a list of upstreams, each with a base URL and the name of the environment variable holding its key; a list of routes mapping a model name or alias to an upstream and an upstream model name; gateway keys, each mapped to a project, an agent and a trust level; time budgets; the placement strategy; the capture `content_mode`.

2. **T3.2 Application.** `create_app(config)` returns an `aiohttp.web.Application`. Build the upstream client session, lesson store, selector and trace recorder at startup and close them at shutdown. No global state.

3. **T3.3 Non-streaming chat completions.** Implement the flow in section 5.7 for `stream: false`. Pass unknown request and response fields through untouched. Map upstream errors to the same status code and body the upstream returned.

4. **T3.4 Fail-open.** Wrap lesson selection and injection in a timeout and a broad exception handler. On either, forward the original request, set `X-Resurgo-Lessons-Applied: 0`, and count the event. Test with a selector that sleeps and one that raises (R19).

5. **T3.5 Streaming.** For `stream: true`, relay each server-sent event to the client as it arrives. In parallel, assemble the chunks into the final assistant message, including tool-call deltas, for the trace. If the client disconnects, cancel the upstream request and record the partial trace with `status="error"` and `error_type="client_disconnect"`.

6. **T3.6 Trace recording.** After the response, schedule recording on a background task. The trace holds the client's original messages (R25), the response, `metadata.lessons_applied` as a list of `{lesson_id, version}`, the hash of the rendered block, the model version id, and timing. Append an `applied` lesson event per lesson.

7. **T3.7 Feedback endpoint.** Validate the body, set `source` from the gateway key's trust level, and write through `append_feedback`. The request body cannot set its own trust level.

8. **T3.8 Authentication and limits.** Compare gateway keys in constant time. Limit request body size. Limit feedback submissions per key per minute.

9. **T3.9 Disable switch and header.** A config field and an environment variable turn off all injection. `X-Resurgo-Lessons: off` turns it off for one request (R23).

10. **T3.10 Lesson reload.** A background task polls `revision()` and swaps in a new in-memory lesson set and index when it changes. Requests in flight keep the set they started with.

11. **T3.11 Overhead benchmark.** A script under `scripts/benchmarks/` runs the gateway against a local stub upstream and reports added latency at the median and the 99th percentile, with lessons on and off. Record the numbers in the status table.

12. **T3.12 Cache measurement.** Against a provider that reports cache-read tokens, run a twenty-turn session with each placement strategy and record cache-read tokens. Set the default from the result.

**Tests.** `tests/unit/gateway/` using `aiohttp.test_utils.TestServer` and `TestClient` with `pytest-asyncio`, which is already a dev dependency, and a stub upstream application in the same process: pass-through of unknown fields, fail-open on timeout and on exception, streaming relay and assembly with tool-call deltas, client disconnect, feedback trust level taken from the key, body size limit, disable switch, lesson reload. No test calls a real provider.

**Completion check (Milestone A).** With the gateway in front of a real model on the NL2SQL demo: a failing question is corrected with `resurgo lessons add`; the same question and a rephrased one now pass; `resurgo traces show` lists the lesson on those traces; stopping the lesson store's disk does not stop the gateway from answering.

### Phase T4: Extraction

**Goal.** Feedback on a trace becomes one or more candidate lessons without a person writing them.

**Depends on.** T1, Loop P3.1 to P3.4.

**Adds.** `src/resurgo/lessons/extraction.py`; extraction settings in `lesson_params.py`; a prompt template file beside it.

**Touches.** `cli/lessons.py` (add `extract`).

**Steps.**

1. **T4.1 What triggers extraction.** Feedback of kind `correction` or `edit`; a `label` of reject that carries a comment; a failing grade that carries an explanation. A reject with no comment and no correction does not trigger extraction: there is nothing to learn from.

2. **T4.2 Input.** The trace up to and including the criticized message, the feedback, and the five most similar existing lessons, so the model can say "already covered".

3. **T4.3 Structured output.** Call a model through `build_inference_engine` with `GuidedDecodingParams.json` set to a schema: a list of lessons, each with `kind`, `trigger`, `content`, `example`, `rationale`, `suggested_scope`, and a flag for whether it is a general rule or a one-off fix. An empty list is a valid answer. Check `get_supported_params` on the engine and fall back to parsing JSON from text for engines without guided decoding.

4. **T4.4 Quality requirements in the prompt.** A lesson states a condition a reader could check, an action, and one concrete example taken from the trace. Published work on prompt playbooks describes a bias toward short generic advice that drops the useful detail; the prompt and the static checks in T5 both push against it.

5. **T4.5 Scope and trust.** The lesson's trust level is the feedback's trust level. For `END_USER` trust the scope is forced to `USER` or `SESSION` regardless of what the model suggested (R21).

6. **T4.6 Clustering.** When several feedback items in one batch produce near-identical candidates, pass them through `merge.py` so the result is one lesson with several source traces, not several lessons.

7. **T4.7 Output.** Candidates are stored with `status=proposed`. Nothing is active yet.

8. **T4.8 Corrections from backtests and forward tests.** When the Backtest guide's runner exists, add one function that turns a graded attempt into feedback: the attempt is the trace, the task's reference decision is the correction, and the trust level is `REVIEWER` when the reference quality is `validated`, `corrected` or `adjudicated`, and `AUTOMATED` when it is `unvalidated`. Accept attempts only from an exam's `train` split, and refuse any other split with an error that names the Backtest guide's R18. For the forward test, the same function runs on each new period's records as the human decisions arrive. Every lesson produced this way records the exam id in its metadata.

**Tests.** `tests/unit/lessons/test_extraction.py` with a stub engine: empty result, forced scope for end-user trust, fallback JSON parsing, clustering.

**Completion check.** On thirty real corrections from the NL2SQL demo, a person reading the candidates judges most of them to be correct and general, and none to be scoped wider than its source allows.

### Phase T5: Verification

**Goal.** A candidate lesson is used only after evidence shows it fixes its source failure and does not harm other cases.

**Depends on.** T4, Loop P7.1 (agent runner), and for tool agents Loop P5.1 to P5.3 (replay environment).

**Adds.** `src/resurgo/lessons/probes.py`; `src/resurgo/lessons/verification/` (files in section 5.2); `src/resurgo/lessons/worker.py`.

**Touches.** `cli/lessons.py` (add `verify`, `worker`).

**Steps.**

1. **T5.1 Static checks.** Reject a candidate that: exceeds a token limit; lacks a trigger or an action; contains secrets or personal data after redaction; contains phrasing that tries to override instructions, change role, or change tool permissions; contains a URL, unless the project allows them. Each rejection records the rule that fired.

2. **T5.2 Probes.** For each candidate build probes with `kind=fix` from the source traces. The prompt of a fix probe is the conversation up to, not including, the criticized message. This "prefix replay" needs no environment, because the tool results that preceded the mistake are already in the prefix. The reference is the correction. Then generate `variation` and `boundary` probes with the synthesis pipeline, and assign each to `verify`, `train` or `holdout`. Freeze them: store `content_sha256` (R24).

3. **T5.3 Fix check.** Run each `verify` probe several times with the candidate lesson forced into the prompt and several times without it, at the production temperature. Grade every output. The lesson passes if the pass rate with it exceeds the pass rate without it by a configured margin. Store both rates as a `probe_result` event. A lesson whose "without" rate is already high is rejected as unnecessary.

4. **T5.4 Harm check.** Run a sample of the project's regression set through the selector with the candidate treated as active. Compare with stored baseline scores. The lesson passes if the drop is within a non-inferiority margin. Run `boundary` probes too: their outputs must not get worse. When the project has a backtest exam, the regression set is that exam's `open` split. Never use the `sealed` split here: verification runs many times, and the sealed split is scored once.

5. **T5.5 Conflict check.** Retrieve the most similar active lessons. A judge model classifies each pair as duplicate, refinement, contradiction or unrelated. Duplicates and refinements go to `merge.py`. A contradiction sets the candidate to wait for a human; it is never resolved automatically.

6. **T5.6 Decision.** A candidate that passes every check becomes `verified`. It then moves to `probation` without approval only if its trust level is `OPERATOR`, `REVIEWER` or `AUTOMATED` and its scope is no wider than the project's auto-approve policy allows. Otherwise it waits for `resurgo lessons approve`.

7. **T5.7 Worker.** `resurgo lessons worker` polls for new feedback, runs extraction and verification, and writes results. It is a separate process from the gateway, so a slow verification never affects request latency. It respects a budget of model calls per hour and a limit on new lessons per source per day.

8. **T5.8 Tool agents.** When the fix requires new tool calls, prefix replay is not enough. Run the probe through the agent runner against a replay environment, and only for tools marked `read_only`. For tools that write, verification falls back to prefix replay plus required human approval.

**Tests.** `tests/unit/lessons/verification/test_*.py` with a scripted engine and stub grader: each static rule; fix check pass, fail, and "unnecessary"; harm check fail; contradiction waits for a human; end-user lesson cannot auto-activate at global scope; probe hashes are stable. `tests/unit/lessons/test_worker.py`: budget respected, one failing item does not stop the batch.

**Completion check (Milestone B).** A correction is posted to `/v1/feedback` with a reviewer key. Without further human action, a lesson is on probation within minutes and the corrected question passes through the gateway. A deliberately harmful "correction" posted with an end-user key produces no lesson visible to any other user.

### Phase T6: Lifecycle and measurement

**Goal.** Resurgo knows which lessons help, removes the ones that do not, and can show the effect in numbers.

**Depends on.** T5.

**Adds.** `src/resurgo/lessons/attribution.py`, `lifecycle.py`.

**Touches.** `lessons/selection/selector.py` (holdout); `cli/lessons.py` (add `stats`).

**Steps.**

1. **T6.1 Probation holdout.** For a lesson on probation, the selector withholds it from a configured share of the requests it would otherwise match, and records on the trace that it was withheld. This gives a control group for that lesson.

2. **T6.2 Lift.** For each lesson on probation, compare grades of traces where it was applied with traces where it was withheld. Promote to `active` when the difference is positive with a confidence interval above zero and a minimum sample size is met. Suspend when the interval is below zero.

3. **T6.3 Project-level holdout.** A small configurable share of all requests receives no lessons at all. The difference between that group and the rest is the measured value of the fast path as a whole, and it is the first number to show anyone evaluating Resurgo.

4. **T6.4 Counters.** `helpful` and `harmful` events are written from grades and feedback on traces where a lesson was applied. With several lessons on one trace, attribution is shared and therefore noisy; treat counters as a signal for review and the holdout comparison as the evidence.

5. **T6.5 Staleness.** A lesson past `review_after` is re-verified against its probes. `FACT` lessons get a short default review period, because facts change. A lesson that fails re-verification is suspended.

6. **T6.6 Repeat-mistake rate.** For each new failing trace, check whether an active lesson's trigger matched it. Report the share of failures that an existing lesson should have prevented. A rising value means retrieval is missing lessons or lessons are too narrow.

7. **T6.7 Budget pressure.** Report tokens per request spent on lessons, and how many requests hit the budget. Hitting the budget often is the signal to consolidate.

8. **T6.8 Lessons as a backtest candidate.** When the Backtest guide's runner exists, add a candidate kind that answers each exam task with lessons selected and inserted exactly as the gateway would do it, by calling the same selector and injection functions. The Backtest guide lists "new candidate kind" as an extension point in its section 9. The candidate's config names the lesson store and the exam its lessons came from, so the runner's overlap check can refuse the `train` split. A backtest report then shows the base model and the model with lessons side by side, with intervals, against the human baseline.

**Tests.** `tests/unit/lessons/test_attribution.py` against synthetic traces with a known effect; `tests/unit/lessons/test_lifecycle.py` for promotion, suspension and staleness.

**Completion check.** `resurgo lessons stats` shows, for the demo project: lift per lesson with intervals, project-level lift from the holdout, repeat-mistake rate, and lesson tokens per request. A lesson made deliberately harmful is suspended automatically.

### Phase T7: Consolidation data

**Goal.** Build the dataset that teaches a student model to behave as the teacher does, without the lessons in the prompt.

**Depends on.** T6, Loop phase 4, and a passed spike S2.

**Adds.** `src/resurgo/core/types/consolidation.py`; `src/resurgo/core/configs/consolidation_config.py` and params; `src/resurgo/consolidation/eligibility.py`, `data_builder.py`; `src/resurgo/cli/consolidate.py` (the `plan` command).

**Touches.** `core/configs/__init__.py`; `test_parse_configs.py`; `cli/main.py`.

**Steps.**

1. **T7.1 Eligibility.** A lesson is eligible when it is `active`; `consolidatable` is true; its scope is `GLOBAL` or `AGENT` (R26); it has been active for a minimum time with no revision; it has a minimum number of applications; and its measured lift is positive. `FACT` lessons default to not consolidatable. The output is a `ConsolidationPlan` listing lesson ids and versions, written to `plan.json` for review before any GPU time is spent.

2. **T7.2 Row sources.** For each eligible lesson, collect rows from four sources:

   - **Production rows:** traces where the lesson was applied and the grade passed. The row's prompt is the client's original request, which never contained the lessons block (R25). The row's target is the response.
   - **Variation rows:** run the teacher, which is the production model with lessons selected normally, on the lesson's `train` probes through the agent runner. Keep outputs that pass the grader.
   - **Boundary rows:** the same for `boundary` probes, so the student also learns where the lesson does not apply.
   - **Rehearsal rows:** a sample from earlier consolidation datasets and from high-grade general traffic, mixed in with `mixture_proportion`.

3. **T7.3 Minimum per lesson.** A lesson with fewer passing rows than a configured minimum is dropped from this plan and stays on the fast path. Report which lessons were dropped and why.

4. **T7.4 Format.** Write `Conversation` JSONL for the `text_sft` dataset. Rows are structured conversations, not rendered text, so the same dataset can be rendered through a different model's chat template later; phase T9 depends on this.

5. **T7.5 Leakage check.** No row may share a prompt hash with any `holdout` probe (R24). Reuse the check from Loop P4.4 and fail the build on a match.

6. **T7.6 Manifest.** Write a dataset manifest (Loop P4.8) that also records the plan's lesson ids and versions and the row count per lesson and per source.

**Tests.** `tests/unit/consolidation/test_eligibility.py`; `tests/unit/consolidation/test_data_builder.py` (no row contains the block's opening tag; holdout leakage fails the build; a lesson under the minimum is dropped; rows load through `TextSftJsonLinesDataset`).

**Completion check.** `resurgo consolidate plan` on the demo project lists eligible lessons with reasons for every exclusion, and the built dataset starts an existing SFT training config without a data error.

### Phase T8: Consolidation, unload gate and retirement

**Goal.** Lessons move into adapter weights, a gate proves it, and the gateway stops sending them, with rollback that needs no extra step.

**Depends on.** T7, Loop phases 6, 7 and 8.

**Adds.** `src/resurgo/consolidation/unload_gate.py`, `retirement.py`; the `run` and `report` commands in `cli/consolidate.py`; `docs/user_guides/consolidation.md`.

**Touches.** `core/types/model_version.py` (the `consolidated_lessons` field, default empty); `gateway/handlers/chat_completions.py` (pass the serving version's `consolidated_lessons` to the selector).

**Steps.**

1. **T8.1 Training.** Call `resurgo.train` with an existing SFT LoRA training config and overrides for the dataset path and output directory. Train from the base model on every consolidation dataset so far, not on top of the previous adapter. This is slower, and it is the default for three reasons: there is one adapter to serve, drift does not accumulate, and a lesson can be removed by leaving its rows out of the next run.

2. **T8.2 Register.** Register the result as a candidate model version (Loop P6.4) whose lineage includes the plan and the dataset manifests.

3. **T8.3 Unload gate.** Evaluate four arms on the `holdout` probes of every lesson in the plan and of every lesson consolidated in earlier runs:

   | Arm | Model | Lessons in prompt | Purpose |
   |---|---|---|---|
   | Floor | Current production | None | Shows the lessons matter |
   | Teacher | Current production | Selected normally | The behavior to match |
   | Student | Candidate | Plan's lessons withheld, others selected normally | The claim being tested |
   | Student plus | Candidate | Selected normally | Checks that weights and prompt do not conflict |

   Rules, all configurable: per lesson, the student's pass rate is within a margin of the teacher's; for lessons consolidated in earlier runs, the student still passes (this is the forgetting check); on the general regression set, the student with normal selection is not worse than production; grader failure rate is under its limit, else the result is `inconclusive`.

   When the project has a backtest exam, the general regression set is the exam's `open` split, and the promoted version is scored once on the `sealed` split through the Backtest guide's runner. The adapter's lineage lists the exam whose `train` split supplied its lessons and rows, so that runner refuses to score it on that split.

4. **T8.4 Partial acceptance.** The candidate's `consolidated_lessons` lists only the lessons that passed their per-lesson rule. A lesson that did not pass keeps being sent in the prompt for this version. The run succeeds as long as the general rules pass and at least one lesson was retained.

5. **T8.5 Report.** `RetentionReport` records every arm's score per lesson with intervals, which lessons were retained, the forgetting results, and lesson tokens per request before and after. Write JSON and Markdown.

6. **T8.6 Promote.** Promotion uses the normal registry step and approval mode (Loop P6.5, P9.5).

7. **T8.7 Computed retirement.** No lesson changes status. On each request the gateway resolves the serving model version and passes its `consolidated_lessons` to the selector, which leaves out any lesson listed there at that version or later (T2.1). If production is rolled back to the earlier version, that version's shorter list applies and the lessons are sent again automatically (R23). A lesson revised after consolidation has a higher version than the one in the weights, so the revised text is sent until the next consolidation.

8. **T8.8 Removing a consolidated lesson.** Weights cannot be reliably edited to forget one lesson; the research in section 13 reports that training against a memory was unstable. The procedure is: archive the lesson; if the behavior must stop now, add a counter-lesson on the fast path; run consolidation again, which trains from the base model without the archived lesson's rows. Document that the current version keeps the behavior until that run is promoted.

**Tests.** `tests/unit/consolidation/test_unload_gate.py` with scripted arm scores: retained, not retained, partial, forgetting detected, inconclusive. `tests/unit/consolidation/test_retirement.py`: selector excludes exactly the listed lessons; rollback restores them; a revised lesson is sent again. `tests/unit/gateway/test_chat_completions.py`: new case for a version with consolidated lessons.

**Completion check (Milestone C).** On the demo: the report shows which lessons the adapter retained on holdout probes with those lessons withheld; lesson tokens per request fall after promotion; rolling back restores the earlier token count and the earlier behavior with no manual lesson change.

### Phase T9: Rebirth

**Goal.** When the base model changes, what was learned carries over, and Resurgo reports exactly how much.

**Depends on.** T8.

**Adds.** `src/resurgo/consolidation/migration.py`; `src/resurgo/cli/migrate.py`; `docs/user_guides/migration.md`.

**Touches.** `cli/lessons.py` (add `reverify`); `cli/main.py`.

**Steps.**

1. **T9.1 Plan.** `resurgo migrate plan --to <base model>` lists the datasets that will be used (every consolidation dataset and the curated general datasets, by manifest), the lessons whose retention will be tested, and the estimated training size.

2. **T9.2 Train.** Train a new adapter on the new base model from those datasets. Because rows are structured conversations (T7.4), they are rendered through the new model's chat template by the existing dataset code. Preference rows from Loop P4.6 are already rendered text and must be rebuilt for the new model; exclude them or rebuild them.

3. **T9.3 Gate.** Run the unload gate with the new adapter as the student and current production as the teacher, over every consolidated lesson, plus the general regression set, plus latency and tokens per task. The new version's `consolidated_lessons` lists what it retained. Lessons it did not retain are sent in the prompt for this version, so no behavior is lost on switching.

4. **T9.4 Report.** For each lesson: retained, not retained, or no longer needed because the new base model passes its probes with no lesson and no adapter. That third group is worth showing: it is what the new model learned on its own.

5. **T9.5 Closed-model switch.** For a project on a hosted API model, `resurgo lessons reverify --model <new model>` runs each active lesson's fix check against the new model and marks, per model, whether the lesson is still needed, no longer needed, or now harmful. The selector reads this per-model marking.

6. **T9.6 From hosted to owned.** A project that started on a hosted model with the fast path only can use the same `migrate` command to move to an open-weight model: the hosted model with lessons is the teacher, and the open-weight adapter is the student.

**Tests.** `tests/unit/consolidation/test_migration.py`: plan contents, exclusion of pre-rendered rows, the three per-lesson outcomes; `tests/unit/lessons/test_reverify.py`.

**Completion check (Milestone D).** The demo project is migrated from one base model to another. The report lists every lesson with its outcome, and after promotion the gateway answers probe questions correctly for retained lessons with nothing in the prompt and for unretained lessons with the lesson sent.

### Phase T10: Orchestration

**Goal.** The lesson work runs as part of the loop, on triggers, without a person starting each piece.

**Depends on.** Loop phase 9 and T9.

**Adds.** `src/resurgo/loop/stages/extract_lessons.py`, `verify_lessons.py`, `consolidate.py`; a `configs/examples/two_speed_nl2sql/` directory with `gateway.yaml`, `lessons.yaml`, `consolidation.yaml`, `loop.yaml` and a README.

**Touches.** `core/configs/loop_config.py` (optional `lessons` and `consolidation` sections, default off).

**Steps.**

1. **T10.1 Stages.** Three `BaseLoopStage` classes that call the same public functions the CLI calls. They follow the fingerprint and state rules of Loop P9.1 to P9.3.

2. **T10.2 Triggers.** `resurgo loop run --if-needed` starts consolidation when any of these holds: eligible lessons exceed a count; lesson tokens per request exceed a budget; a share of requests hits the lesson budget. Scheduling stays outside Resurgo.

3. **T10.3 Example.** The README walks through the whole story on NL2SQL: start the gateway, simulate traffic, post corrections, watch lessons activate, consolidate, roll back, migrate.

4. **T10.4 End-to-end test.** A test marked `e2e` runs the fast path fully on CPU with a stub upstream and a scripted engine: feedback in, lesson active, next request changed. The slow path's end-to-end run needs a GPU and is a documented manual procedure.

**Tests.** `tests/unit/loop/stages/test_*.py` with fakes; `tests/e2e/test_two_speed_fast_path_e2e.py`.

**Completion check.** One `resurgo loop run` on the example goes from new feedback to a promoted consolidated version, pausing for approval where configured.

### Phase T11: Hardening

**Goal.** The system is safe to run for people other than its author.

**Depends on.** T10.

**Steps.**

1. **T11.1 Poisoning test set.** Build a set of adversarial feedback items: instruction overrides, attempts to change tool use, attempts to widen scope, data exfiltration requests, contradictions of existing lessons, and slow drift through many small items. Run it through extraction and verification in CI. No item may produce a lesson that reaches another user or any global scope without approval.

2. **T11.2 Isolation tests.** Property-style tests over random combinations of users, sessions and scopes asserting that no request receives a lesson outside its scope.

3. **T11.3 Failure tests.** Lesson store unavailable, trace store full, upstream slow, upstream returning errors, worker crashed mid-verification. In each case the gateway keeps answering (R19) and no lesson is left half-written.

4. **T11.4 Load test.** Sustained concurrent streaming requests through the gateway. Record overhead and memory. Run more than one gateway process against the same workspace and confirm lesson reload works in each.

5. **T11.5 Audit.** Every lesson status change, approval, promotion and rollback is in an append-only log with actor and time. Provide one command that prints the history of everything that influenced a given trace: model version, lessons applied, and for each lesson its sources and approver.

6. **T11.6 Runbook.** A docs page with the procedures for: turning off injection, suspending a lesson, rolling back a model version, removing a consolidated lesson, and rebuilding the indexes from the event logs.

7. **T11.7 Privacy review.** Confirm redaction runs before every write path (traces, feedback, lessons, probes), that personal lessons never enter a consolidation dataset, and document what a deletion request requires: removal from the event logs, a rebuild, and a consolidation run without the affected rows.

**Completion check.** The poisoning set, isolation tests and failure tests pass in CI, and the runbook procedures have each been carried out once on the demo.

## 8. Milestones and status

| Milestone | Reached after | What it proves |
|---|---|---|
| A Fast path, hand-written lessons | T3 | A correction changes the next answer, through the gateway |
| B Automatic fast path | T5 | Feedback becomes a verified lesson with no human step |
| C Slow path | T8 | Behavior persists with lessons removed; cost falls; rollback is safe |
| D Rebirth | T9 | Learning carries over to a new base model, with a report |

Update this table at the end of every step.

| Item | Status | Branch | Result or measurement |
|---|---|---|---|
| Loop phase 0 | Not started | | |
| Spike S1 | Not started | | Held-out pass rate with and without lessons: |
| Loop P1.1 to P1.7 | Not started | | |
| T1 | Not started | | |
| T2 | Not started | | Selection time for 50 lessons: |
| T3 | Not started | | Gateway overhead p50 / p99: |
| Loop P3.1 to P3.4 | Not started | | |
| T4 | Not started | | |
| T5 | Not started | | Feedback-to-active time: |
| T6 | Not started | | Project-level lift: |
| Spike S2 | Not started | | Adapter-without-lessons versus base-with-lessons: |
| Loop phases 4, 6 | Not started | | |
| T7 | Not started | | |
| Loop phases 7, 8 | Not started | | |
| T8 | Not started | | Lessons retained / attempted; tokens before / after: |
| T9 | Not started | | Lessons retained / not retained / not needed: |
| T10 | Not started | | |
| T11 | Not started | | |

## 9. How to work one step

Use the procedure and checklist in section 7 of the Loop guide for every step. The additions below apply to steps in this guide.

Extra checks to run:

```shell
pytest tests/unit/lessons tests/unit/gateway tests/unit/consolidation -q
pytest tests/unit/cli/test_cli_speed_regression.py -q
python scripts/benchmarks/gateway_overhead.py        # after any change under gateway/ or lessons/selection/
```

Extra checklist items:

- [ ] The gateway still fails open: the timeout and exception tests pass (R19)
- [ ] No code path edits the `tools` array of a request (R20)
- [ ] No lesson can become active without a `verified` or `approved` event (R21)
- [ ] No model call rewrites more than one lesson (R22)
- [ ] No delete of lesson data; archive only (R23)
- [ ] Holdout probes are excluded from every dataset built in this step (R24)
- [ ] No training row contains `<resurgo_lessons>` (R25)
- [ ] User-scoped and session-scoped lessons are excluded from consolidation (R26)
- [ ] Nothing imported by the selector, renderer or injector loads `torch`
- [ ] Gateway overhead has not grown beyond the recorded baseline

## 10. Measuring that it works

These numbers are the product's evidence. Each has a home in the code and a place in the status table.

| Measure | Definition | Source |
|---|---|---|
| Time to learn | From feedback received to lesson on probation | Lesson events |
| Fix rate | Share of source failures that pass with the lesson | Fix check (T5.3) |
| Project-level lift | Grade difference between requests with lessons and the no-lesson holdout | T6.3 |
| Repeat-mistake rate | Share of new failures that an active lesson should have prevented | T6.6 |
| Gateway overhead | Added latency at the median and the 99th percentile | T3.11 |
| Lesson tokens per request | Tokens added by the lessons block | Trace metadata |
| Retention | Share of consolidated lessons whose holdout probes pass with the lesson withheld | Unload gate (T8.3) |
| Forgetting | Share of previously retained lessons that no longer pass | Unload gate (T8.3) |
| Carry-over | Share of lessons retained after a base-model change | Migration report (T9.4) |

## 11. Future parts and their extension points

| Future part | Attaches at | What it implements |
|---|---|---|
| Other API formats (Anthropic Messages, OpenAI Responses) | `gateway/handlers/` | One handler that converts to and from the internal request form and reuses selection, injection and recording |
| Non-OpenAI upstreams | `gateway/upstream.py` | One adapter per provider |
| Vector database retrieval | `LESSON_RETRIEVER` registry type | `BaseRetriever` |
| Database-backed lesson store | `LESSON_STORE` registry type | `BaseLessonStore` |
| Lessons that are tools or code, not text | `LessonKind` plus a renderer | A new kind and its rendering and verification rules |
| Shadow and canary traffic for a candidate model | `gateway/` routing | A route policy; recording already tags the model version |
| In-process middleware for applications that cannot use a proxy | `lessons/injection.py` is already a pure function | A thin client distribution (decision D1 of the Loop guide) |
| Reinforcement learning during consolidation | `consolidation/data_builder.py` and the trainer choice | RL task rows for lessons with a verifiable reward |
| Review interface for lessons | Reads `BaseLessonStore`; writes through the same approve and reject functions as the CLI | No change to the stores |
| Learned graders, cross-project lesson sharing | Phase 10 and 11 of the Loop guide | Behind their own flags |

The on-disk formats carry `schema_version`, and the event logs are the source of truth, so any of these can be added without migrating what exists.

## 12. Risks and open decisions

### 12.1 Decisions to make

**D5. Gateway or in-process first.** This guide builds the gateway first because it needs no change to the application beyond a URL and does not require installing Resurgo in the application. The cost is one more network hop and one more service to run. Revisit if early users cannot place a proxy in their request path.

**D6. Lexical or embedding retrieval as the default.** Lexical needs nothing external and is predictable. Embeddings handle rephrasing better and need an embeddings endpoint. Start lexical; decide from the repeat-mistake rate in T6.6.

**D7. Who may approve.** The auto-approve policy in T5.6 decides how much runs without a person. A conservative start: only operator and reviewer trust auto-activates, and only at agent scope.

**D8. Verification cost.** Each candidate lesson costs model calls for the fix and harm checks. Set the per-hour budget in T5.7 from real usage, and decide whether the harm-check sample can be shared across candidates verified in the same batch.

**D9. Default placement.** Decide between `system_suffix` and `last_user_prefix` from the cache measurement in T3.12.

### 12.2 Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Consolidation does not retain lessons on held-out phrasing | The slow path does not deliver; cost never falls | Spike S2 before building it; partial acceptance (T8.4); fast path remains fully useful alone |
| Lessons generalize too little or too much | Lookup-table behavior, or wrong answers in nearby cases | Variation and boundary probes (T5.2); spike S1 |
| Memory poisoning | An attacker steers the agent through feedback | Section 5.9; R20, R21; poisoning test set in CI (T11.1) |
| Too many lessons lower quality | More context, worse answers | Minimum relevance score and budget (T2.4); project-level holdout (T6.3); consolidation |
| Gateway becomes a point of failure | The application is down when Resurgo is | Fail-open (R19); failure and load tests (T11.3, T11.4) |
| Grader is wrong | Bad lessons pass verification; the unload gate passes when it should not | Grader calibration (Loop P3.6); human approval for wide scope; a second grader in the gate |
| Lessons conflict with weights after consolidation | Inconsistent behavior | The "student plus" arm of the unload gate (T8.3) |
| A consolidated lesson turns out to be wrong | It cannot be removed until the next run | Counter-lesson now, retrain from base without it (T8.8); training from base by default (T8.1) |
| Personal data in lessons or weights | Privacy exposure | Redaction on every write path; R26; deletion procedure (T11.7) |
| Research in this area moves | A better consolidation method appears | Consolidation is behind one interface (`data_builder`, trainer choice, unload gate); the gate, not the method, defines success |

## 13. References

The other two guides: [BACKTEST_GUIDE.md](BACKTEST_GUIDE.md) (shared component paths in its section 2; rules R15 to R18 in its section 4) and [CONTINUAL_LEARNING_GUIDE.md](CONTINUAL_LEARNING_GUIDE.md) (rules R1 to R14 in its section 3; the working procedure in its section 7).

Repository files this guide relies on, in addition to those listed in section 10 of the Loop guide:

- Engine builder and inference entry point: [src/resurgo/builders/inference_engines.py](src/resurgo/builders/inference_engines.py), [src/resurgo/infer.py](src/resurgo/infer.py)
- Guided decoding: [src/resurgo/core/configs/params/guided_decoding_params.py](src/resurgo/core/configs/params/guided_decoding_params.py)
- Dataset mixing: [src/resurgo/core/configs/params/data_params.py](src/resurgo/core/configs/params/data_params.py)
- Adapter loading and vLLM serve arguments: [src/resurgo/core/configs/params/model_params.py](src/resurgo/core/configs/params/model_params.py), [src/resurgo/inference/vllm_inference_engine.py](src/resurgo/inference/vllm_inference_engine.py)
- Tool parameters: [src/resurgo/core/configs/params/tool_params.py](src/resurgo/core/configs/params/tool_params.py)
- Synthesis config: [src/resurgo/core/configs/synthesis_config.py](src/resurgo/core/configs/synthesis_config.py)
- Import-weight guard test: [tests/unit/cli/test_cli_speed_regression.py](tests/unit/cli/test_cli_speed_regression.py)

External sources, read on 2026-11-21:

- Agentic Context Engineering: evolving lesson playbooks in the prompt; lesson entries with ids and helpful and harmful counters; incremental updates merged by deterministic logic; the "context collapse" and "brevity bias" failures. <https://arxiv.org/abs/2510.04618>
- Memory Depth, Not Memory Access: selective consolidation of agent memory into a LoRA adapter, tested after the working context is cleared. Synthetic benchmark, small models, single author; states that forgetting and delete or update validity are not solved and that training against a memory was unstable. <https://arxiv.org/abs/2606.26806>
- Memory-Centric Continual Learning for AI Agents: a framework paper recommending validation-gated updates, restricted update scope, links from abstractions to their supporting episodes, and reversible suppression in place of deletion. <https://arxiv.org/abs/2610.29357>
- OWASP, memory as an attack surface: <https://genai.owasp.org/2026/05/13/memory-is-a-feature-it-is-also-an-attack-surface/>
- OpenAI cookbook on prompt caching: <https://developers.openai.com/cookbook/examples/prompt_caching_201>
- Fireworks prompt caching guide: <https://docs.fireworks.ai/guides/prompt-caching>

The papers were read through a summarizing tool, in part from extracted summaries, and the OWASP and caching points come from search summaries. Read the primary pages before relying on a specific detail. Anthropic's own prompt-caching documentation was not read; check it before implementing cache-aware placement for Anthropic models.
