import pytest

from paginate import paginate


def test_last_partial_page_and_past_the_end():
    assert paginate(list(range(10)), 4, 3) == [9]
    assert paginate(list(range(10)), 5, 3) == []


def test_page_below_one_is_an_error():
    with pytest.raises(ValueError):
        paginate([1, 2, 3], 0, 2)
    with pytest.raises(ValueError):
        paginate([1, 2, 3], -1, 2)
