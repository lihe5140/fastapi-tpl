from dataclasses import dataclass

from fastapi import HTTPException, Request

from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.auth.dependencies import CurrentAdmin


@dataclass(frozen=True)
class AdminPermission:
    code: str
    group: str

    async def __call__(self, request: Request, admin: CurrentAdmin) -> AdminAccount:
        # FastAPI may expose a sub-router-local ``route.path`` here, without
        # prefixes added by parent routers. Use the full request path so it
        # matches the API paths stored in Casbin.
        request_path = request.url.path
        method = request.method.upper()
        if not request.app.state.policy_manager.enforce(str(admin.id), request_path, method):
            raise HTTPException(status_code=403, detail="Permission denied")
        return admin


def require_admin_permission(code: str, group: str) -> AdminPermission:
    return AdminPermission(code, group)
