import click
from click.testing import CliRunner


def test_parameter_resolution_trace_commandline_and_default():
    @click.command()
    @click.option("--count", type=int, default=3)
    def cli(count):
        ctx = click.get_current_context()
        trace = ctx.parameter_resolution_trace
        assert trace["count"]["source"] == "COMMANDLINE"
        assert trace["count"]["processed_value"] == 5

    result = CliRunner().invoke(cli, ["--count", "5"])
    assert result.exit_code == 0


def test_parameter_resolution_trace_default_map():
    @click.command()
    @click.option("--name", default="base")
    def cli(name):
        ctx = click.get_current_context()
        trace = ctx.get_parameter_resolution_trace()
        assert trace["name"]["source"] == "DEFAULT_MAP"
        assert trace["name"]["processed_value"] == "mapped"

    runner = CliRunner()
    result = runner.invoke(cli, default_map={"name": "mapped"})
    assert result.exit_code == 0
