from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AdminLoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=32, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class AdminResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str | None
    mobile: str | None
    status: str
    last_login_at: datetime | None
    permissions: list[str] = Field(default_factory=list, description="当前可用 API 权限编码")
    must_change_password: bool = Field(description="是否必须先修改临时密码")


class NewPassword(BaseModel):
    new_password: str = Field(min_length=8, max_length=256, description="新密码")


class PasswordChange(NewPassword):
    current_password: str = Field(min_length=1, max_length=256, description="当前密码")
