"""
Identity API Schemas

Re-exports all schemas for backwards compatibility.
"""
from .oauth import AuthorizeRequest, AuthorizeResponse
from .accounts import AccountInfo, AccountListResponse
from .integrations import (
    IntegrationCreateRequest,
    IntegrationInfo,
    IntegrationListResponse
)

__all__ = [
    "AuthorizeRequest",
    "AuthorizeResponse",
    "AccountInfo",
    "AccountListResponse",
    "IntegrationCreateRequest",
    "IntegrationInfo",
    "IntegrationListResponse",
]
