import pytest

from duration import parse_duration


def test_all_units_together_and_empty():
    assert parse_duration("1d1h1m1s") == 90061
    assert parse_duration("") == 0


@pytest.mark.parametrize("text", ["abc", "5", "1h5", "1x", "h1"])
def test_invalid_strings_raise(text):
    with pytest.raises(ValueError):
        parse_duration(text)
