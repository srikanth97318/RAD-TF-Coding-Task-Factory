import click
from click.testing import CliRunner


def test_output_events_preserve_interleaved_order():
    @click.command()
    def cli():
        click.echo("out-1")
        click.echo("err-1", err=True)
        click.echo("out-2")

    result = CliRunner().invoke(cli)

    assert result.exit_code == 0
    assert result.output_events == (
        click.testing.OutputEvent("stdout", "out-1\n", 0),
        click.testing.OutputEvent("stderr", "err-1\n", 1),
        click.testing.OutputEvent("stdout", "out-2\n", 2),
    )
    assert result.output == "out-1\nerr-1\nout-2\n"


def test_output_events_empty_output():
    @click.command()
    def cli():
        return None

    result = CliRunner().invoke(cli)
    assert result.output_events == ()
