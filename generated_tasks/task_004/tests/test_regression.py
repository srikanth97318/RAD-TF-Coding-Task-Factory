import click
from click.testing import CliRunner


def test_existing_prompt_default_and_confirmation():
    @click.command()
    def cli():
        value = click.prompt("Value", default="ok")
        click.echo(value)

    result = CliRunner().invoke(cli, input="\n")
    assert result.exit_code == 0
    assert "ok" in result.output
