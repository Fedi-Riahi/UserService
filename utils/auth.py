"""
Authentication and authorization utilities
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import HTTPException, status
import secrets
import string

from core.config import settings

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Token-related utilities
def create_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT token

    Args:
        data: Data to encode in token
        expires_delta: Optional custom expiration time

    Returns:
        JWT token string
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)

    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )
    return encoded_jwt

def create_access_token(data: Dict[str, Any]) -> str:
    """
    Create access token with standard expiration

    Args:
        data: Data to encode

    Returns:
        Access token string
    """
    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return create_token(data, expires_delta)

def create_refresh_token(data: Dict[str, Any]) -> str:
    """
    Create refresh token with longer expiration

    Args:
        data: Data to encode

    Returns:
        Refresh token string
    """
    expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    return create_token({**data, "type": "refresh"}, expires_delta)

def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verify and decode JWT token

    Args:
        token: JWT token string

    Returns:
        Decoded token payload or None if invalid
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        return None

def decode_token(token: str) -> Dict[str, Any]:
    """
    Decode token and raise exception if invalid

    Args:
        token: JWT token string

    Returns:
        Decoded token payload

    Raises:
        HTTPException: If token is invalid
    """
    payload = verify_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload

def get_username_from_token(token: str) -> Optional[str]:
    """
    Extract username from token

    Args:
        token: JWT token string

    Returns:
        Username or None
    """
    payload = verify_token(token)
    if payload:
        return payload.get("sub")
    return None

# Password utilities
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify plain password against hashed password

    Args:
        plain_password: Plain text password
        hashed_password: Hashed password

    Returns:
        True if password matches
    """
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """
    Hash a password

    Args:
        password: Plain text password

    Returns:
        Hashed password
    """
    return pwd_context.hash(password)

def validate_password_strength(password: str) -> Dict[str, bool]:
    """
    Validate password strength

    Args:
        password: Password to validate

    Returns:
        Dictionary with validation results
    """
    return {
        "length": len(password) >= 8,
        "has_uppercase": any(c.isupper() for c in password),
        "has_lowercase": any(c.islower() for c in password),
        "has_digit": any(c.isdigit() for c in password),
        "has_special": any(c in string.punctuation for c in password)
    }

def is_password_strong(password: str) -> bool:
    """
    Check if password meets strength requirements

    Args:
        password: Password to check

    Returns:
        True if password is strong
    """
    validation = validate_password_strength(password)
    return all(validation.values())

def generate_secure_password(length: int = 12) -> str:
    """
    Generate a secure random password

    Args:
        length: Length of password

    Returns:
        Generated password
    """
    alphabet = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def generate_reset_token() -> str:
    """
    Generate a secure password reset token

    Returns:
        Reset token string
    """
    return secrets.token_urlsafe(32)

def generate_verification_code(length: int = 6) -> str:
    """
    Generate a numeric verification code

    Args:
        length: Length of code

    Returns:
        Verification code string
    """
    return ''.join(secrets.choice(string.digits) for _ in range(length))

# Token type validation
def is_access_token(token: str) -> bool:
    """
    Check if token is an access token

    Args:
        token: JWT token

    Returns:
        True if access token
    """
    payload = verify_token(token)
    if payload:
        return payload.get("type", "access") == "access"
    return False

def is_refresh_token(token: str) -> bool:
    """
    Check if token is a refresh token

    Args:
        token: JWT token

    Returns:
        True if refresh token
    """
    payload = verify_token(token)
    if payload:
        return payload.get("type") == "refresh"
    return False

# Rate limiting helpers (simple in-memory for now)
class RateLimiter:
    """Simple rate limiter for authentication attempts"""

    def __init__(self):
        self.attempts = {}
        self.lockout_time = timedelta(minutes=15)
        self.max_attempts = 5

    def is_locked_out(self, identifier: str) -> bool:
        """
        Check if identifier is locked out

        Args:
            identifier: IP or username

        Returns:
            True if locked out
        """
        if identifier in self.attempts:
            attempts, timestamp = self.attempts[identifier]
            if attempts >= self.max_attempts:
                if datetime.utcnow() - timestamp < self.lockout_time:
                    return True
                else:
                    # Reset after lockout period
                    del self.attempts[identifier]
        return False

    def record_failed_attempt(self, identifier: str):
        """
        Record a failed authentication attempt

        Args:
            identifier: IP or username
        """
        if identifier in self.attempts:
            attempts, timestamp = self.attempts[identifier]
            if datetime.utcnow() - timestamp < self.lockout_time:
                self.attempts[identifier] = (attempts + 1, timestamp)
            else:
                self.attempts[identifier] = (1, datetime.utcnow())
        else:
            self.attempts[identifier] = (1, datetime.utcnow())

    def reset_attempts(self, identifier: str):
        """
        Reset failed attempts for identifier

        Args:
            identifier: IP or username
        """
        if identifier in self.attempts:
            del self.attempts[identifier]

# Create rate limiter instance
auth_rate_limiter = RateLimiter()
