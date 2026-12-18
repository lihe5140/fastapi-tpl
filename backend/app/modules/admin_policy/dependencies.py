from fastapi import Depends, HTTPException, Request

from app.modules.admin_auth.dependencies import get_current_admin
from app.modules.admin_auth.models import AdminAccount


def require_admin_permission():
    async def dependency(
        request: Request,
        admin: AdminAccount = Depends(get_current_admin),
    ) -> AdminAccount:
        # FastAPI may expose a sub-router-local ``route.path`` here, without
        # prefixes added by parent routers. Use the full request path so it
        # matches the API paths stored in Casbin.
        request_path = request.url.path
        method = request.method.upper()
        if not request.app.state.policy_manager.enforce(
            str(admin.id), request_path, method
        ):
            raise HTTPException(status_code=403, detail="Permission denied")
        return admin

    return dependency
