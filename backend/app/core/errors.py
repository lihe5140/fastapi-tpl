"""统一异常响应，同时保留旧客户端依赖的 detail 和 HTTP 响应头。"""

from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHENTICATED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    500: "INTERNAL_ERROR",
    503: "SERVICE_UNAVAILABLE",
}


class BusinessError(HTTPException):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(status, message)
        self.code = code


def error_response(
    request: Request,
    status: int,
    detail: Any,
    *,
    code: str | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    request_id = request.state.request_id
    message = "请求参数校验失败" if status == 422 else "请求失败"
    if isinstance(detail, str):
        message = {
            "Not authenticated": "请先登录",
            "Permission denied": "没有操作权限",
            "Not Found": "请求的资源不存在",
            "Method Not Allowed": "不支持该请求方式",
            "Internal server error": "服务器内部错误",
        }.get(detail, detail)
    return JSONResponse(
        status_code=status,
        headers={**(headers or {}), "X-Request-ID": request_id},
        content={
            "code": code or CODES.get(status, f"HTTP_{status}"),
            "message": message,
            "request_id": request_id,
            "detail": detail,
        },
    )


def register_errors(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def api_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return error_response(
            request,
            exc.status_code,
            exc.detail,
            code=getattr(exc, "code", None),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # input、ctx 和自定义校验异常可能含密码、令牌或其他原始输入。
        errors = [
            {
                "loc": e["loc"],
                "type": e["type"],
                "msg": "参数格式或取值不正确"
                if e["type"] in ("value_error", "assertion_error")
                else e["msg"],
            }
            for e in exc.errors()
        ]
        return error_response(request, HTTPStatus.UNPROCESSABLE_ENTITY, errors)
