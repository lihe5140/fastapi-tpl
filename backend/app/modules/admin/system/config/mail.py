from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field, field_validator

from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.log.service import add_operation_log
from app.modules.admin.system.policy.dependencies import require_admin_permission
from app.modules.shared.config.registry import MAIL
from app.modules.shared.config.schemas import Revision
from app.modules.shared.config.service import effective, overrides, version
from app.modules.shared.mail.config import SECRET, Mail, address
from app.modules.shared.mail.service import send_mail

router = APIRouter(tags=["系统配置"])


class TestMail(Revision):
    recipient: str = Field(max_length=254, description="仅用于本次测试的收件人邮箱")

    @field_validator("recipient")
    @classmethod
    def check_recipient(cls, value: str) -> str:
        return address(value)


_INCREMENT = """
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], 60) end
return n
"""


@router.post(
    "/settings/mail/test",
    summary="使用已保存的配置发送测试邮件",
    description=(
        "提交收件地址和已保存的邮件配置修订号。每位管理员每分钟最多测试 3 次。"
        "成功表示 SMTP 服务器已接收邮件，不保证最终送达。"
    ),
)
async def test_mail(
    body: TestMail,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.config.mail.test", "系统配置"))
    ],
) -> dict[str, str]:
    settings = request.app.state.settings
    status = 500
    try:
        key = f"tpl:mail-test:{settings.database_name}:{admin.id}"
        if await request.app.state.redis.eval(_INCREMENT, 1, key) > 3:
            raise HTTPException(429, "每分钟最多测试 3 次，请稍后重试")
        if body.revision != await version(session, MAIL):
            raise HTTPException(409, "邮件配置已变更，请刷新后再试")
        stored = await overrides(session, MAIL)
        config = Mail.model_validate(effective(settings, MAIL, stored))
        # SMTP 网络操作期间不占用数据库连接。
        await session.commit()
        await send_mail(
            settings,
            config,
            stored.get(SECRET, ""),
            body.recipient,
            "SMTP 测试邮件",
            "这是一封由管理后台发送的测试邮件。收到此邮件说明当前邮箱能够接收测试消息。",
        )
        status = 200
    except HTTPException as exc:
        status = exc.status_code
        raise
    finally:
        add_operation_log(
            session,
            request,
            admin,
            module="system_config",
            operation="mail_test",
            description="发送测试邮件",
            params={"revision": body.revision},
            response_status=status,
        )
        await session.commit()
    return {"message": "SMTP 服务器已接受测试邮件，请检查收件箱或垃圾邮件目录。"}
