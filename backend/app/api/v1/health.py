from fastapi import APIRouter, Request, Response, status
from sqlalchemy import text

router = APIRouter(tags=["健康检查"])


@router.get(
    "/health/live",
    summary="存活检查",
    description="检查 API 进程是否正在运行；此接口不检查 MySQL 或 Redis。",
)
async def live() -> dict[str, str]:
    return {"status": "alive"}


@router.get(
    "/health/ready",
    summary="就绪检查",
    description="检查 API 是否可以访问 MySQL 和 Redis；依赖不可用时返回 503。",
)
async def ready(request: Request, response: Response) -> dict[str, str]:
    try:
        async with request.app.state.session_factory() as session:
            await session.execute(text("SELECT 1"))
        await request.app.state.redis.ping()
    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "not_ready"}
    return {"status": "ready"}
