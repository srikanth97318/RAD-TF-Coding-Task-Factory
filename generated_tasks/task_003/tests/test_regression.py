from click.shell_completion import CompletionItem


def test_completion_item_existing_fields():
    item = CompletionItem("name", type="plain", help="description")
    assert item.value == "name"
    assert item.type == "plain"
    assert item.help == "description"
