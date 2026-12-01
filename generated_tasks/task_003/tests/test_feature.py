from click.shell_completion import CompletionItem, sort_completions


def test_completion_priority_stable_sort():
    items = [
        CompletionItem("low", priority=-1),
        CompletionItem("high-a", priority=10),
        CompletionItem("tie-a", priority=3),
        CompletionItem("tie-b", priority=3),
    ]
    assert [item.value for item in sort_completions(items)] == [
        "high-a",
        "tie-a",
        "tie-b",
        "low",
    ]


def test_completion_priority_invalid_type():
    try:
        CompletionItem("bad", priority="high")
    except TypeError:
        return
    raise AssertionError("invalid priority should raise TypeError")
