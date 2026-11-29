import secrets
from fastapi import Header, HTTPException, Request


def require_admin(request: Request, x_admin_key: str | None = Header(default=None)) -> None:
    key = request.app.state.settings.admin_api_key.get_secret_value()
    if not key:
        raise HTTPException(403, detail={"code": "admin_disabled", "message": "Administrative operations are disabled."})
    if not x_admin_key or not secrets.compare_digest(x_admin_key.encode("utf-8"), key.encode("utf-8")):
        raise HTTPException(401, detail={"code": "invalid_admin_key", "message": "A valid X-Admin-Key is required."})
