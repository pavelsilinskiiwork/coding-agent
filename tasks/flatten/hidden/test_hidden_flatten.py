from flatten import flatten


def test_tuples_empty_and_other_values():
    assert flatten([(1, 2), [[], [3, (4,)]]]) == [1, 2, 3, 4]
    assert flatten([]) == []
    assert flatten([b"xy", {"a": 1}, None]) == [b"xy", {"a": 1}, None]
