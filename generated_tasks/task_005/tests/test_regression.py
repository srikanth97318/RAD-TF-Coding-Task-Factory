import click
import io


def test_existing_progressbar_hidden():
    output = io.StringIO()
    with click.progressbar([1, 2], hidden=True, file=output) as bar:
        assert list(bar) == [1, 2]
