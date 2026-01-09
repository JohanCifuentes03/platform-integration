"""
Base Exception Classes

Custom exceptions for the application.
"""


class PlatformException(Exception):
    """Base exception for all platform errors"""
    pass


class AuthenticationError(PlatformException):
    """Authentication related errors"""
    pass


class AuthorizationError(PlatformException):
    """Authorization related errors"""
    pass


class NotFoundError(PlatformException):
    """Resource not found errors"""
    pass


class ValidationError(PlatformException):
    """Validation errors"""
    pass
