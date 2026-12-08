import pytest

from retry import retry


def test_call_count_arguments_and_name():
    calls = []

    @retry(3)
    def add(a, b=0):
        """doc"""
        calls.append((a, b))
        raise KeyError("x")

    with pytest.raises(KeyError):
        add(1, b=2)
    assert calls == [(1, 2)] * 3
    assert add.__name__ == "add" and add.__doc__ == "doc"


def test_keyboard_interrupt_is_not_retried():
    calls = []

    @retry(5)
    def stop():
        calls.append(1)
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        stop()
    assert len(calls) == 1
