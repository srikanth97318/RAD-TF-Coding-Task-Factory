import click
from click.testing import CliRunner
from click.exceptions import UsageError


def test_prompt_max_retries_stops_after_limit():
    def validator(value):
        raise UsageError("invalid")

    @click.command()
    def cli():
        try:
            click.prompt("Value", value_proc=validator, max_retries=2)
        except UsageError as exc:
            click.echo(exc.message)

    result = CliRunner().invoke(cli, input="bad\nbad\nbad\n")
    assert "Maximum prompt retries exceeded" in result.output


def test_prompt_max_retries_rejects_negative():
    try:
        click.prompt("Value", max_retries=-1)
    except ValueError:
        return
    raise AssertionError("negative max_retries should raise ValueError")
