from slugify import slugify


def test_runs_collapse_and_ends_are_trimmed():
    assert slugify("  multiple   spaces  ") == "multiple-spaces"
    assert slugify("a--b") == "a-b"
    assert slugify("--x--") == "x"


def test_digits_and_empty():
    assert slugify("Rock & Roll 2024") == "rock-roll-2024"
    assert slugify("") == ""
    assert slugify("!!!") == ""
