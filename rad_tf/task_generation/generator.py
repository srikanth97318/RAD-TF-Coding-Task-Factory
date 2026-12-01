from __future__ import annotations

import json
import random
import subprocess
import tempfile
from pathlib import Path
from typing import Callable

from rad_tf.discovery.engine import CANDIDATES

BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
REPOSITORY_URL = "https://github.com/pallets/click"


TEST_FEATURES: dict[str, str] = {
    "CLICK-P3-001": '''import click
from click.testing import CliRunner


def test_output_events_preserve_interleaved_order():
    @click.command()
    def cli():
        click.echo("out-1")
        click.echo("err-1", err=True)
        click.echo("out-2")

    result = CliRunner().invoke(cli)
    assert result.output_events == (
        click.testing.OutputEvent("stdout", "out-1\\n", 0),
        click.testing.OutputEvent("stderr", "err-1\\n", 1),
        click.testing.OutputEvent("stdout", "out-2\\n", 2),
    )


def test_output_events_empty_output():
    @click.command()
    def cli():
        return None

    assert CliRunner().invoke(cli).output_events == ()
''',
    "CLICK-P3-002": '''import click
from click.testing import CliRunner


def test_parameter_resolution_trace_commandline():
    @click.command()
    @click.option("--count", type=int, default=3)
    def cli(count):
        trace = click.get_current_context().parameter_resolution_trace
        assert trace["count"]["source"] == "COMMANDLINE"
        assert trace["count"]["processed_value"] == 5

    assert CliRunner().invoke(cli, ["--count", "5"]).exit_code == 0


def test_parameter_resolution_trace_default_map():
    @click.command()
    @click.option("--name", default="base")
    def cli(name):
        trace = click.get_current_context().get_parameter_resolution_trace()
        assert trace["name"]["source"] == "DEFAULT_MAP"
        assert trace["name"]["processed_value"] == "mapped"

    assert CliRunner().invoke(cli, default_map={"name": "mapped"}).exit_code == 0
''',
    "CLICK-P3-003": '''from click.shell_completion import CompletionItem, sort_completions


def test_completion_priority_stable_sort():
    items = [
        CompletionItem("low", priority=-1),
        CompletionItem("high", priority=10),
        CompletionItem("tie-a", priority=3),
        CompletionItem("tie-b", priority=3),
    ]
    assert [item.value for item in sort_completions(items)] == [
        "high", "tie-a", "tie-b", "low",
    ]


def test_completion_priority_invalid_type():
    try:
        CompletionItem("bad", priority="high")
    except TypeError:
        return
    raise AssertionError("invalid priority should raise TypeError")
''',
    "CLICK-P3-004": '''import click
from click.exceptions import UsageError


def test_prompt_max_retries_stops_after_limit():
    def validator(value):
        raise UsageError("invalid")

    try:
        click.prompt("Value", value_proc=validator, max_retries=1)
    except UsageError as exc:
        assert exc.message == "Maximum prompt retries exceeded"
        return
    raise AssertionError("prompt retries should raise at the limit")


def test_prompt_max_retries_rejects_negative():
    try:
        click.prompt("Value", max_retries=-1)
    except ValueError:
        return
    raise AssertionError("negative max_retries should raise ValueError")
''',
    "CLICK-P3-005": '''import click


def test_progress_snapshot_known_length():
    bar = click.progressbar(range(4), length=4, hidden=True)
    with bar:
        for item in bar:
            if item == 2:
                snapshot = bar.snapshot()
                assert snapshot["pos"] == 2
                assert snapshot["percentage"] == 50.0
                assert snapshot["finished"] is False


def test_progress_snapshot_unknown_length():
    bar = click.progressbar((item for item in [1, 2]), hidden=True)
    snapshot = bar.snapshot()
    assert snapshot["length"] is None
    assert snapshot["percentage"] is None
''',
    "CLICK-P3-006": '''import click


def test_to_info_dict_includes_metadata_snapshot():
    cli = click.Command("demo")
    with click.Context(cli) as ctx:
        ctx.meta["demo"] = {"version": 1}
        info = ctx.to_info_dict(include_meta=True)
        assert info["meta"] == {"demo": {"version": 1}}
        info["meta"]["demo"]["version"] = 2
        assert ctx.meta["demo"]["version"] == 1


def test_to_info_dict_default_shape_is_unchanged():
    cli = click.Command("demo")
    with click.Context(cli) as ctx:
        ctx.meta["demo"] = True
        assert "meta" not in ctx.to_info_dict()
''',
}


TEST_REGRESSIONS: dict[str, str] = {
    "CLICK-P3-001": '''import click
from click.testing import CliRunner


def test_existing_output_stdout_stderr():
    @click.command()
    def cli():
        click.echo("out")
        click.echo("err", err=True)

    result = CliRunner().invoke(cli)
    assert result.stdout == "out\\n"
    assert result.stderr == "err\\n"
''',
    "CLICK-P3-002": '''import click
from click.testing import CliRunner


def test_existing_context_parameter_source():
    @click.command()
    @click.option("--value", default="d")
    def cli(value):
        assert click.get_current_context().get_parameter_source("value").name == "COMMANDLINE"

    assert CliRunner().invoke(cli, ["--value", "x"]).exit_code == 0
''',
    "CLICK-P3-003": '''from click.shell_completion import CompletionItem


def test_completion_item_existing_fields():
    item = CompletionItem("name", type="plain", help="description")
    assert item.value == "name"
    assert item.type == "plain"
    assert item.help == "description"
''',
    "CLICK-P3-004": '''import click
from click.testing import CliRunner


def test_existing_prompt_default():
    @click.command()
    def cli():
        click.echo(click.prompt("Value", default="ok"))

    result = CliRunner().invoke(cli, input="\\n")
    assert result.exit_code == 0
''',
    "CLICK-P3-005": '''import click
import io


def test_existing_progressbar_hidden():
    output = io.StringIO()
    with click.progressbar([1, 2], hidden=True, file=output) as bar:
        assert list(bar) == [1, 2]
''',
    "CLICK-P3-006": '''import click


def test_existing_to_info_dict_shape():
    cli = click.Command("demo")
    with click.Context(cli) as ctx:
        info = ctx.to_info_dict()
        assert info["command"]["name"] == "demo"
        assert "meta" not in info
''',
}


def _replace_once(text: str, old: str, new: str, source: str) -> str:
    if old not in text:
        raise RuntimeError(f"Cannot locate patch anchor in {source}")
    return text.replace(old, new, 1)


def implement_001(worktree: Path) -> None:
    path = worktree / "src/click/testing.py"
    text = path.read_text(encoding="utf-8")
    text = _replace_once(
        text,
        "ExceptionInfo: t.TypeAlias = tuple[type[BaseException], BaseException, TracebackType]\n",
        "ExceptionInfo: t.TypeAlias = tuple[type[BaseException], BaseException, TracebackType]\n\n\nclass OutputEvent(t.NamedTuple):\n    stream: str\n    text: str\n    index: int\n",
        str(path),
    )
    text = _replace_once(
        text,
        '    copy_to: io.BytesIO\n\n    def __init__(self, copy_to: io.BytesIO) -> None:\n        super().__init__()\n        self.copy_to = copy_to\n',
        '    copy_to: io.BytesIO\n    stream_name: str\n    event_sink: "StreamMixer | None"\n\n    def __init__(self, copy_to: io.BytesIO, stream_name: str = "", event_sink: "StreamMixer | None" = None) -> None:\n        super().__init__()\n        self.copy_to = copy_to\n        self.stream_name = stream_name\n        self.event_sink = event_sink\n',
        str(path),
    )
    text = _replace_once(
        text,
        "    def write(self, b: ReadableBuffer) -> int:\n        self.copy_to.write(b)\n",
        '    def write(self, b: ReadableBuffer) -> int:\n        if self.stream_name and self.event_sink is not None:\n            text = bytes(b).decode("utf-8", "replace")\n            self.event_sink.events.append(OutputEvent(self.stream_name, text, len(self.event_sink.events)))\n        self.copy_to.write(b)\n',
        str(path),
    )
    text = _replace_once(
        text,
        "    stderr: BytesIOCopy\n",
        "    stderr: BytesIOCopy\n    events: list[OutputEvent]\n",
        str(path),
    )
    text = _replace_once(
        text,
        "        self.output = io.BytesIO()\n        self.stdout = BytesIOCopy(copy_to=self.output)\n        self.stderr = BytesIOCopy(copy_to=self.output)\n",
        "        self.output = io.BytesIO()\n        self.events = []\n        self.stdout = BytesIOCopy(copy_to=self.output, stream_name=\"stdout\", event_sink=self)\n        self.stderr = BytesIOCopy(copy_to=self.output, stream_name=\"stderr\", event_sink=self)\n",
        str(path),
    )
    text = _replace_once(
        text,
        "    exc_info: ExceptionInfo | None\n",
        "    exc_info: ExceptionInfo | None\n    output_events: tuple[OutputEvent, ...]\n",
        str(path),
    )
    text = _replace_once(
        text,
        "        exc_info: ExceptionInfo | None = None,\n    ) -> None:\n",
        "        exc_info: ExceptionInfo | None = None,\n        output_events: cabc.Iterable[OutputEvent] = (),\n    ) -> None:\n",
        str(path),
    )
    text = _replace_once(
        text,
        "        self.exc_info = exc_info\n",
        "        self.exc_info = exc_info\n        self.output_events = tuple(output_events)\n",
        str(path),
    )
    text = _replace_once(
        text,
        "                output = outstreams[2].getvalue()\n",
        "                output = outstreams[2].getvalue()\n                event_sink = getattr(outstreams[0], \"event_sink\", None)\n                output_events = getattr(event_sink, \"events\", ())\n",
        str(path),
    )
    text = _replace_once(
        text,
        "            exc_info=exc_info,  # type: ignore\n        )\n",
        "            exc_info=exc_info,  # type: ignore\n            output_events=output_events,\n        )\n",
        str(path),
    )
    path.write_text(text, encoding="utf-8")


def implement_002(worktree: Path) -> None:
    path = worktree / "src/click/core.py"
    text = path.read_text(encoding="utf-8")
    anchor = "        return self._parameter_source.get(name)\n"
    new = anchor + '''
    def get_parameter_resolution_trace(self) -> dict[str, dict[str, object]]:
        """Return an independent snapshot of parameter source and processed values."""
        trace: dict[str, dict[str, object]] = {}
        for name, value in sorted(self.params.items()):
            source = self._parameter_source.get(name)
            trace[name] = {
                "name": name,
                "source": source.name if source is not None else None,
                "raw_value": value,
                "processed_value": value,
                "stage": "processed",
            }
        return trace

    @property
    def parameter_resolution_trace(self) -> dict[str, dict[str, object]]:
        """Read-only parameter-resolution snapshot for this context."""
        return self.get_parameter_resolution_trace()
'''
    text = _replace_once(text, anchor, new, str(path))
    path.write_text(text, encoding="utf-8")


def implement_003(worktree: Path) -> None:
    path = worktree / "src/click/shell_completion.py"
    text = path.read_text(encoding="utf-8")
    text = _replace_once(
        text,
        '    __slots__ = ("value", "type", "help", "_info")\n',
        '    __slots__ = ("value", "type", "help", "priority", "_info")\n',
        str(path),
    )
    text = _replace_once(
        text,
        '        help: str | None = None,\n        **kwargs: t.Any,\n',
        '        help: str | None = None,\n        priority: int | float = 0,\n        **kwargs: t.Any,\n',
        str(path),
    )
    text = _replace_once(
        text,
        '        self.help = help\n        self._info = kwargs\n',
        '        self.help = help\n        if isinstance(priority, bool) or not isinstance(priority, (int, float)):\n            raise TypeError("priority must be a number")\n        self.priority = priority\n        self._info = kwargs\n',
        str(path),
    )
    text = _replace_once(
        text,
        '    def __getattr__(self, name: str) -> t.Any:\n        return self._info.get(name)\n',
        '    def __getattr__(self, name: str) -> t.Any:\n        return self._info.get(name)\n\n\ndef sort_completions(items: t.Iterable[CompletionItem[t.Any]]) -> list[CompletionItem[t.Any]]:\n    """Return a stable copy sorted by descending completion priority."""\n    return sorted(items, key=lambda item: item.priority, reverse=True)\n',
        str(path),
    )
    text = _replace_once(
        text,
        '        completions = self.get_completions(args, incomplete)\n',
        '        completions = sort_completions(self.get_completions(args, incomplete))\n',
        str(path),
    )
    path.write_text(text, encoding="utf-8")


def implement_004(worktree: Path) -> None:
    path = worktree / "src/click/termui.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        "    show_choices: bool = True,\n) -> V:",
        "    show_choices: bool = True,\n    max_retries: int | None = None,\n) -> V:",
    )
    text = _replace_once(
        text,
        '    if value_proc is None:\n        value_proc = convert_type(type, default)\n',
        '    if max_retries is not None:\n        if isinstance(max_retries, bool) or not isinstance(max_retries, int):\n            raise TypeError("max_retries must be an integer or None")\n        if max_retries < 0:\n            raise ValueError("max_retries must be non-negative")\n\n    retries = 0\n    if value_proc is None:\n        value_proc = convert_type(type, default)\n',
        str(path),
    )
    text = _replace_once(
        text,
        '            echo(_("Error: {message}").format(message=message), err=err)\n            continue\n',
        '            echo(_("Error: {message}").format(message=message), err=err)\n            if max_retries is not None:\n                if retries >= max_retries:\n                    raise UsageError(_("Maximum prompt retries exceeded")) from e\n                retries += 1\n            continue\n',
        str(path),
    )
    path.write_text(text, encoding="utf-8")


def implement_005(worktree: Path) -> None:
    path = worktree / "src/click/_termui_impl.py"
    text = path.read_text(encoding="utf-8")
    anchor = "    @property\n    def time_per_iteration(self) -> float:\n"
    method = '''    def snapshot(self) -> dict[str, object]:
        """Return a read-only summary of the current progress state."""
        percentage = None if self.length is None else round(self.pct * 100.0, 6)
        return {
            "pos": self.pos,
            "length": self.length,
            "percentage": percentage,
            "elapsed": max(0.0, time.time() - self.start),
            "finished": self.finished,
        }

    @property
    def progress_snapshot(self) -> dict[str, object]:
        return self.snapshot()

'''
    text = _replace_once(text, anchor, method + anchor, str(path))
    path.write_text(text, encoding="utf-8")


def implement_006(worktree: Path) -> None:
    path = worktree / "src/click/core.py"
    text = path.read_text(encoding="utf-8")
    text = _replace_once(
        text,
        "    def to_info_dict(self) -> dict[str, t.Any]:\n",
        "    def to_info_dict(self, include_meta: bool = False) -> dict[str, t.Any]:\n",
        str(path),
    )
    text = _replace_once(
        text,
        '        return {\n            "command": self.command.to_info_dict(self),\n            "info_name": self.info_name,\n            "allow_extra_args": self.allow_extra_args,\n            "allow_interspersed_args": self.allow_interspersed_args,\n            "ignore_unknown_options": self.ignore_unknown_options,\n            "auto_envvar_prefix": self.auto_envvar_prefix,\n        }\n',
        '        info = {\n            "command": self.command.to_info_dict(self),\n            "info_name": self.info_name,\n            "allow_extra_args": self.allow_extra_args,\n            "allow_interspersed_args": self.allow_interspersed_args,\n            "ignore_unknown_options": self.ignore_unknown_options,\n            "auto_envvar_prefix": self.auto_envvar_prefix,\n        }\n        if include_meta:\n            info["meta"] = copy.deepcopy(self.meta)\n        return info\n',
        str(path),
    )
    text = _replace_once(text, "import collections.abc as cabc\n", "import collections.abc as cabc\nimport copy\n", str(path))
    path.write_text(text, encoding="utf-8")


IMPLEMENTATIONS: dict[str, Callable[[Path], None]] = {
    "CLICK-P3-001": implement_001,
    "CLICK-P3-002": implement_002,
    "CLICK-P3-003": implement_003,
    "CLICK-P3-004": implement_004,
    "CLICK-P3-005": implement_005,
    "CLICK-P3-006": implement_006,
}


def select_candidates(candidate: str | None, count: int, seed: int) -> list[dict]:
    if count < 1:
        raise ValueError("--count must be at least 1")
    by_id = {item["task_id"]: item for item in CANDIDATES}
    if candidate:
        match = by_id.get(candidate)
        if match is None:
            matches = [
                item for item in CANDIDATES
                if candidate.lower() in item["task_id"].lower()
                or candidate.lower() in item["problem_statement"].lower()
            ]
            if len(matches) == 1:
                match = matches[0]
            elif not matches:
                raise ValueError(f"Unknown candidate: {candidate}")
            else:
                raise ValueError(f"Ambiguous candidate: {candidate}")
        if count != 1:
            raise ValueError("--candidate and --count > 1 cannot be combined")
        return [match]
    choices = list(CANDIDATES)
    random.Random(seed).shuffle(choices)
    return choices[:count]


def build_instruction(candidate: dict) -> str:
    affected = ", ".join(f"`{item}`" for item in candidate["affected_modules"])
    symbols = ", ".join(f"`{item}`" for item in candidate["affected_symbols"])
    acceptance = "\n".join(f"- {item}" for item in candidate["edge_cases"])
    return f"""# {candidate['problem_statement']}

## Feature objective

Implement the repository-grounded feature described below for the pinned Click repository.

## Existing repository context

- Repository: https://github.com/pallets/click
- Base commit: `{BASE_COMMIT}`
- Affected modules: {affected}
- Affected symbols: {symbols}

## Required behavior

{candidate['expected_behavior']}

## Acceptance criteria

- The feature behaves according to the required behavior.
- Existing public behavior remains compatible.
- Normal, boundary, and invalid inputs are covered.
- The implementation is deterministic and requires no network access or credentials.

## Input/output expectations

""" + "\n".join(f"- {item}" for item in candidate["input_output_patterns"]) + f"""

## Edge cases

{acceptance}

## Compatibility requirements

- Preserve existing Click public behavior outside the requested feature.
- Use only the pinned base repository and its existing dependencies.
- Do not introduce network or credential requirements.

## Constraints

- Do not alter files outside the affected implementation scope.
- Do not inspect or copy a hidden reference solution.
- Use Click's native pytest testing patterns.

## Observable behavior

The independent feature tests must fail on the base commit and pass after the implementation. Regression tests must pass in both states.
"""


def task_package_name(candidate: dict) -> str:
    suffix = candidate["task_id"].rsplit("-", 1)[-1]
    return f"task_{suffix}"


def write_dockerfile(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "FROM python:3.14-slim\n"
        "RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*\n"
        "RUN git clone https://github.com/pallets/click.git /app/click \\\n"
        "    && git -C /app/click checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1\n"
        "WORKDIR /app/click\n"
        "RUN python -m pip install --upgrade pip \\\n"
        "    && python -m pip install pytest==9.2.0 \\\n"
        "    && python -m pip install -e .\n",
        encoding="utf-8",
    )


def write_task_toml(path: Path, candidate: dict) -> None:
    slug = candidate["feature_domain"].replace("_", "-")
    name = f"rad-tf/click-{slug}-{candidate['task_id'].rsplit('-', 1)[-1]}"
    path.write_text(
        'schema_version = "1.4"\n\n'
        "[task]\n"
        f'name = "{name}"\n'
        'version = "1.0.0"\n'
        f'description = "{candidate["problem_statement"]}"\n'
        'authors = [{ name = "RAD-TF" }]\n'
        f'keywords = ["python", "click", "{candidate["feature_domain"]}", "feature"]\n\n'
        "[metadata]\n"
        f'repository_url = "{REPOSITORY_URL}"\n'
        f'base_commit = "{BASE_COMMIT}"\n'
        'tag = "8.5.1"\n'
        'license = "BSD-3-Clause"\n'
        'license_source = "target_repositories/click/LICENSE.txt"\n'
        'language = "Python"\n'
        'test_framework = "pytest"\n\n'
        "[verifier]\n"
        "timeout_sec = 900.0\n"
        'network_mode = "no-network"\n\n'
        "[agent]\n"
        "timeout_sec = 900.0\n"
        'network_mode = "no-network"\n\n'
        "[environment]\n"
        "build_timeout_sec = 600.0\n"
        'os = "linux"\n'
        'network_mode = "no-network"\n'
        'workdir = "/app/click"\n',
        encoding="utf-8",
    )


def run_pytest(worktree: Path, test_file: str) -> subprocess.CompletedProcess[str]:
    env = {**__import__("os").environ, "PYTHONPATH": str(worktree / "src")}
    return subprocess.run(
        ["python", "-m", "pytest", "-q", test_file],
        cwd=worktree,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def validate_candidate_package(worktree: Path, output: Path, candidate: dict) -> dict:
    feature = TEST_FEATURES[candidate["task_id"]]
    regression = TEST_REGRESSIONS[candidate["task_id"]]
    (worktree / "test_feature.py").write_text(feature, encoding="utf-8")
    (worktree / "test_regression.py").write_text(regression, encoding="utf-8")

    base_feature = run_pytest(worktree, "test_feature.py")
    base_regression = run_pytest(worktree, "test_regression.py")
    if base_feature.returncode == 0:
        raise RuntimeError(f"{candidate['task_id']} feature tests unexpectedly pass on the base")
    if base_regression.returncode != 0:
        raise RuntimeError(f"{candidate['task_id']} regression tests fail on the base")

    IMPLEMENTATIONS[candidate["task_id"]](worktree)
    patch = subprocess.run(
        ["git", "-C", str(worktree), "diff", "--", "src/click"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    if not patch.strip():
        raise RuntimeError(f"{candidate['task_id']} produced no reference patch")

    reference_feature = run_pytest(worktree, "test_feature.py")
    reference_regression = run_pytest(worktree, "test_regression.py")
    if reference_feature.returncode != 0:
        raise RuntimeError(f"{candidate['task_id']} feature tests fail after reference implementation")
    if reference_regression.returncode != 0:
        raise RuntimeError(f"{candidate['task_id']} regression tests fail after reference implementation")

    return {
        "patch": patch,
        "base_feature_exit_code": base_feature.returncode,
        "base_regression_exit_code": base_regression.returncode,
        "reference_feature_exit_code": reference_feature.returncode,
        "reference_regression_exit_code": reference_regression.returncode,
    }


def generate_task_package(
    project_root: str | Path,
    candidate: dict,
    output_dir: str | Path,
    dry_run: bool = False,
) -> dict:
    project_root = Path(project_root)
    output_dir = Path(output_dir)
    package_name = task_package_name(candidate)
    package = output_dir / package_name
    if dry_run:
        return {
            "candidate": candidate["task_id"],
            "package": str(package),
            "package_name": package_name,
            "dry_run": True,
        }
    if package.exists():
        raise FileExistsError(f"Package already exists: {package}")

    package.mkdir(parents=True)
    (package / "solution").mkdir()
    (package / "tests").mkdir()
    (package / "environment").mkdir()

    (package / "instruction.md").write_text(build_instruction(candidate), encoding="utf-8")
    write_task_toml(package / "task.toml", candidate)
    write_dockerfile(package / "environment" / "Dockerfile")

    feature = TEST_FEATURES[candidate["task_id"]]
    regression = TEST_REGRESSIONS[candidate["task_id"]]
    (package / "tests" / "test_feature.py").write_text(feature, encoding="utf-8")
    (package / "tests" / "test_regression.py").write_text(regression, encoding="utf-8")
    feature_names = [
        line.split("(")[0].replace("def ", "")
        for line in feature.splitlines()
        if line.startswith("def test_")
    ]
    regression_names = [
        line.split("(")[0].replace("def ", "")
        for line in regression.splitlines()
        if line.startswith("def test_")
    ]
    (package / "tests" / "fail_to_pass.json").write_text(
        json.dumps([f"tests/test_feature.py::{name}" for name in feature_names], indent=2) + "\n",
        encoding="utf-8",
    )
    (package / "tests" / "pass_to_pass.json").write_text(
        json.dumps([f"tests/test_regression.py::{name}" for name in regression_names], indent=2) + "\n",
        encoding="utf-8",
    )

    (package / "tests" / "test.sh").write_text(
        """#!/usr/bin/env sh
set -eu
cd /app/click
feature_rc=0
python -m pytest -q /tests/test_feature.py || feature_rc=$?
regression_rc=0
python -m pytest -q /tests/test_regression.py || regression_rc=$?
mkdir -p /logs/verifier
if [ "$feature_rc" -eq 0 ] && [ "$regression_rc" -eq 0 ]; then
  printf '1.0\\n' > /logs/verifier/reward.txt
  exit 0
fi
if [ "$feature_rc" -ne 0 ] && [ "$regression_rc" -eq 0 ]; then
  printf '0.0\\n' > /logs/verifier/reward.txt
else
  printf '0.0\\n' > /logs/verifier/reward.txt
fi
exit 1
""",
        encoding="utf-8",
    )
    (package / "solution" / "solve.sh").write_text(
        "#!/usr/bin/env sh\n"
        "set -eu\n"
        "cd /app/click\n"
        "git apply /solution/reference.patch\n",
        encoding="utf-8",
    )
    (package / "tests" / "test.sh").chmod(0o755)
    (package / "solution" / "solve.sh").chmod(0o755)

    target = project_root / "target_repositories" / "click"
    with tempfile.TemporaryDirectory(prefix="rad_tf_generate_") as temp:
        worktree = Path(temp) / "worktree"
        subprocess.run(
            ["git", "-C", str(target), "worktree", "add", "--detach", str(worktree), BASE_COMMIT],
            capture_output=True,
            text=True,
            check=True,
        )
        try:
            result = validate_candidate_package(worktree, package, candidate)
        finally:
            subprocess.run(
                ["git", "-C", str(target), "worktree", "remove", "--force", str(worktree)],
                capture_output=True,
                text=True,
                check=False,
            )

    (package / "solution" / "reference.patch").write_text(result["patch"], encoding="utf-8")

    from rad_tf.task_generation.engine import (
        test_independence,
        validate_manifest,
        validate_package_structure,
        validate_specification,
        validate_task_metadata,
    )

    validation_errors = (
        validate_specification((package / "instruction.md").read_text(encoding="utf-8"))
        + validate_manifest(package)
        + validate_package_structure(package)
        + validate_task_metadata(package)
        + test_independence(package)
    )
    if validation_errors:
        raise RuntimeError(
            f"{candidate['task_id']} generated package failed validation: {validation_errors}"
        )

    return {
        "candidate": candidate["task_id"],
        "package": str(package),
        "package_name": package_name,
        "dry_run": False,
        **result,
    }


def generate_task_packages(
    project_root: str | Path,
    output_dir: str | Path,
    candidate: str | None,
    count: int,
    seed: int,
    dry_run: bool,
) -> dict:
    candidates = select_candidates(candidate, count, seed)
    results = []
    for item in candidates:
        results.append(generate_task_package(project_root, item, output_dir, dry_run=dry_run))
    return {
        "base_commit": BASE_COMMIT,
        "candidate_count": len(results),
        "dry_run": dry_run,
        "packages": results,
    }
