import pytest

from email_check import is_valid_email


@pytest.mark.parametrize("address", ["user@@x.com", " user@x.com", "@x.com", "user@.com", "user@x..com", "us er@x.com", "user@x.com "])
def test_invalid(address):
    assert not is_valid_email(address)


@pytest.mark.parametrize("address", ["user.name+tag@sub.example.co", "a@b.c", "x_y-z@mail.example.org"])
def test_valid_variants(address):
    assert is_valid_email(address)
