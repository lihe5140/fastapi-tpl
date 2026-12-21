import re
from datetime import date, datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    TypeAdapter,
    ValidationInfo,
    field_validator,
)

from app.modules.admin_auth.schemas import TokenResponse


class UserRegisterRequest(BaseModel):
    @field_validator("identifier")
    @classmethod
    def validate_identifier(cls, value: str, info: ValidationInfo) -> str:
        value = value.strip()
        if info.data.get("identity_type") == "email":
            value = TypeAdapter(EmailStr).validate_python(value).casefold()
            if len(value) > 128:
                raise ValueError("邮箱过长")
        elif not re.fullmatch(r"\+?[0-9]{7,15}", value):
            raise ValueError("手机号格式错误")
        return value

    identity_type: Literal["email", "mobile"] = Field(description="登录方式")
    identifier: str = Field(min_length=3, max_length=191, description="登录标识")
    password: str = Field(min_length=12, max_length=256, description="登录密码")


class UserLoginRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=191, description="登录标识")
    password: str = Field(min_length=1, max_length=256, description="登录密码")


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="用户 ID")
    mobile: str | None = Field(description="手机号")
    email: str | None = Field(description="邮箱")
    status: str = Field(description="账号状态")
    must_change_password: bool = Field(description="是否需要先修改密码")
    registered_at: datetime = Field(description="注册时间")
    last_login_at: datetime | None = Field(description="上次登录时间")


class UserProfileUpdate(BaseModel):
    nickname: str | None = Field(default=None, max_length=64, description="昵称")
    model_config = ConfigDict(extra="forbid")
    gender: Literal[0, 1, 2] | None = Field(None, description="性别编码")
    birthday: date | None = Field(None, description="生日")
    signature: str | None = Field(default=None, max_length=255, description="个性签名")


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int = Field(description="用户 ID")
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
