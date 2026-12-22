from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.pagination import PageResult
from app.modules.shared.log.sanitizer import summary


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
    request_id: str | None = Field(description="请求追踪 ID")
    business_id: str | None = Field(description="业务对象标识")
    _summary = field_validator("request_params", mode="before")(summary)
    request_params: dict | None
    response_status: int
    ip: str | None
    duration_ms: int
    result: str
    created_at: datetime


class OperationDetail(OperationLogResponse):
    user_agent: str | None = Field(description="客户端标识")
    error_message: str | None = Field(description="操作失败说明")


class OperationPayload(BaseModel):
    request_body: dict | None = Field(description="按日志配置处理的请求载荷")
    changes: dict | None = Field(description="按日志配置处理的字段变更前后值")


class LoginLogPage(PageResult[LoginLogResponse]):
    pass


class OperationLogPage(PageResult[OperationLogResponse]):
    pass
