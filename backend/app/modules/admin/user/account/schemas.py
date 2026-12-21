from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.shared.user.account.schemas import UserRegisterRequest


class Create(UserRegisterRequest):
    model_config = ConfigDict(extra="forbid")


class Management(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    remark: str | None = Field(None, description="内部管理备注")
    disabled_reason: str | None = Field(None, description="当前停用原因")
    disabled_at: datetime | None = Field(None, description="当前停用时间")
    disabled_by: int | None = Field(None, description="停用管理员 ID")


class Remark(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    remark: str | None = Field(max_length=500, description="内部管理备注，空值清除")


class Status(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    status: Literal["active", "disabled"] = Field(description="账号状态")
    reason: str | None = Field(None, max_length=255, description="停用时必填的内部原因")

    @model_validator(mode="after")
    def check_reason(self) -> Self:
        if self.status == "disabled" and not self.reason:
            raise ValueError("请填写停用原因")
        if self.status == "active" and self.reason is not None:
            raise ValueError("启用时无需填写停用原因")
        return self


class Reset(BaseModel):
    model_config = ConfigDict(extra="forbid")
    password: str = Field(min_length=12, max_length=256, description="临时密码")


class Contacts(BaseModel):
    mobile: str | None = Field(description="手机号")
    email: str | None = Field(description="邮箱")


class Summary(Contacts):
    id: int = Field(description="客户端用户 ID")
    nickname: str | None = Field(description="昵称")
    avatar: str | None = Field(description="受保护的头像地址")
    gender: int | None = Field(description="性别编码")
    identity_types: list[str] = Field(description="登录方式")
    status: str = Field(description="账号状态")
    registered_at: datetime = Field(description="注册时间")
    last_login_at: datetime | None = Field(description="最后登录时间")


class ListItem(Summary):
    remark: str | None = Field(None, description="仅有查看管理信息权限时返回内部备注")


class Detail(Summary):
    birthday: str | None = Field(description="生日")
    signature: str | None = Field(description="个性签名")
    must_change_password: bool = Field(description="是否必须改密")
    password_changed_at: datetime | None = Field(description="最近设置密码时间")


class Identity(BaseModel):
    identity_type: str = Field(description="登录类型")
    identifier: str = Field(description="脱敏标识")
    provider: str | None = Field(description="认证来源")
    created_at: datetime = Field(description="创建时间")


class Login(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(description="日志编号")
    login_type: str = Field(description="登录方式")
    event_type: str = Field(description="事件")
    status: str = Field(description="结果")
    ip: str | None = Field(description="来源 IP")
    created_at: datetime = Field(description="事件时间")


class Page[T](BaseModel):
    items: list[T] = Field(description="本页数据")
    total: int = Field(description="总记录数")
    page: int = Field(description="当前页")
    page_size: int = Field(description="每页记录数")


class UserPage(Page[ListItem]):
    admin_creation_enabled: bool = Field(description="允许后台新增客户端用户")


class Created(BaseModel):
    id: int = Field(description="新增的用户 ID")
