"""
Comment tools for Google Docs/Sheets/Slides

Minimal stub - comments functionality not implemented in initial version.
"""
import logging

logger = logging.getLogger(__name__)


async def _stub_comment_function(*args, **kwargs):
    """Stub function for comment operations - not implemented"""
    logger.warning("Comment operation called but not implemented in minimal version")
    return None


def create_comment_tools(service_type: str, *args, **kwargs):
    """
    Create comment-related tools for a service (RETURNS STUBS).
    
    Returns stub functions so tools don't crash when trying to use them.
    
    Args:
        service_type: The service type ("docs", "sheets", "slides")
        *args: Additional positional arguments (ignored in stub)
        **kwargs: Additional keyword arguments (ignored in stub)
    
    Returns:
        Dict with stub comment functions
    """
    logger.warning(
        f"create_comment_tools called for {service_type} but not implemented "
        f"in minimal version. Returning stubs."
    )
    #  Return stubs for all expected comment operations
    return {
        "read_comments": _stub_comment_function,
        "create_comment": _stub_comment_function,
        "update_comment": _stub_comment_function,
        "delete_comment": _stub_comment_function,
        "resolve_comment": _stub_comment_function,
        "reply_to_comment": _stub_comment_function,
    }
