# Backtesting (experimental)

Backtesting answers one question with evidence: can an AI do a specific piece of
work as well as the people who do it now? It uses work your team has already
finished. Each finished case records what the person saw, what they decided and,
often, what happened afterwards. Resurgo turns those records into an exam, runs
models through it, and compares their answers with the human decisions and the
real outcomes.

The commands are experimental and hidden by default. Enable them with:

```bash
export RESURGO_ENABLE_EXPERIMENTAL_FEATURES=1
```

The design and the full roadmap are in `BACKTEST_GUIDE.md` at the repository
root.

## Describe the work: the work spec

A work spec is a YAML file that says where the records are, what each column
means, what a decision looks like, and how a record becomes a prompt. The example
at `configs/examples/backtest_claims/work_spec.yaml` uses synthetic insurance
claims.

Every column gets a role:

| Role | Meaning | How many |
|---|---|---|
| `id` | Identifier of the record | exactly one |
| `time` | When the worker decided | exactly one |
| `input` | Something the worker could see when deciding | at least one |
| `decision` | What the worker decided | exactly one |
| `outcome` | What happened later that shows whether the decision was right | any |
| `outcome_time` | When the outcome became known | at most one |
| `worker` | Who decided; replaced by a pseudonym | at most one |
| `case` | Groups repeat handling of one case; replaced by a pseudonym | at most one |
| `stratum` | A segment for breaking results down, such as product or region | any |
| `ignore` | Not used; also the role of unlisted columns | any |

Prompt templates may only name `input` fields, plus `{instructions}` in the
system template for the procedure file. The config is rejected otherwise, so a
model can never see the decision, the outcome, or the identity of the worker.

An input that was added to the case later, such as a note written after the
decision, can declare `available_at_field`: the column holding when the value
became known. The importer drops the value from any record where that time is
after the decision time, and reports the drop.

## Import the records

Identities are replaced by keyed pseudonyms. Set a secret key once per project
and keep it the same for every import, so pseudonyms stay linkable:

```bash
export RESURGO_PSEUDONYM_KEY="$(openssl rand -hex 32)"
resurgo backtest records import -c configs/examples/backtest_claims/work_spec.yaml
```

The import:

- reads CSV and TSV with every column as text, so identifiers keep leading zeros
  and only an empty cell counts as missing; JSON Lines, JSON, Parquet, Excel and
  Hugging Face datasets are also supported;
- converts every timestamp to UTC, reading timestamps without an offset in
  `records.timezone`;
- rejects rows without an id, a decision time or a decision, and counts each
  reason;
- redacts e-mail addresses, payment card numbers and API keys from every stored
  value by default (see `privacy.redaction`);
- never stores the same record twice, so running it again adds nothing. A source
  row whose content changed since it was stored is reported, not overwritten.

Records are stored under `output/workspace/<project>/records/`. The default
location is ignored by git, and Resurgo refuses a workspace inside a git work
tree that git does not ignore, so records are not committed by accident.

## Check the data

```bash
resurgo backtest records profile -c configs/examples/backtest_claims/work_spec.yaml
```

The profile reports the record count and period, missing inputs, inputs dropped
because they were not known at decision time, the decision distribution, the
share of decisions with a known outcome, decision values whose correctness can
rarely or never be checked, cases handled more than once, and the rejections of
the last import. On the example data it reports the three planted problems: an
adjuster note added after the decision, a record without a decision time, and
`escalate` decisions that never get an outcome.

## Build an exam

```bash
resurgo backtest exam build -c configs/examples/backtest_claims/work_spec.yaml --exam-id claims-2025
resurgo backtest exam show -c configs/examples/backtest_claims/work_spec.yaml --exam-id claims-2025
```

An exam is a frozen set of tasks, one per usable record. Each task holds the
prompt a candidate will answer, the human decision, and a reference to compare
with. The reference depends on the outcome rules of the work spec:

| Reference quality | When | Reference |
|---|---|---|
| `validated` | The outcome confirmed the human decision | The human decision |
| `corrected` | The outcome overturned it and a corrected decision is recorded | The corrected decision |
| `overturned` | The outcome overturned it and no corrected decision is recorded | None; counts only toward agreement with the team |
| `unvalidated` | No confirming or overturning outcome | The human decision |

Tasks are split by time into four consecutive periods: `train` (oldest),
`calibration`, `open` and `sealed` (newest). The default shares are 60, 10, 15
and 15 percent; set `exam.split` to change them or to cut at fixed dates. All
records of one case go into the same split. Use `open` while improving a
candidate; the final verdict comes from `sealed`, whose tasks `exam show` does
not print unless you pass `--allow-sealed`.

The build protects the results:

- a scored task whose inputs are identical to a training task's is removed from
  the scored splits (`exam.duplicate_inputs: drop`, or `fail` to stop instead),
  and near duplicates are reported;
- a prompt that contains its own decision or outcome text stops the build
  (`exam.prompt_leak: fail`), because a free-text input probably records the
  answer; `drop` and `warn` are also available;
- strata with fewer tasks than `exam.split.min_tasks_per_stratum` are reported,
  and later reports show their counts without rates.

The exam is written atomically under `output/workspace/<project>/exams/<exam id>/`
and its files are read-only. The manifest records how the exam was built and a
hash of every task file; loading an exam whose files changed fails. To change an
exam, build a new one: an exam id can be used only once, and the new exam names
the previous one as its parent. The same records and work spec always produce
the same content hash.

## Grade answers

A grader turns an answer into a score between 0 and 1 and decides whether it
passes. Graders are described in a small YAML file, such as
`configs/examples/backtest_claims/grader.yaml`:

```yaml
grader:
  id: claims_exact
  type: exact_match
  version: "1"
```

| Type | Use it for | Score |
|---|---|---|
| `exact_match` | `choice` decisions | 1 if the decision equals the reference, else 0 |
| `field_match` | `json` decisions | Weighted share of fields equal to the reference; numbers can match within a tolerance |
| `reward_function` | Anything a registered reward function checks, such as `sql_execution_match` for SQL | The function's output, rescaled with `score_min` and `score_max` |
| `judge` | `text` decisions | The judgment of a Resurgo judge config (simple, rubric or rule-based) |
| `composite` | Several checks at once | Weighted mean of its `components` |

Before grading, an answer is parsed into a decision of the work spec's type:
reasoning blocks are removed, then a `choice` answer must name exactly one label,
a `json` answer must contain a JSON value that satisfies the schema, and a `sql`
answer's query is taken from its last code block. An answer that cannot be parsed
scores 0 and is counted as a parse failure, separately from wrong answers.

A grader that cannot grade an item, for example because a judge model is
unavailable or the item has no reference, returns a failed result rather than a
score of 0, so an outage never looks like a bad answer. Change a grader's
`version` whenever its settings change, so grades made under different settings
are never mixed.

To check a grader against expert judgment, compare its pass decisions with
expert labels using `resurgo.graders.calibrate`, which reports accuracy and
Cohen's kappa.
