import asyncio
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

import redis.asyncio as redis
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1.router import router as api_router
from app.core.config import get_settings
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
from app.modules.admin_policy.manager import PolicyManager

logger = logging.getLogger("fastapi_template")


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        redis_client = redis.from_url(settings.redis_url, decode_responses=True)
        try:
            await redis_client.ping()
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            policy_manager = PolicyManager(
                SessionFactory,
                Path(__file__).resolve().parent / "permissions" / "admin_model.conf",
            )
            await policy_manager.reload()
        except Exception:
            await redis_client.aclose()
            await engine.dispose()
            logger.exception("Required MySQL or Redis service is unavailable")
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

    application = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        version="0.1.0",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    @application.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()
        request.state.started_at = started
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            },
        )
        return response

    @application.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "Unhandled request error",
            extra={"request_id": getattr(request.state, "request_id", None)},
        )
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    application.include_router(api_router)
    return application


app = create_app()
