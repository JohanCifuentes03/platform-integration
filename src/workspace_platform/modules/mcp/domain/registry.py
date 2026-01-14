"""
Tools Registry

Central registry of services, tools, and their OAuth scopes.
This is the source of truth for available integrations.
"""
from typing import List, Dict, Optional
from workspace_platform.modules.mcp.domain.scopes import (
    GMAIL_SCOPES, CALENDAR_SCOPES, SHEETS_SCOPES, DRIVE_SCOPES,
    DOCS_SCOPES, SLIDES_SCOPES, TASKS_SCOPES, FORMS_SCOPES, BASE_SCOPES
)

# Service Registry with their tools and scopes
SERVICES: Dict[str, Dict] = {
    "gmail": {
        "name": "Gmail",
        "icon": "mail",
        "description": "Email management",
        "scopes": GMAIL_SCOPES,
        "tools": [
            {"id": "search_gmail_messages", "name": "Buscar correos", "category": "read"},
            {"id": "get_gmail_message_content", "name": "Leer correo", "category": "read"},
            {"id": "get_gmail_messages_content_batch", "name": "Leer correos (batch)", "category": "read"},
            {"id": "get_gmail_thread_content", "name": "Leer conversación", "category": "read"},
            {"id": "get_gmail_threads_content_batch", "name": "Leer conversaciones (batch)", "category": "read"},
            {"id": "get_gmail_attachment_content", "name": "Descargar adjunto", "category": "read"},
            {"id": "send_gmail_message", "name": "Enviar correo", "category": "write"},
            {"id": "draft_gmail_message", "name": "Crear borrador", "category": "write"},
            {"id": "list_gmail_labels", "name": "Listar etiquetas", "category": "read"},
            {"id": "manage_gmail_label", "name": "Gestionar etiquetas", "category": "manage"},
            {"id": "list_gmail_filters", "name": "Listar filtros", "category": "read"},
            {"id": "create_gmail_filter", "name": "Crear filtro", "category": "manage"},
        ]
    },
    "calendar": {
        "name": "Calendar",
        "icon": "calendar",
        "description": "Calendar and events",
        "scopes": CALENDAR_SCOPES,
        "tools": [
            {"id": "list_calendars", "name": "Listar calendarios", "category": "read"},
            {"id": "get_events", "name": "Ver eventos", "category": "read"},
            {"id": "create_event", "name": "Crear evento", "category": "write"},
            {"id": "modify_event", "name": "Modificar evento", "category": "write"},
            {"id": "delete_event", "name": "Eliminar evento", "category": "write"},
        ]
    },
    "sheets": {
        "name": "Sheets",
        "icon": "table",
        "description": "Spreadsheets",
        "scopes": SHEETS_SCOPES,
        "tools": [
            {"id": "list_spreadsheets", "name": "Listar hojas", "category": "read"},
            {"id": "get_spreadsheet_info", "name": "Info de hoja", "category": "read"},
            {"id": "read_sheet_values", "name": "Leer valores", "category": "read"},
            {"id": "modify_sheet_values", "name": "Escribir valores", "category": "write"},
            {"id": "format_sheet_range", "name": "Formatear celdas", "category": "write"},
            {"id": "add_conditional_formatting", "name": "Formato condicional", "category": "write"},
            {"id": "create_spreadsheet", "name": "Crear hoja", "category": "write"},
            {"id": "create_sheet", "name": "Crear pestaña", "category": "write"},
        ]
    },
    "drive": {
        "name": "Drive",
        "icon": "folder",
        "description": "File storage",
        "scopes": DRIVE_SCOPES,
        "tools": [
            {"id": "search_drive_files", "name": "Buscar archivos", "category": "read"},
            {"id": "get_drive_file_content", "name": "Leer archivo", "category": "read"},
            {"id": "get_drive_file_download_url", "name": "URL de descarga", "category": "read"},
            {"id": "list_drive_items", "name": "Listar archivos", "category": "read"},
            {"id": "create_drive_file", "name": "Crear archivo", "category": "write"},
            {"id": "update_drive_file", "name": "Actualizar archivo", "category": "write"},
            {"id": "share_drive_file", "name": "Compartir archivo", "category": "manage"},
            {"id": "get_drive_file_permissions", "name": "Ver permisos", "category": "read"},
        ]
    },
    "docs": {
        "name": "Docs",
        "icon": "file-text",
        "description": "Documents",
        "scopes": DOCS_SCOPES,
        "tools": [
            {"id": "search_docs", "name": "Buscar documentos", "category": "read"},
            {"id": "get_doc_content", "name": "Leer documento", "category": "read"},
            {"id": "create_doc", "name": "Crear documento", "category": "write"},
            {"id": "modify_doc_text", "name": "Modificar texto", "category": "write"},
            {"id": "find_and_replace_doc", "name": "Buscar y reemplazar", "category": "write"},
            {"id": "insert_doc_elements", "name": "Insertar elementos", "category": "write"},
            {"id": "insert_doc_image", "name": "Insertar imagen", "category": "write"},
        ]
    },
    "tasks": {
        "name": "Tasks",
        "icon": "check-square",
        "description": "Task management",
        "scopes": TASKS_SCOPES,
        "tools": [
            {"id": "list_task_lists", "name": "Listar listas", "category": "read"},
            {"id": "get_task_list", "name": "Ver lista", "category": "read"},
            {"id": "create_task_list", "name": "Crear lista", "category": "write"},
            {"id": "list_tasks", "name": "Listar tareas", "category": "read"},
            {"id": "get_task", "name": "Ver tarea", "category": "read"},
            {"id": "create_task", "name": "Crear tarea", "category": "write"},
            {"id": "update_task", "name": "Actualizar tarea", "category": "write"},
            {"id": "delete_task", "name": "Eliminar tarea", "category": "write"},
        ]
    },
}


def get_all_services() -> List[Dict]:
    """Get list of all available services (without tools details)"""
    return [
        {
            "id": service_id,
            "name": data["name"],
            "icon": data["icon"],
            "description": data["description"],
        }
        for service_id, data in SERVICES.items()
    ]


def get_service(service_id: str) -> Optional[Dict]:
    """Get service details including tools"""
    service = SERVICES.get(service_id)
    if not service:
        return None
    return {
        "id": service_id,
        **service
    }


def get_tools_for_service(service_id: str) -> List[Dict]:
    """Get list of tools for a specific service"""
    service = SERVICES.get(service_id)
    if not service:
        return []
    return service["tools"]


def get_tool_ids_for_service(service_id: str) -> List[str]:
    """Get list of tool IDs for a service"""
    tools = get_tools_for_service(service_id)
    return [t["id"] for t in tools]


def get_scopes_for_service(service_id: str) -> List[str]:
    """Get OAuth scopes for a service (includes base scopes)"""
    service = SERVICES.get(service_id)
    if not service:
        return BASE_SCOPES.copy()
    return BASE_SCOPES + service["scopes"]


def validate_tools(service_id: str, tools: List[str]) -> bool:
    """Validate that all tools belong to the service"""
    if not tools:
        return True
    valid_tools = get_tool_ids_for_service(service_id)
    return all(t in valid_tools for t in tools)


def is_tool_in_service(service_id: str, tool_name: str) -> bool:
    """Check if a tool belongs to a service"""
    valid_tools = get_tool_ids_for_service(service_id)
    return tool_name in valid_tools
