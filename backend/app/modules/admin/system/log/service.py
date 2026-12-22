from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.system.account.models import AdminAccount
from app.modules.shared.config.registry import LOG
from app.modules.shared.config.service import runtime_values
from app.modules.shared.log.models import OperationLog
from app.modules.shared.log.sanitizer import payload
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
    business_id: str | int | None = None,
    config: dict | None = None,
) -> OperationLog:
    return record_operation(
        session,
        request,
        business_id=business_id,
        account_type="admin",
        config=config,
        account_id=admin.id,
        username=admin.username,
        module=module,
        operation=operation,
        description=description,
        params=params,
        response_status=response_status,
    )


async def log_change(
    session: AsyncSession,
    request: Request,
    admin: AdminAccount,
    *,
    operation: str,
    description: str,
    module: str = "admin_policy",
    params: dict | None = None,
    response_status: int = 200,
    business_id: str | int | None = None,
    body: dict | None = None,
    before: dict | None = None,
    after: dict | None = None,
) -> None:
    config = await runtime_values(request, session, LOG)
    row = add_operation_log(
        session,
        request,
        admin,
        module=module,
        operation=operation,
        description=description,
        params=params,
        response_status=response_status,
        business_id=business_id,
        config=config,
    )
    if body or before or after:
        row.request_body, row.changes = payload(config, body, before, after)
