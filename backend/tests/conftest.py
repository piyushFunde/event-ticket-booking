import pytest


def pytest_configure(config):
    # Set the target before importing any test module or application dependency.
    patch = pytest.MonkeyPatch()
    patch.setenv("BOOKING_DB_TARGET", "test")
    config.add_cleanup(patch.undo)
