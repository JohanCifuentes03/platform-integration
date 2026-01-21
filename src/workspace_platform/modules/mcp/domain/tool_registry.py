"""
Tool Registry

Auto-registration system for MCP tools using decorators.
Replaces manual tool registration in SERVICES dict.
"""
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from functools import wraps

from workspace_platform.modules.mcp.domain.enums import Provider, GoogleService, ServiceType


@dataclass
class ToolMetadata:
    """Metadata for a registered tool"""
    id: str
    name: str
    description: str
    service: ServiceType
    provider: Provider
    category: str  # read, write, manage
    handler: Optional[Callable] = None


from workspace_platform.modules.mcp.api.server import server

class ToolRegistry:
    """
    Central registry for all MCP tools.
    
    Tools register themselves using the @register_tool decorator.
    This eliminates manual synchronization between tool functions
    and the SERVICES dictionary.
    """
    
    _instance: Optional["ToolRegistry"] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._tools: Dict[str, ToolMetadata] = {}
            cls._instance._tools_by_service: Dict[str, List[str]] = {}
        return cls._instance
    
    def register(
        self,
        tool_id: str,
        name: str,
        description: str,
        service: ServiceType,
        category: str = "read",
        provider: Provider = Provider.GOOGLE,
    ) -> Callable:
        """
        Decorator to register a tool.
        
        Usage:
            @tool_registry.register(
                tool_id="search_gmail_messages",
                name="Buscar correos",
                description="Search Gmail messages",
                service=GoogleService.GMAIL,
                category="read"
            )
            async def search_gmail_messages(...):
                ...
        """
        def decorator(func: Callable) -> Callable:
            # Store metadata
            metadata = ToolMetadata(
                id=tool_id,
                name=name,
                description=description,
                service=service,
                provider=provider,
                category=category,
                handler=func
            )
            
            self._tools[tool_id] = metadata
            
            # Index by service
            service_key = service.value
            if service_key not in self._tools_by_service:
                self._tools_by_service[service_key] = []
            self._tools_by_service[service_key].append(tool_id)
            
            # Apply server.tool() decorator
            try:
                decorated_func = server.tool(name=tool_id, description=description)(func)
            except TypeError:
                # If func is already a FastMCP tool (e.g. legacy code with double decorators),
                # skip re-decoration to avoid TypeError.
                # It is already registered with the server by the inner @server.tool() call.
                decorated_func = func

            @wraps(decorated_func)
            def wrapper(*args, **kwargs):
                return decorated_func(*args, **kwargs)
            
            return wrapper
        
        return decorator
    
    def get_tool(self, tool_id: str) -> Optional[ToolMetadata]:
        """Get tool metadata by ID"""
        return self._tools.get(tool_id)
    
    def get_tools_for_service(self, service: ServiceType) -> List[ToolMetadata]:
        """Get all tools for a service"""
        service_key = service.value if isinstance(service, ServiceType) else service
        tool_ids = self._tools_by_service.get(service_key, [])
        return [self._tools[tid] for tid in tool_ids if tid in self._tools]
    
    def get_tool_ids_for_service(self, service: ServiceType) -> List[str]:
        """Get list of tool IDs for a service"""
        service_key = service.value if isinstance(service, ServiceType) else service
        return self._tools_by_service.get(service_key, [])
    
    def get_all_tools(self) -> List[ToolMetadata]:
        """Get all registered tools"""
        return list(self._tools.values())
    
    def is_tool_in_service(self, service: ServiceType, tool_id: str) -> bool:
        """Check if a tool belongs to a service"""
        return tool_id in self.get_tool_ids_for_service(service)
    
    def validate_tools(self, service: ServiceType, tool_ids: List[str]) -> bool:
        """Validate that all tools belong to the service"""
        if not tool_ids:
            return True
        valid_tools = self.get_tool_ids_for_service(service)
        return all(t in valid_tools for t in tool_ids)
    
    def clear(self):
        """Clear all registered tools (useful for testing)"""
        self._tools.clear()
        self._tools_by_service.clear()


# Singleton instance
tool_registry = ToolRegistry()


# Convenience decorator function
def register_tool(
    tool_id: str,
    name: str,
    description: str,
    service: ServiceType,
    category: str = "read",
    provider: Provider = Provider.GOOGLE,
) -> Callable:
    """
    Decorator to register a tool with the global registry.
    
    Usage:
        @register_tool(
            tool_id="search_gmail_messages",
            name="Buscar correos",
            description="Search Gmail messages",
            service=GoogleService.GMAIL,
            category="read"
        )
        async def search_gmail_messages(...):
            ...
    """
    return tool_registry.register(
        tool_id=tool_id,
        name=name,
        description=description,
        service=service,
        category=category,
        provider=provider
    )
