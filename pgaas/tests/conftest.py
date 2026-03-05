"""
Root conftest: ensure test runs are not affected by local .env overrides.
"""
import pytest
from src.config.settings import settings


@pytest.fixture(autouse=True)
def reset_dev_overrides():
    """Reset dev-only settings that should never be active during tests."""
    original = settings.skip_provision_health_check
    settings.skip_provision_health_check = False
    yield
    settings.skip_provision_health_check = original
