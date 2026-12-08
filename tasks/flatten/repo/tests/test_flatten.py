from flatten import flatten


def test_nested_numbers():
    assert flatten([1, [2, [3]]]) == [1, 2, 3]


def test_strings_are_items():
    assert flatten(["ab", ["c"]]) == ["ab", "c"]
