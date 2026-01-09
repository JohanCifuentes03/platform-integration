"""
Utility functions for MCP tools

Minimal migration from core/utils.py - only what's needed.
"""
import asyncio
import functools
import logging
from typing import Optional

from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)


class UserInputError(Exception):
    """Raised for user-facing input/validation errors that shouldn't be retried."""
    pass


class TransientNetworkError(Exception):
    """Custom exception for transient network errors after retries."""
    pass


def handle_http_errors(
    tool_name: str, 
    is_read_only: bool = False, 
    service_type: Optional[str] = None
):
    """
    Decorator to handle Google API HttpErrors in a standardized way.
    
    Simplified version - handles basic error cases without API enablement checks.
    
    Args:
        tool_name: The name of the tool being decorated
        is_read_only: If True, the operation is considered safe to retry
        service_type: Optional Google service type (not used in minimal version)
    """
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except UserInputError as e:
                # Re-raise user input errors as-is
                logger.warning(f"Input error in {tool_name}: {e}")
                raise
            except HttpError as error:
                user_email = kwargs.get("user_google_email", "N/A")
                status = error.resp.status
                
                # Build user-friendly error message
                if status in [401, 403]:
                    message = (
                        f"API error in {tool_name}: {error}. "
                        f"Authentication/authorization failed for user '{user_email}'. "
                        f"You may need to re-authenticate."
                    )
                else:
                    message = f"API error in {tool_name}: {error}"
                
                logger.error(f"API error in {tool_name}: {error}", exc_info=True)
                raise Exception(message) from error
            except Exception as e:
                message = f"An unexpected error occurred in {tool_name}: {e}"
                logger.exception(message)
                raise Exception(message) from e
        
        return wrapper
    
    return decorator


def extract_office_xml_text(file_bytes: bytes, mime_type: str) -> Optional[str]:
    """
    Extract text from Office files (NOT IMPLEMENTED in minimal version).
    
    This function is used by drive_tools but requires complex XML parsing.
    For now, return None to indicate extraction not supported.
    
    TODO: Implement if needed for drive file preview.
    """
    logger.warning(
        f"extract_office_xml_text called but not implemented in minimal version. "
        f"Mime type: {mime_type}"
    )
    return None
