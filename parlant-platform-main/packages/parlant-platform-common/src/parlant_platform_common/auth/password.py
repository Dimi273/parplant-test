"""Password hashing and verification utilities."""

from passlib.context import CryptContext

# Configure password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class PasswordManager:
    """Manages password hashing and verification."""

    def __init__(self, context: CryptContext = pwd_context):
        """
        Initialize password manager.

        Args:
            context: Passlib CryptContext instance
        """
        self.context = context

    def hash_password(self, password: str) -> str:
        """
        Hash a password.

        Args:
            password: Plain text password

        Returns:
            Hashed password
        """
        return self.context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verify a password against a hash.

        Args:
            plain_password: Plain text password to verify
            hashed_password: Hashed password to compare against

        Returns:
            True if password matches, False otherwise
        """
        return self.context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        """
        Alias for hash_password for compatibility.

        Args:
            password: Plain text password

        Returns:
            Hashed password
        """
        return self.hash_password(password)


# Global password manager instance
password_manager = PasswordManager()


def hash_password(password: str) -> str:
    """
    Hash a password using the global password manager.

    Args:
        password: Plain text password

    Returns:
        Hashed password
    """
    return password_manager.hash_password(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password using the global password manager.

    Args:
        plain_password: Plain text password
        hashed_password: Hashed password

    Returns:
        True if password matches, False otherwise
    """
    return password_manager.verify_password(plain_password, hashed_password)
