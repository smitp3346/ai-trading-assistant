from __future__ import annotations

from typing import Any


def get_current_user() -> dict[str, Any]:
    """Return a local development user without requiring Firebase tokens.

    This bypass is intended only for local development. Restore Firebase ID
    token verification before deploying the API to a shared or public server.
    """
    return {
        "uid": "test_user",
        "email": "test@trading.com",
        "auth_disabled": True,
    }
