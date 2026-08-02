import hmac
import re
from typing import Annotated
from fastapi import Header, HTTPException, status
from app.core.config import settings


def normalize_user_text(value: str) -> str:
    """Remove control characters and collapse excessive whitespace."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value)
    return re.sub(r"[ \t]{3,}", "  ", cleaned).strip()


async def require_admin_key(
    x_admin_key: Annotated[str | None, Header(alias="X-Admin-Key")] = None,
) -> None:
    if not x_admin_key or not hmac.compare_digest(x_admin_key, settings.admin_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid admin API key is required.",
        )
