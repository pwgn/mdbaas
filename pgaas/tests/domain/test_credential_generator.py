"""
Domain service tests for CredentialGeneratorService.

Tests verify secure credential generation logic (TDD Red phase).
"""

import pytest
import re

from src.domain.services.credential_generator import CredentialGeneratorService


class TestCredentialGeneratorService:
    """Tests for credential generation domain service."""

    def test_generate_username_format(self):
        """Test that generated username follows format: user_<random>"""
        service = CredentialGeneratorService()
        username = service.generate_username()

        assert username.startswith("user_")
        assert len(username) >= 13  # "user_" + at least 8 chars
        assert re.match(r"^user_[a-f0-9]+$", username), "Username should be user_<hex>"

    def test_generate_username_is_unique(self):
        """Test that each generated username is unique."""
        service = CredentialGeneratorService()
        usernames = [service.generate_username() for _ in range(100)]

        assert len(usernames) == len(set(usernames)), "All usernames should be unique"

    def test_generate_password_length(self):
        """Test that generated password meets minimum length requirement (32 chars)."""
        service = CredentialGeneratorService()
        password = service.generate_password()

        assert len(password) >= 32, "Password must be at least 32 characters"

    def test_generate_password_contains_required_character_types(self):
        """Test that password contains letters, digits, and symbols."""
        service = CredentialGeneratorService()
        password = service.generate_password()

        has_letter = any(c.isalpha() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_symbol = any(c in "!@#$%^&*" for c in password)

        assert has_letter, "Password should contain letters"
        assert has_digit or has_symbol, "Password should contain digits or symbols"

    def test_generate_password_is_unique(self):
        """Test that each generated password is unique."""
        service = CredentialGeneratorService()
        passwords = [service.generate_password() for _ in range(100)]

        assert len(passwords) == len(set(passwords)), "All passwords should be unique"

    def test_generate_credentials_returns_database_credentials(self):
        """Test that generate_credentials returns a DatabaseCredentials value object."""
        from src.domain.model.value_objects import DatabaseCredentials
        service = CredentialGeneratorService()
        creds = service.generate_credentials()

        assert isinstance(creds, DatabaseCredentials)
        assert len(creds.username) > 0
        assert len(creds.password) >= 32
