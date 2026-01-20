"""
Service Registry

Central configuration for services and their OAuth scopes.
Service metadata is separate from tool registration.
"""
from typing import Dict, List, Optional
from dataclasses import dataclass

from workspace_platform.modules.mcp.domain.enums import Provider, GoogleService, ServiceType
from workspace_platform.modules.mcp.domain.scopes import (
    GMAIL_SCOPES, CALENDAR_SCOPES, SHEETS_SCOPES, DRIVE_SCOPES,
    DOCS_SCOPES, SLIDES_SCOPES, TASKS_SCOPES, FORMS_SCOPES, 
    CHAT_SCOPES, CUSTOM_SEARCH_SCOPES, BASE_SCOPES
)


@dataclass
class ServiceMetadata:
    """Metadata for a service"""
    id: str
    name: str
    description: str
    provider: Provider
    scopes: List[str]


class ServiceRegistry:
    """
    Central registry for service metadata.
    
    This holds service configuration (name, description, scopes)
    separate from tool registration.
    """
    
    _instance: Optional["ServiceRegistry"] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._services: Dict[str, ServiceMetadata] = {}
            cls._instance._initialized = False
        return cls._instance
    
    def register(
        self,
        service: ServiceType,
        name: str,
        description: str,
        scopes: List[str],
        provider: Provider = Provider.GOOGLE,
    ) -> None:
        """Register a service with its metadata"""
        self._services[service.value] = ServiceMetadata(
            id=service.value,
            name=name,
            description=description,
            provider=provider,
            scopes=scopes
        )
    
    def get_service(self, service_id: str) -> Optional[ServiceMetadata]:
        """Get service metadata by ID"""
        self._ensure_initialized()
        return self._services.get(service_id)
    
    def get_all_services(self) -> List[ServiceMetadata]:
        """Get all registered services"""
        self._ensure_initialized()
        return list(self._services.values())
    
    def get_scopes_for_service(self, service_id: str) -> List[str]:
        """Get OAuth scopes for a service (includes base scopes)"""
        self._ensure_initialized()
        service = self._services.get(service_id)
        if not service:
            return BASE_SCOPES.copy()
        return BASE_SCOPES + service.scopes
    
    def _ensure_initialized(self):
        """Lazy initialization of default services"""
        if not self._initialized:
            self._register_google_services()
            self._initialized = True
    
    def _register_google_services(self):
        """Register all Google Workspace services"""
        self.register(
            GoogleService.GMAIL,
            name="Gmail",
            description="Email management",
            scopes=GMAIL_SCOPES
        )
        self.register(
            GoogleService.CALENDAR,
            name="Calendar",
            description="Calendar and events",
            scopes=CALENDAR_SCOPES
        )
        self.register(
            GoogleService.DRIVE,
            name="Drive",
            description="File storage",
            scopes=DRIVE_SCOPES
        )
        self.register(
            GoogleService.SHEETS,
            name="Sheets",
            description="Spreadsheets",
            scopes=SHEETS_SCOPES
        )
        self.register(
            GoogleService.DOCS,
            name="Docs",
            description="Documents",
            scopes=DOCS_SCOPES
        )
        self.register(
            GoogleService.SLIDES,
            name="Slides",
            description="Presentations",
            scopes=SLIDES_SCOPES
        )
        self.register(
            GoogleService.TASKS,
            name="Tasks",
            description="Task management",
            scopes=TASKS_SCOPES
        )
        self.register(
            GoogleService.FORMS,
            name="Forms",
            description="Forms and surveys",
            scopes=FORMS_SCOPES
        )
        self.register(
            GoogleService.CHAT,
            name="Chat",
            description="Team messaging",
            scopes=CHAT_SCOPES
        )
        self.register(
            GoogleService.SEARCH,
            name="Custom Search",
            description="Web search",
            scopes=CUSTOM_SEARCH_SCOPES
        )


# Singleton instance
service_registry = ServiceRegistry()
