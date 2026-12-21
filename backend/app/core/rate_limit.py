import hashlib

from fastapi import HTTPException, Request, status

_INCREMENT_WITH_TTL = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return current
"""


async def check_login_limit(
    request: Request, identifier: str, *, limit: int, window_seconds: int
) -> None:
    redis = request.app.state.redis
    ip = request.client.host if request.client else "unknown"
    digest = hashlib.sha256(f"{ip}:{identifier.casefold()}".encode()).hexdigest()
    key = f"auth:login:{digest}"
    count = int(
        await redis.eval(
            _INCREMENT_WITH_TTL,
            1,
            key,
            window_seconds,
        )
    )
    if count > limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts",
        )


async def clear_login_rate_limit(request: Request, identifier: str) -> None:
    ip = request.client.host if request.client else "unknown"
    digest = hashlib.sha256(f"{ip}:{identifier.casefold()}".encode()).hexdigest()
    await request.app.state.redis.delete(f"auth:login:{digest}")
