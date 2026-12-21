from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.core.pagination import PageResult


class LoginLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_type: str
    account_id: int | None
    username: str
    login_type: str
    event_type: str
    status: str
    fail_reason: str | None
    ip: str | None
    user_agent: str | None
    created_at: datetime


class OperationLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_type: str
    account_id: int
    username: str
    module: str
    operation: str
    description: str | None
    request_method: str
    request_path: str
    request_params: dict | None
    response_status: int
    ip: str | None
    user_agent: str | None
    duration_ms: int
    result: str
    error_message: str | None
    created_at: datetime


class LoginLogPage(PageResult[LoginLogResponse]):
    pass


class OperationLogPage(PageResult[OperationLogResponse]):
    pass
