from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.system.account.models import AdminAccount
from app.modules.shared.log.service import add_operation_log as record_operation


def add_operation_log(
    session: AsyncSession,
    request: Request,
    admin: AdminAccount,
    *,
    module: str = "admin_policy",
    operation: str,
    description: str,
    params: dict | None = None,
    response_status: int = 200,
) -> None:
    record_operation(
        session,
        request,
        account_type="admin",
        account_id=admin.id,
        username=admin.username,
        module=module,
        operation=operation,
        description=description,
        params=params,
        response_status=response_status,
    )
