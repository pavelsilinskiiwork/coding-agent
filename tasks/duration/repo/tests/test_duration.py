from duration import parse_duration


def test_simple_units():
    assert parse_duration("90s") == 90
    assert parse_duration("1h30m") == 5400


def test_days():
    assert parse_duration("2d") == 172800
