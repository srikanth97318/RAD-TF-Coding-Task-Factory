import click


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
