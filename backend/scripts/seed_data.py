import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(__file__).resolve().parent / "data"


def load_data(filename: str) -> list[dict[str, Any]]:
    path = DATA_DIR / filename
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise ValueError(f"种子文件必须包含 JSON 数组：{path}")
    return data


async def seed_data(*, fresh_install: bool = False) -> None:
    from sqlalchemy import select

    from app.database.session import SessionFactory, engine
    from app.modules.admin_policy.models import (
        AdminMenu,
        AdminRole,
        CasbinRule,
        PolicyRevision,
    )

    roles_data = load_data("roles.json")
    menus_data = load_data("menus.json")
    rules_data = load_data("casbin_rules.json")

    added_roles = 0
    added_menus = 0
    added_rules = 0
    skipped_menu_rules = 0

    try:
        async with SessionFactory() as session:
            if fresh_install:
                from app.modules.admin_auth.models import AdminAccount
                for model in (AdminAccount, AdminRole, AdminMenu, CasbinRule):
                    if await session.scalar(select(model.id).limit(1)) is not None:
                        raise SystemExit(
                            "首次安装要求空的账号、角色、菜单和策略表；"
                            "升级请执行 Alembic 迁移"
                        )
            roles = {
                role.code: role
                for role in (await session.scalars(select(AdminRole))).all()
            }
            for row in roles_data:
                code = row["code"]
                if code in roles:
                    continue
                role = AdminRole(
                    code=code,
                    name=row["name"],
                    status=row.get("status", "active"),
                )
                session.add(role)
                roles[code] = role
                added_roles += 1
            await session.flush()

            current_menus = (await session.scalars(select(AdminMenu))).all()
            if current_menus:
                menu_codes = {menu.code for menu in current_menus}
                print(
                    "菜单表已有数据，保留现有菜单；"
                    "如需导入完整初始菜单，请使用 ./run.sh reset。"
                )
            else:
                menu_by_code: dict[str, AdminMenu] = {}
                for row in menus_data:
                    parent_code = row.get("parent_code")
                    parent = menu_by_code.get(parent_code) if parent_code else None
                    if parent_code and parent is None:
                        raise ValueError(
                            f"菜单 {row['code']} 的父菜单 {parent_code} 必须先定义"
                        )

                    menu = AdminMenu(
                        code=row["code"],
                        parent_id=parent.id if parent else None,
                        name=row["name"],
                        path=row.get("path"),
                        icon=row.get("icon"),
                        menu_type=row.get("menu_type", "menu"),
                        is_visible=row.get("is_visible", True),
                        external_url=row.get("external_url"),
                        target=row.get("target"),
                        hide_children_in_menu=row.get("hide_children_in_menu", False),
                        flat_menu=row.get("flat_menu", False),
                        hide_in_breadcrumb=row.get("hide_in_breadcrumb", False),
                        component=row.get("component"),
                        permission_path=row.get("permission_path"),
                        permission_method=row.get("permission_method"),
                        sort_order=row.get("sort_order", 0),
                        status=row.get("status", "active"),
                    )
                    session.add(menu)
                    await session.flush()
                    menu_by_code[menu.code] = menu
                    added_menus += 1
                menu_codes = set(menu_by_code)

            existing_rules = {
                (row.ptype, row.v0, row.v1, row.v2, row.v3, row.v4, row.v5)
                for row in (await session.scalars(select(CasbinRule))).all()
            }
            for row in rules_data:
                rule = {
                    "ptype": row["ptype"],
                    "v0": row["v0"],
                    "v1": row["v1"],
                    "v2": row["v2"],
                    "v3": row.get("v3", ""),
                    "v4": row.get("v4", ""),
                    "v5": row.get("v5", ""),
                }
                if rule["ptype"] != "p":
                    raise ValueError("初始权限数据只允许写入 Casbin p 策略")
                if rule["v0"] not in roles:
                    raise ValueError(f"权限策略引用了未定义的角色：{rule['v0']}")
                if rule["v2"] == "MENU" and rule["v1"] != "/__menu__/*":
                    menu_code = rule["v1"].removeprefix("/__menu__/")
                    if menu_code not in menu_codes:
                        skipped_menu_rules += 1
                        continue

                key = tuple(
                    rule[field]
                    for field in ("ptype", "v0", "v1", "v2", "v3", "v4", "v5")
                )
                if key in existing_rules:
                    continue
                session.add(CasbinRule(**rule))
                existing_rules.add(key)
                added_rules += 1

            if added_rules:
                revision = await session.get(PolicyRevision, 1, with_for_update=True)
                if revision is None:
                    session.add(PolicyRevision(id=1, version=1))
                else:
                    revision.version += 1

            await session.commit()
    finally:
        await engine.dispose()

    print(
        "初始数据处理完成："
        f"新增角色 {added_roles} 个，新增菜单 {added_menus} 个，"
        f"新增 Casbin 策略 {added_rules} 条。"
    )
    if skipped_menu_rules:
        print(f"跳过 {skipped_menu_rules} 条引用现有菜单中不存在编码的菜单策略。")


def main() -> None:
    parser = argparse.ArgumentParser(description="初始化开发环境的角色、菜单和 Casbin 策略")
    parser.add_argument(
        "--env",
        choices=("dev",),
        default="dev",
        help="配置环境，当前仅支持 dev",
    )
    parser.add_argument("--fresh-install", action="store_true",
                        help="使用部署环境的 APP_ENV_FILE，仅初始化全新安装")
    args = parser.parse_args()
    if args.fresh_install:
        if not os.environ.get("APP_ENV_FILE"):
            raise SystemExit("请显式指定部署的 APP_ENV_FILE")
        asyncio.run(seed_data(fresh_install=True))
        return

    env_file = BACKEND_ROOT / "env" / f".env.{args.env}"
    if not env_file.is_file():
        raise SystemExit(f"找不到环境配置文件：{env_file}")
    os.environ["APP_ENV_FILE"] = str(env_file)
    asyncio.run(seed_data())


if __name__ == "__main__":
    main()
