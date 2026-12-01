import click
from click.testing import CliRunner


def test_existing_context_parameter_source():
    @click.command()
    @click.option("--value", default="d")
    def cli(value):
        ctx = click.get_current_context()
        assert ctx.get_parameter_source("value").name == "COMMANDLINE"

    result = CliRunner().invoke(cli, ["--value", "x"])
    assert result.exit_code == 0
