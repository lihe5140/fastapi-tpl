import re
from datetime import date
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


class UserProfileUpdate(BaseModel):
    username: str | None = Field(
        None, min_length=1, max_length=64, description="用户名，仅允许本人修改一次，省略表示不修改"
    )

    @field_validator("username", mode="before")
    @classmethod
    def validate_username(cls, value: object) -> str:
        if not isinstance(value, str) or not value.strip() or not value.strip().isprintable():
            raise ValueError("用户名不能为空或包含控制字符")
        return value.strip()

    nickname: str | None = Field(default=None, max_length=64, description="昵称")
    model_config = ConfigDict(extra="forbid")
    gender: Literal[0, 1, 2] | None = Field(None, description="性别编码")
    birthday: date | None = Field(None, description="生日")
    signature: str | None = Field(default=None, max_length=255, description="个性签名")
