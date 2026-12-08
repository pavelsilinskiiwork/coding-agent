from intervals import merge_intervals


def test_touching_contained_and_empty():
    assert merge_intervals([[1, 2], [2, 3]]) == [[1, 3]]
    assert merge_intervals([[1, 10], [2, 3]]) == [[1, 10]]
    assert merge_intervals([]) == []
    assert merge_intervals([[5, 6], [1, 2], [2, 4]]) == [[1, 4], [5, 6]]


def test_input_is_not_modified():
    data = [[5, 7], [1, 6]]
    merge_intervals(data)
    assert data == [[5, 7], [1, 6]]
