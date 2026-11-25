# Copyright 2026 - Resurgo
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

"""The ``resurgo backtest`` command group.

Registered by :func:`resurgo.cli.main.get_app` only when experimental features
are enabled (``RESURGO_ENABLE_EXPERIMENTAL_FEATURES=1``). Heavy modules are
imported inside each command so that importing the CLI stays fast.
"""

from typing import Annotated

import typer
from rich.table import Table

import resurgo.cli.cli_utils as cli_utils
from resurgo.utils.logging import logger

_HELP_OPTION_NAMES = {"help_option_names": ["--help", "-h"]}

backtest_app = typer.Typer(
    pretty_exceptions_enable=False,
    context_settings=_HELP_OPTION_NAMES,
    no_args_is_help=True,
    help="Backtest AI on a company's finished human work. Experimental.",
)
records_app = typer.Typer(
    pretty_exceptions_enable=False,
    context_settings=_HELP_OPTION_NAMES,
    no_args_is_help=True,
    help="Import work records and check their quality.",
)
backtest_app.add_typer(records_app, name="records")

_CONFIG_OPTION = typer.Option(
    *cli_utils.CONFIG_FLAGS, help="Path to a work spec YAML file."
)


def _load_work_spec(ctx: typer.Context, config: str):
    """Loads and validates a work spec, applying ``--key value`` overrides."""
    # Delayed imports
    from resurgo.core.configs.work_spec_config import WorkSpecConfig

    # End imports
    overrides = cli_utils.parse_extra_cli_args(ctx)
    path = str(cli_utils.resolve_and_fetch_config(config))
    work_spec = WorkSpecConfig.from_yaml_and_arg_list(path, overrides, logger=logger)
    work_spec.finalize_and_validate()
    return work_spec


def _counts_table(title: str, counts: dict[str, int]) -> Table:
    table = Table(title=title, show_header=True, header_style="bold cyan")
    table.add_column("Item")
    table.add_column("Count", justify="right")
    for key, value in sorted(counts.items()):
        table.add_row(key, str(value))
    return table


@records_app.command("import", context_settings=cli_utils.CONTEXT_ALLOW_EXTRA_ARGS)
def records_import(
    ctx: typer.Context,
    config: Annotated[str, _CONFIG_OPTION],
    limit: Annotated[
        int | None,
        typer.Option("--limit", help="Read at most this many source rows."),
    ] = None,
    level: cli_utils.LOG_LEVEL_TYPE = None,
):
    """Imports the records named in a work spec into its workspace.

    Re-importing the same source adds nothing. Rows that cannot be used and
    inputs that were not known at decision time are counted, not hidden.

    Args:
        ctx: The Typer context object.
        config: Path to the work spec.
        limit: Read at most this many source rows.
        level: The logging level.
    """
    work_spec = _load_work_spec(ctx, config)
    # Delayed imports
    from resurgo.backtest.records import import_records
    from resurgo.utils.workspace import Workspace

    # End imports
    workspace = Workspace.from_params(
        work_spec.workspace, default_project=work_spec.work_spec_id
    )
    with cli_utils.CONSOLE.status("[green]Importing records...[/green]"):
        report = import_records(work_spec, workspace, limit=limit)

    summary = {
        "rows read": report.rows_read,
        "records written": report.records_written,
        "already stored": report.records_already_present,
        "stored copy differs (not updated)": report.records_changed_not_updated,
        "rows rejected": report.rows_rejected,
    }
    cli_utils.CONSOLE.print(_counts_table("Import", summary))
    for title, counts in (
        ("Rejected rows", report.rejected),
        ("Inputs dropped (not known at decision time)", report.dropped_inputs),
        ("Warnings", report.warnings),
        ("Redactions", report.redactions),
    ):
        if counts:
            cli_utils.CONSOLE.print(_counts_table(title, counts))
    cli_utils.CONSOLE.print(
        f"[green]Records stored in "
        f"{workspace.records_dir(work_spec.work_spec_id)}[/green]\n"
        f"Next: resurgo backtest records profile -c {config}"
    )


@records_app.command("profile", context_settings=cli_utils.CONTEXT_ALLOW_EXTRA_ARGS)
def records_profile(
    ctx: typer.Context,
    config: Annotated[str, _CONFIG_OPTION],
    level: cli_utils.LOG_LEVEL_TYPE = None,
):
    """Profiles the stored records of a work spec and lists data problems.

    Args:
        ctx: The Typer context object.
        config: Path to the work spec.
        level: The logging level.
    """
    work_spec = _load_work_spec(ctx, config)
    # Delayed imports
    from resurgo.backtest.records import build_profile
    from resurgo.utils.workspace import Workspace

    # End imports
    workspace = Workspace.from_params(
        work_spec.workspace, default_project=work_spec.work_spec_id
    )
    profile = build_profile(work_spec, workspace)
    first = profile.first_decision_at.date() if profile.first_decision_at else "-"
    last = profile.last_decision_at.date() if profile.last_decision_at else "-"
    cli_utils.CONSOLE.print(
        f"[bold]{profile.record_count}[/bold] records from {first} to {last}; "
        f"{profile.outcome_known_share:.0%} have a known outcome; "
        f"{profile.repeat_cases} cases were handled more than once."
    )
    cli_utils.CONSOLE.print(_counts_table("Decisions", profile.decision_counts))
    if profile.flags:
        cli_utils.CONSOLE.print("[yellow]Problems found:[/yellow]")
        for flag in profile.flags:
            cli_utils.CONSOLE.print(f"  • {flag}")
    cli_utils.CONSOLE.print(
        f"Full profile: {workspace.record_profile_path(work_spec.work_spec_id)}"
    )


exam_app = typer.Typer(
    pretty_exceptions_enable=False,
    context_settings=_HELP_OPTION_NAMES,
    no_args_is_help=True,
    help="Build frozen exams from work records and inspect them.",
)
backtest_app.add_typer(exam_app, name="exam")


@exam_app.command("build", context_settings=cli_utils.CONTEXT_ALLOW_EXTRA_ARGS)
def exam_build(
    ctx: typer.Context,
    config: Annotated[str, _CONFIG_OPTION],
    exam_id: Annotated[
        str | None,
        typer.Option(
            "--exam-id", help="Id of the new exam. Defaults to the work spec and time."
        ),
    ] = None,
    parent_exam_id: Annotated[
        str | None,
        typer.Option(
            "--parent-exam-id",
            help="The exam this one replaces. Defaults to the newest exam of the "
            "same work spec.",
        ),
    ] = None,
    level: cli_utils.LOG_LEVEL_TYPE = None,
):
    """Builds a frozen exam from the stored records of a work spec.

    Args:
        ctx: The Typer context object.
        config: Path to the work spec.
        exam_id: Id of the new exam.
        parent_exam_id: The exam this one replaces.
        level: The logging level.
    """
    work_spec = _load_work_spec(ctx, config)
    # Delayed imports
    from resurgo.backtest.exams import build_exam
    from resurgo.utils.workspace import Workspace

    # End imports
    workspace = Workspace.from_params(
        work_spec.workspace, default_project=work_spec.work_spec_id
    )
    with cli_utils.CONSOLE.status("[green]Building exam...[/green]"):
        result = build_exam(
            work_spec, workspace, exam_id=exam_id, parent_exam_id=parent_exam_id
        )
    _print_manifest(result.manifest)
    cli_utils.CONSOLE.print(
        f"[green]Exam {result.manifest.exam_id} written to "
        f"{workspace.exam_dir(result.manifest.exam_id)}[/green]"
    )


@exam_app.command("show", context_settings=cli_utils.CONTEXT_ALLOW_EXTRA_ARGS)
def exam_show(
    ctx: typer.Context,
    config: Annotated[str, _CONFIG_OPTION],
    exam_id: Annotated[str, typer.Option("--exam-id", help="The exam to show.")],
    split: Annotated[
        str, typer.Option("--split", help="Split to show sample tasks from.")
    ] = "open",
    samples: Annotated[
        int, typer.Option("--samples", help="Number of sample tasks to print.")
    ] = 2,
    allow_sealed: Annotated[
        bool,
        typer.Option(
            "--allow-sealed",
            help="Allow printing sealed tasks. Looking at them while improving a "
            "candidate makes the final verdict less trustworthy.",
        ),
    ] = False,
    level: cli_utils.LOG_LEVEL_TYPE = None,
):
    """Prints an exam's manifest and a few sample tasks.

    Args:
        ctx: The Typer context object.
        config: Path to the work spec.
        exam_id: The exam to show.
        split: Split to show sample tasks from.
        samples: Number of sample tasks to print.
        allow_sealed: Allow printing sealed tasks.
        level: The logging level.
    """
    work_spec = _load_work_spec(ctx, config)
    # Delayed imports
    from resurgo.backtest.exams import load_exam
    from resurgo.core.types.exam import ExamSplit
    from resurgo.utils.workspace import Workspace

    # End imports
    try:
        chosen = ExamSplit(split)
    except ValueError:
        raise typer.BadParameter(
            f"--split must be one of {[s.value for s in ExamSplit]}."
        ) from None
    if chosen == ExamSplit.SEALED and samples > 0 and not allow_sealed:
        raise typer.BadParameter(
            "Sealed tasks are not shown, so the final verdict stays independent of "
            "what you have looked at. Pass --allow-sealed to override."
        )
    workspace = Workspace.from_params(
        work_spec.workspace, default_project=work_spec.work_spec_id
    )
    exam = load_exam(workspace, exam_id)
    _print_manifest(exam.manifest)
    cli_utils.CONSOLE.print(
        f"Sealed split scored {len(exam.sealed_uses())} times so far."
    )
    for task in exam.tasks(chosen)[: max(samples, 0)]:
        cli_utils.section_header(
            f"Task {task.task_id} ({task.reference_quality.value})"
        )
        for message in task.prompt.messages:
            cli_utils.CONSOLE.print(f"[bold]{message.role.value}:[/bold]")
            cli_utils.CONSOLE.print(str(message.content), markup=False)
        cli_utils.CONSOLE.print(
            f"[bold]reference:[/bold] {task.reference!r}   "
            f"[bold]human decision:[/bold] {task.human_decision!r}"
        )


def _print_manifest(manifest) -> None:
    table = Table(title=f"Exam {manifest.exam_id}", header_style="bold cyan")
    table.add_column("Split")
    table.add_column("Tasks", justify="right")
    table.add_column("Reference quality")
    for split, count in manifest.task_counts.items():
        qualities = manifest.reference_quality_counts.get(split, {})
        table.add_row(
            split,
            str(count),
            ", ".join(f"{q}={n}" for q, n in qualities.items()) or "-",
        )
    cli_utils.CONSOLE.print(table)
    if manifest.excluded_counts:
        cli_utils.CONSOLE.print(
            _counts_table("Records left out", manifest.excluded_counts)
        )
    for warning in manifest.warnings:
        cli_utils.CONSOLE.print(f"[yellow]•[/yellow] {warning}")
    cli_utils.CONSOLE.print(f"Content hash: {manifest.content_hash}")
