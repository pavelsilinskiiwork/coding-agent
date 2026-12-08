import pytest

from bill import split_bill


def test_shares_always_add_up():
    for total in (0, 1, 7, 10, 99, 1001):
        for people in (1, 2, 3, 4, 7):
            shares = split_bill(total, people)
            assert sum(shares) == total and len(shares) == people and max(shares) - min(shares) <= 1


def test_larger_shares_first_and_bad_input():
    assert split_bill(10, 4) == [3, 3, 2, 2]
    with pytest.raises(ValueError):
        split_bill(10, 0)
