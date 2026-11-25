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
