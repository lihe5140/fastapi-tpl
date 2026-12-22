from datetime import date, datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)

from app.modules.shared.session.schemas import TokenResponse


class UserLoginRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=191, description="登录标识")
    password: str = Field(min_length=1, max_length=256, description="登录密码")


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="用户 ID")
    username: str = Field(description="客户端用户名")
    mobile: str | None = Field(description="手机号")
    email: str | None = Field(description="邮箱")
    status: str = Field(description="账号状态")
    must_change_password: bool = Field(description="是否需要先修改密码")
    registered_at: datetime = Field(description="注册时间")
    last_login_at: datetime | None = Field(description="上次登录时间")


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int = Field(description="用户 ID")
    username: str = Field(description="客户端用户名")
    can_change_username: bool = Field(description="是否仍可自主修改用户名")
    nickname: str | None = Field(None, description="昵称")
    avatar: str | None = Field(None, description="头像地址")
    gender: int | None = Field(None, description="性别编码")
    birthday: date | None = Field(None, description="生日")
    signature: str | None = Field(None, description="个性签名")


class UserTokenResponse(TokenResponse):
    must_change_password: bool = Field(False, description="是否需要先修改密码")


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=256, description="当前密码")
    new_password: str = Field(min_length=12, max_length=256, description="新密码")
