"""dogfood-45: the untracked helper and the test that proves it."""
from tether.untracked_helper import helper


def test_helper() -> None:
    assert helper() == 42

def test_helper_docstrings() -> None:
    import tether.untracked_helper as mod

    assert mod.__doc__ is not None
    assert "dogfood-45 fixture" in mod.__doc__
    assert helper.__doc__ == "Return the canonical answer."
