from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.admin_auth.schemas import TokenResponse


class UserRegisterRequest(BaseModel):
    identity_type: Literal["email", "mobile"]
    identifier: str = Field(min_length=3, max_length=191)
    password: str = Field(min_length=12, max_length=256)


class UserLoginRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=191)
    password: str = Field(min_length=1, max_length=256)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mobile: str | None
    email: str | None
    status: str
    registered_at: datetime
    last_login_at: datetime | None


class UserProfileUpdate(BaseModel):
    nickname: str | None = Field(default=None, max_length=64)
    avatar: str | None = Field(default=None, max_length=512)
    gender: Literal[0, 1, 2] | None = None
    birthday: date | None = None
    signature: str | None = Field(default=None, max_length=255)


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    nickname: str | None = None
    avatar: str | None = None
    gender: int | None = None
    birthday: date | None = None
    signature: str | None = None


UserTokenResponse = TokenResponse
