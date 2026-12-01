import click
import io


def test_progress_snapshot_known_length():
    bar = click.progressbar(range(4), length=4, hidden=True)
    with bar:
        for item in bar:
            if item == 2:
                snapshot = bar.snapshot()
                assert snapshot["pos"] == 2
                assert snapshot["length"] == 4
                assert snapshot["percentage"] == 50.0
                assert snapshot["finished"] is False
    assert bar.snapshot()["finished"] is True


def test_progress_snapshot_unknown_length():
    bar = click.progressbar((item for item in [1, 2]), hidden=True)
    snapshot = bar.snapshot()
    assert snapshot["length"] is None
    assert snapshot["percentage"] is None
