"""
Attachment storage for Gmail

Minimal stub - attachment storage not implemented in initial version.
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def get_attachment_storage():
    """
    Get attachment storage instance (NOT IMPLEMENTED).
    
    In full version, this manages storing Gmail attachments.
    For minimal version, attachments are handled inline only.
    
    Returns:
        None (no storage)
    
    TODO: Implement if attachment persistence is needed.
    """
    logger.warning("get_attachment_storage called but not implemented in minimal version")
    return None


def get_attachment_url(attachment_id: str) -> Optional[str]:
    """
    Get URL for an attachment (NOT IMPLEMENTED).
    
    Args:
        attachment_id: The attachment ID
    
    Returns:
        None (no URL)
    
    TODO: Implement if attachment URLs are needed.
    """
    logger.warning(f"get_attachment_url called for {attachment_id} but not implemented")
    return None
