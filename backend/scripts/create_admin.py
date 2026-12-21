import argparse
import asyncio
import re
from getpass import getpass

from sqlalchemy import select

from app.core.security import hash_password
from app.core.time import china_now
from app.database.session import SessionFactory, engine
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.policy.models import CasbinRule, PolicyRevision
from app.modules.admin.system.role.models import AdminRole


async def create_admin(username: str, password: str, requested_role_code: str | None) -> None:
    async with SessionFactory() as session:
        exists = await session.scalar(
            select(AdminAccount.id).where(AdminAccount.username == username)
        )
        if exists:
            raise SystemExit(f"Administrator '{username}' already exists.")

        assigned_super_admin = await session.scalar(
            select(CasbinRule.id)
            .where(
                CasbinRule.ptype == "g",
                CasbinRule.v1 == "super_admin",
            )
            .limit(1)
        )
        role_code = requested_role_code or ("operator" if assigned_super_admin else "super_admin")
        if role_code == "super_admin" and assigned_super_admin is not None:
            raise SystemExit("A super_admin is already configured.")
        role = await session.scalar(select(AdminRole).where(AdminRole.code == role_code))
        if role is None:
            role_name = "Super Administrator" if role_code == "super_admin" else role_code.title()
            role = AdminRole(name=role_name, code=role_code, status="active")
            session.add(role)
            await session.flush()
        elif role.status != "active":
            raise SystemExit(f"Role '{role_code}' is disabled.")

        admin = AdminAccount(
            username=username,
            password_hash=hash_password(password),
            status="active",
            password_changed_at=china_now(),
        )
        session.add(admin)
        await session.flush()
        session.add(CasbinRule(ptype="g", v0=str(admin.id), v1=role_code))
        if role_code == "super_admin":
            policy = await session.scalar(
                select(CasbinRule).where(
                    CasbinRule.ptype == "p",
                    CasbinRule.v0 == "super_admin",
                    CasbinRule.v1 == "/api/v1/admin/*",
                    CasbinRule.v2 == "*",
                )
            )
            if policy is None:
                session.add(
                    CasbinRule(
                        ptype="p",
                        v0="super_admin",
                        v1="/api/v1/admin/*",
                        v2="*",
                    )
                )
            menu_policy = await session.scalar(
                select(CasbinRule).where(
                    CasbinRule.ptype == "p",
                    CasbinRule.v0 == "super_admin",
                    CasbinRule.v1 == "/__menu__/*",
                    CasbinRule.v2 == "MENU",
                )
            )
            if menu_policy is None:
                session.add(
                    CasbinRule(
                        ptype="p",
                        v0="super_admin",
                        v1="/__menu__/*",
                        v2="MENU",
                    )
                )
        revision = await session.get(PolicyRevision, 1, with_for_update=True)
        if revision is None:
            session.add(PolicyRevision(id=1, version=1))
        else:
            revision.version += 1
        await session.commit()
    print(f"Administrator '{username}' created with the '{role_code}' role.")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Create an initial administrator account")
    parser.add_argument("--username", required=True, help="Administrator login name")
    parser.add_argument(
        "--role-code",
        help="Existing role to assign (defaults to super_admin first, operator later)",
    )
    args = parser.parse_args()
    if not 1 <= len(args.username) <= 64:
        raise SystemExit("Username must contain between 1 and 64 characters.")
    if args.role_code and not re.fullmatch(r"[a-z][a-z0-9_]{1,63}", args.role_code):
        raise SystemExit(
            "Role code must start with a lowercase letter and use lowercase letters, "
            "digits, or underscores."
        )
    password = getpass("Password (minimum 8 characters): ")
    confirm = getpass("Confirm password: ")
    if len(password) < 8:
        raise SystemExit("Password must contain at least 8 characters.")
    if password != confirm:
        raise SystemExit("Passwords do not match.")
    try:
        await create_admin(args.username, password, args.role_code)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
