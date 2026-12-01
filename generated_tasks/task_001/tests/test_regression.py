import click
from click.testing import CliRunner


def test_existing_output_stdout_stderr():
    @click.command()
    def cli():
        click.echo("out")
        click.echo("err", err=True)

    result = CliRunner().invoke(cli)
    assert result.stdout == "out\n"
    assert result.stderr == "err\n"
    assert result.output == "out\nerr\n"
