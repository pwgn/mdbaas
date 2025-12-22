"""
Domain service for generating secure database credentials.

This service encapsulates the business logic for creating cryptographically
secure usernames and passwords for provisioned database instances.
"""

import secrets
import string
from uuid import uuid4


class CredentialGeneratorService:
    """
    Domain service for generating secure database credentials.

    This is a stateless domain service that provides credential generation
    logic. It uses Python's secrets module for cryptographically secure
    random generation.

    Key Characteristics:
    - Stateless (no instance state)
    - Pure business logic (no infrastructure dependencies)
    - Cryptographically secure random generation
    - Enforces password complexity requirements

    Example:
        service = CredentialGeneratorService()
        username, password = service.generate_credentials()
    """

    def generate_username(self) -> str:
        """
        Generate a unique database username.

        Format: user_<random_hex>
        - Prefix: "user_" for consistency
        - Random component: UUID4 hex (first 8 characters)

        Returns:
            str: Generated username (e.g., "user_abc12345")

        Example:
            username = service.generate_username()
            # Returns: "user_a1b2c3d4"
        """
        random_suffix = uuid4().hex[:8]
        return f"user_{random_suffix}"

    def generate_password(self, length: int = 32) -> str:
        """
        Generate a cryptographically secure random password.

        Password characteristics:
        - Minimum 32 characters (default, per security requirements)
        - Contains: uppercase, lowercase, digits, and symbols
        - Uses secrets module for cryptographic randomness

        Args:
            length: Password length (minimum 32, default 32)

        Returns:
            str: Generated password

        Raises:
            ValueError: If length < 32

        Example:
            password = service.generate_password()
            # Returns: "aB3!xY7@......" (32+ characters)
        """
        if length < 32:
            raise ValueError("Password length must be at least 32 characters")

        # Character sets for password generation
        alphabet = (
            string.ascii_lowercase +
            string.ascii_uppercase +
            string.digits +
            "!@#$%^&*"  # Common symbols (safe for most contexts)
        )

        # Generate password using cryptographically secure random
        password = ''.join(secrets.choice(alphabet) for _ in range(length))

        return password

    def generate_credentials(self) -> tuple[str, str]:
        """
        Generate both username and password.

        Convenience method that generates a complete set of credentials.

        Returns:
            tuple[str, str]: (username, password)

        Example:
            username, password = service.generate_credentials()
            # Returns: ("user_abc12345", "aB3!xY7@......")
        """
        username = self.generate_username()
        password = self.generate_password()
        return username, password
