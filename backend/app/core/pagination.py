from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession


class PageQuery(BaseModel):
    page: int = Field(1, ge=1, le=2147483647, description="页码，从 1 开始")
    page_size: int = Field(20, ge=1, le=100, description="每页记录数")
    sort_order: Literal["asc", "desc"] = Field("desc", description="排序方向")


class PageResult[T](BaseModel):
    items: list[T] = Field(description="当前页记录")
    total: int = Field(description="符合筛选条件的记录总数")
    page: int = Field(description="当前页码")
    page_size: int = Field(description="每页记录数")


async def paginate[T](
    session: AsyncSession, stmt: Select[tuple[T]], q: PageQuery, order
) -> tuple[list[T], int]:
    """同一查询派生总数和列表；调用方提供白名单排序列及稳定次序。"""
    total = await session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    page = stmt.order_by(*order).offset((q.page - 1) * q.page_size).limit(q.page_size)
    return list(await session.scalars(page)), total or 0
