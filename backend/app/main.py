import asyncio
import logging
import re
import time
import tomllib
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

import redis.asyncio as redis
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.docs import register_docs
from app.api.openapi import TemplateAPI
from app.api.v1.router import router as api_router
from app.core.config import get_settings
from app.core.errors import error_response, register_errors
from app.core.production import check_directories
from app.database.models import (  # noqa: F401
    AdminAccount,
    AdminMenu,
    AdminProfile,
    AdminRefreshToken,
    AdminRole,
    CasbinRule,
    LoginLog,
    OperationLog,
    PolicyRevision,
    UserAccount,
    UserAuthIdentity,
    UserProfile,
    UserRefreshToken,
)
from app.database.session import SessionFactory, engine
from app.modules.admin.system.policy.manager import PolicyManager
from app.modules.admin.system.policy.resources import discover_resources, initialize_resources
from app.modules.shared.config.models import ConfigValue
from app.modules.shared.config.registry import validate_groups
from app.modules.shared.mail.config import SECRET, decrypt

logger = logging.getLogger("fastapi_template")


def create_app() -> FastAPI:
    settings = get_settings()
    validate_groups(settings)
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        check_directories(settings)
        redis_client = redis.from_url(settings.redis_url, decode_responses=True)
        try:
            await redis_client.ping()
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            if settings.production:
                async with SessionFactory() as session:
                    credential = await session.get(ConfigValue, f"mail.{SECRET}")
                    if credential:
                        decrypt(settings, credential.config_value)
            await initialize_resources(
                app, redis_client, check_only=settings.check_resources_on_startup
            )
            policy_manager = PolicyManager(
                SessionFactory,
                Path(__file__).resolve().parent / "permissions" / "admin_model.conf",
            )
            await policy_manager.reload()
        except Exception:
            await redis_client.aclose()
            await engine.dispose()
            logger.exception("Application startup failed")
            raise

        app.state.settings = settings
        app.state.redis = redis_client
        app.state.session_factory = SessionFactory
        app.state.policy_manager = policy_manager
        policy_sync_task = asyncio.create_task(
            policy_manager.sync_loop(redis_client),
            name="casbin-policy-sync",
        )
        logger.info("Application started in %s environment", settings.environment)
        try:
            yield
        finally:
            policy_sync_task.cancel()
            try:
                await policy_sync_task
            except asyncio.CancelledError:
                pass
            await redis_client.aclose()
            await engine.dispose()
            logger.info("Application stopped")

    with (Path(__file__).resolve().parents[1] / "pyproject.toml").open("rb") as metadata:
        version = tomllib.load(metadata)["project"]["version"]

    application = TemplateAPI(
        title=settings.app_name,
        openapi_url="/openapi.json" if settings.serve_docs else None,
        docs_url=None,
        redoc_url=None,
        description="单企业 API 文档；接口说明和分组标签均为中文。",
        debug=settings.debug,
        version=version,
        lifespan=lifespan,
        openapi_tags=[
            {
                "name": "健康检查",
                "description": "检查 API 进程及其运行依赖的状态。",
            },
            {
                "name": "管理员认证",
                "description": "管理员登录、令牌刷新、退出及当前账号信息。",
            },
            {
                "name": "管理员账号",
                "description": "后台管理员账号的查询、创建、状态管理和删除。",
            },
            {
                "name": "菜单管理",
                "description": "后台菜单维护、静态路由映射及当前管理员的动态菜单。",
            },
            {
                "name": "角色与权限",
                "description": ("管理员角色、角色成员、Casbin 菜单授权、API 授权资源和策略查询。"),
            },
            {
                "name": "审计日志",
                "description": "管理员与用户的登录日志及后台操作日志。",
            },
            {
                "name": "用户认证",
                "description": ("用户注册、登录、令牌刷新、退出及当前账号信息。"),
            },
            {
                "name": "用户资料",
                "description": "当前登录用户个人资料的查询和更新。",
            },
        ],
    )
    register_errors(application)
    if settings.serve_docs:
        register_docs(application)

    @application.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", "")
        if not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,64}", request_id):
            request_id = str(uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()
        request.state.started_at = started
        try:
            response = await call_next(request)
        except Exception as exc:
            # 在发送响应头之前处理异常，使跨域客户端也能读取错误和请求编号。
            logger.error(
                "Unhandled request error type=%s id=%s",
                type(exc).__name__,
                request_id,
                exc_info=not settings.production,
            )
            response = error_response(request, 500, "Internal server error")
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request completed id=%r method=%s path=%s status=%s",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            },
        )
        return response

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        expose_headers=["X-Request-ID"],
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    application.include_router(api_router)
    application.state.permission_resources = discover_resources(application)
    return application


app = create_app()
