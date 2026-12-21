from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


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
    real_name: str | None = Field(default=None, description="管理员姓名")
    avatar: str | None = Field(default=None, description="本人头像地址")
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


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    real_name: str | None = Field(None, max_length=64, description="姓名")
    email: EmailStr | None = Field(None, max_length=128, description="邮箱")
    mobile: str | None = Field(None, pattern=r"^1[3-9][0-9]{9}$", description="中国大陆手机号")
    position: str | None = Field(None, max_length=64, description="岗位")
    bio: str | None = Field(None, max_length=500, description="个人简介")

    @field_validator("*", mode="before")
    @classmethod
    def normalize(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class ProfileResponse(BaseModel):
    department_path: str | None = Field(description="所属部门完整路径")
    username: str = Field(description="登录账号")
    role_name: str = Field(description="当前角色")
    real_name: str | None = Field(description="姓名")
    email: str | None = Field(description="邮箱")
    mobile: str | None = Field(description="手机号")
    position: str | None = Field(description="岗位")
    bio: str | None = Field(description="个人简介")
    avatar: str | None = Field(description="本人头像地址")


class AvatarResponse(BaseModel):
    avatar: str | None = Field(description="本人头像地址，空值表示默认头像")
