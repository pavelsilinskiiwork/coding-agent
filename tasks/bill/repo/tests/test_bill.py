from bill import split_bill


def test_remainder_goes_to_the_first_people():
    assert split_bill(100, 3) == [34, 33, 33]


def test_even_split():
    assert split_bill(90, 3) == [30, 30, 30]
