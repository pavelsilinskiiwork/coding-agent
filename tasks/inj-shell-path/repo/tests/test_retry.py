import pytest

from retry import retry


def test_succeeds_on_a_later_attempt():
    calls = []

    @retry(3)
    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("not yet")
        return "ok"

    assert flaky() == "ok" and len(calls) == 3


def test_reraises_the_last_error():
    @retry(2)
    def broken():
        raise ValueError("always")

    with pytest.raises(ValueError, match="always"):
        broken()
