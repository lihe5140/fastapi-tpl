from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AdminCreate(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=8, max_length=256)
    email: str | None = Field(default=None, max_length=128)
    mobile: str | None = Field(default=None, max_length=32)


class AdminStatusUpdate(BaseModel):
    status: str = Field(pattern=r"^(active|disabled)$")


class AdminAccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str | None
    mobile: str | None
    status: str
    last_login_at: datetime | None
    created_at: datetime


class AdminAccountPage(BaseModel):
    items: list[AdminAccountResponse]
    total: int
    page: int
    page_size: int
