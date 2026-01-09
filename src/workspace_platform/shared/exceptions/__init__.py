# Shared exceptions package
from .base import (
    PlatformException,
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
    ValidationError
)

__all__ = [
    "PlatformException",
    "AuthenticationError",
    "AuthorizationError",
    "NotFoundError",
    "ValidationError"
]
