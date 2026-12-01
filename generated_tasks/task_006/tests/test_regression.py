import click


def test_existing_to_info_dict_shape():
    cli = click.Command("demo")
    with click.Context(cli) as ctx:
        info = ctx.to_info_dict()
        assert info["command"]["name"] == "demo"
        assert "meta" not in info
