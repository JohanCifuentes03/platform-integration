"""
Provider and Service ENUMs

Type-safe identifiers for providers and their services.
"""
from enum import Enum


class Provider(str, Enum):
    """Supported integration providers"""
    GOOGLE = "google"
    # Future: MICROSOFT = "microsoft"


class GoogleService(str, Enum):
    """Google Workspace services"""
    GMAIL = "gmail"
    CALENDAR = "calendar"
    DRIVE = "drive"
    SHEETS = "sheets"
    DOCS = "docs"
    SLIDES = "slides"
    TASKS = "tasks"
    FORMS = "forms"
    CHAT = "chat"
    SEARCH = "search"


# Type alias for any service
ServiceType = GoogleService  # | MicrosoftService in the future


def get_service_enum(service_id: str) -> ServiceType:
    """Convert string service ID to enum"""
    try:
        return GoogleService(service_id)
    except ValueError:
        raise ValueError(f"Unknown service: {service_id}")
