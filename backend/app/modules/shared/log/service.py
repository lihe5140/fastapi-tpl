import time

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time import china_now
from app.modules.shared.config.registry import LOG
from app.modules.shared.config.service import runtime_values
from app.modules.shared.log.models import LoginLog, OperationLog
from app.modules.shared.log.sanitizer import IDENTIFIERS, contact, operation_identity, summary


async def add_login_log(
    session: AsyncSession,
    request: Request,
    *,
    account_type: str,
    account_id: int | None,
    username: str,
    login_type: str,
    event_type: str,
    status: str,
    fail_reason: str | None = None,
) -> None:
    if event_type not in {"refresh", "replay_detected"}:
        config = await runtime_values(request, session, LOG)
        username = contact(username.strip(), config, login_type)
    session.add(
        LoginLog(
            account_type=account_type,
            account_id=account_id,
            username=username[:191],
            login_type=login_type,
            event_type=event_type,
            status=status,
            fail_reason=fail_reason,
            ip=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent", "")[:512] or None,
            created_at=china_now(),
        )
    )


def add_operation_log(
    session: AsyncSession,
    request: Request,
    *,
    account_type: str,
    account_id: int,
    username: str,
    module: str,
    operation: str,
    description: str,
    params: dict | None = None,
    response_status: int = 200,
    business_id: str | int | None = None,
    config: dict | None = None,
) -> OperationLog:
    params = summary(params)
    if business_id is None and params:
        business_id = next((params[k] for k in IDENTIFIERS if k in params), None)
    row = OperationLog(
        request_id=getattr(request.state, "request_id", None),
        business_id=str(business_id)[:64] if business_id is not None else None,
        account_type=account_type,
        account_id=account_id,
        **operation_identity(username, description, config or {}),
        module=module,
        operation=operation,
        request_method=request.method,
        request_path=request.url.path,
        request_params=params,
        response_status=response_status,
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", "")[:512] or None,
        duration_ms=round(
            (time.perf_counter() - getattr(request.state, "started_at", time.perf_counter())) * 1000
        ),
        result="success" if response_status < 400 else "failure",
        created_at=china_now(),
    )
    session.add(row)
    return row
