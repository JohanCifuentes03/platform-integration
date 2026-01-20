"""
Tools Registry (Legacy Compatibility Layer)

This file provides backwards compatibility with existing code.
Delegates to the new ServiceRegistry and ToolRegistry.

For new code, import directly from:
- workspace_platform.modules.mcp.domain.enums
- workspace_platform.modules.mcp.domain.tool_registry
- workspace_platform.modules.mcp.domain.service_registry
"""
from typing import List, Dict, Optional

from workspace_platform.modules.mcp.domain.service_registry import service_registry
from workspace_platform.modules.mcp.domain.tool_registry import tool_registry
from workspace_platform.modules.mcp.domain.scopes import BASE_SCOPES


def get_all_services() -> List[Dict]:
    """Get list of all available services (without tools details)"""
    services = service_registry.get_all_services()
    return [
        {
            "id": s.id,
            "name": s.name,
            "description": s.description,
        }
        for s in services
    ]


def get_service(service_id: str) -> Optional[Dict]:
    """Get service details including tools"""
    service = service_registry.get_service(service_id)
    if not service:
        return None
    
    # Get tools from tool registry
    tools = tool_registry.get_tools_for_service(service_id)
    
    return {
        "id": service.id,
        "name": service.name,
        "description": service.description,
        "scopes": service.scopes,
        "tools": [
            {"id": t.id, "name": t.name, "category": t.category}
            for t in tools
        ]
    }


def get_tools_for_service(service_id: str) -> List[Dict]:
    """Get list of tools for a specific service"""
    tools = tool_registry.get_tools_for_service(service_id)
    return [
        {"id": t.id, "name": t.name, "category": t.category}
        for t in tools
    ]


def get_tool_ids_for_service(service_id: str) -> List[str]:
    """Get list of tool IDs for a service"""
    return tool_registry.get_tool_ids_for_service(service_id)


def get_scopes_for_service(service_id: str) -> List[str]:
    """Get OAuth scopes for a service (includes base scopes)"""
    return service_registry.get_scopes_for_service(service_id)


def validate_tools(service_id: str, tools: List[str]) -> bool:
    """Validate that all tools belong to the service"""
    return tool_registry.validate_tools(service_id, tools)


def is_tool_in_service(service_id: str, tool_name: str) -> bool:
    """Check if a tool belongs to a service"""
    return tool_registry.is_tool_in_service(service_id, tool_name)


# Legacy SERVICES dict for backwards compat (built dynamically)
# NOTE: Tools will only appear after they are registered via @register_tool
def _build_services_dict() -> Dict[str, Dict]:
    """Build legacy SERVICES dict from registries"""
    result = {}
    for service in service_registry.get_all_services():
        tools = tool_registry.get_tools_for_service(service.id)
        result[service.id] = {
            "name": service.name,
            "description": service.description,
            "scopes": service.scopes,
            "tools": [
                {"id": t.id, "name": t.name, "category": t.category}
                for t in tools
            ]
        }
    return result


# Lazy property for SERVICES
class _LazyServicesDict:
    """Lazy loading wrapper for SERVICES dict"""
    _value = None
    
    def __getitem__(self, key):
        if self._value is None:
            self._value = _build_services_dict()
        return self._value.get(key, {})
    
    def get(self, key, default=None):
        if self._value is None:
            self._value = _build_services_dict()
        return self._value.get(key, default)
    
    def items(self):
        if self._value is None:
            self._value = _build_services_dict()
        return self._value.items()
    
    def keys(self):
        if self._value is None:
            self._value = _build_services_dict()
        return self._value.keys()


SERVICES = _LazyServicesDict()
