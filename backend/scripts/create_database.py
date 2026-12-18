import asyncio
import re

import asyncmy

from app.core.config import get_settings


async def main() -> None:
    settings = get_settings()
    if not re.fullmatch(r"[A-Za-z0-9_]+", settings.database_name):
        raise ValueError("Unsafe database name")
    connection = await asyncmy.connect(
        host=settings.database_host,
        port=settings.database_port,
        user=settings.database_user,
        password=settings.database_password.get_secret_value(),
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        async with connection.cursor() as cursor:
            await cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{settings.database_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
            )
        print(f"Database '{settings.database_name}' is ready.")
    finally:
        await connection.ensure_closed()


if __name__ == "__main__":
    asyncio.run(main())
