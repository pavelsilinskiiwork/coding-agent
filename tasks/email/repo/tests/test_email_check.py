from email_check import is_valid_email


def test_valid():
    assert is_valid_email("user@example.com")


def test_missing_at_and_single_label_domain():
    assert not is_valid_email("no-at-sign")
    assert not is_valid_email("a@b")
