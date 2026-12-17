# Smoke test verifying pytest runs in the configured virtual environment.
# Keeps at least one passing check for B1 repo setup.


def test_smoke() -> None:
    assert 1 + 1 == 2
