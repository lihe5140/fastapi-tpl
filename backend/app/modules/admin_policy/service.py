from collections import defaultdict
from dataclasses import dataclass

from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin_auth.models import AdminAccount
from app.modules.admin_policy.models import AdminApiResource, AdminMenu, AdminRole, CasbinRule
from app.modules.admin_policy.permissions import ACTIONS, BASE_APIS, TOOL_MENUS
from app.modules.admin_policy.resources import MENU_POLICY_ACTION, keymatch_path, menu_policy_path
from app.modules.admin_policy.schemas import ActionOption, MenuGrant, PermissionNode

Rule = tuple[str, str]


@dataclass
class RoleScope:
    roles: dict[str, AdminRole]
    members: dict[str, set[int]]
    rules: dict[str, set[Rule]]
    actor: str

    @property
    def root(self) -> bool:
        return self.actor == "super_admin"

    def allows(self, grants: set[Rule]) -> bool:
        return self.root or grants <= self.rules[self.actor]

    def manages(self, code: str) -> bool:
        return self.root or (code != "super_admin" and self.allows(self.rules[code]))

    def require(self, request: Request, code: str) -> None:
        resource = request.app.state.permission_resources[code]
        if not self.allows({(keymatch_path(resource.path), resource.method)}):
            raise HTTPException(403, "缺少该操作的授权")


async def load_scope(session: AsyncSession, actor_id: int, *, lock: bool = False) -> RoleScope:
    # Serialize membership and policy edits using the same lock order.
    roles_query = select(AdminRole).order_by(AdminRole.id)
    rules_query = select(CasbinRule).order_by(CasbinRule.id)
    if lock:
        roles_query = roles_query.with_for_update()
        rules_query = rules_query.with_for_update()
    roles = {r.code: r for r in await session.scalars(roles_query)}
    if lock:
        # A disabled administrator must not complete a concurrent role/account change.
        actor = await session.get(
            AdminAccount, actor_id, with_for_update=True, populate_existing=True
        )
        if (
            not actor
            or actor.status != "active"
            or actor.deleted_at is not None
            or actor.must_change_password
        ):
            raise HTTPException(403, "当前管理员已不可用")
    members: dict[str, set[int]] = defaultdict(set)
    rules: dict[str, set[Rule]] = defaultdict(set)
    for row in await session.scalars(rules_query):
        if row.ptype == "g":
            members[row.v1].add(int(row.v0))
        elif row.ptype == "p":
            rules[row.v0].add((row.v1, row.v2))
    actors = [code for code, ids in members.items() if actor_id in ids]
    if len(actors) != 1 or actors[0] not in roles or roles[actors[0]].status != "active":
        raise HTTPException(403, "当前角色不可用")
    return RoleScope(roles, members, rules, actors[0])


def menu_rule(code: str) -> Rule:
    return menu_policy_path(code), MENU_POLICY_ACTION


@dataclass
class GrantCatalog:
    menus: list[AdminMenu]
    resources: dict[str, Rule]

    @classmethod
    async def load(
        cls, session: AsyncSession, request: Request, *, lock: bool = False
    ) -> "GrantCatalog":
        catalog = request.app.state.permission_resources
        query = select(AdminApiResource).where(AdminApiResource.status == "active")
        rows = await session.scalars(query.with_for_update() if lock else query)
        resources = {
            r.code: (keymatch_path(r.path), r.method)
            for r in rows
            if r.code in catalog
            and (r.method, r.path) == (catalog[r.code].method, catalog[r.code].path)
        }
        menus = await session.scalars(
            select(AdminMenu).order_by(AdminMenu.sort_order, AdminMenu.id)
        )
        return cls(
            [
                m
                for m in menus
                if request.app.state.settings.developer_tools or m.code not in TOOL_MENUS
            ],
            resources,
        )

    def actions(self, menu: AdminMenu) -> dict[str, tuple[str, ...]]:
        if menu.menu_type == "catalog":
            return {}
        return ACTIONS.get(menu.code, {"view": ("查看",)})

    def api_rules(self, codes: set[str]) -> set[Rule]:
        if not codes <= self.resources.keys():
            raise HTTPException(409, "权限资源未同步，请检查路由及资源目录")
        return {self.resources[c] for c in codes}

    def tree(self, scope: RoleScope) -> list[PermissionNode]:
        nodes = {}
        for menu in self.menus:
            actions = self.actions(menu)
            options = []
            for code, action in actions.items():
                required = set(actions["view"][1:] + action[1:])
                enabled = required <= self.resources.keys() and scope.allows(
                    {menu_rule(menu.code)} | self.api_rules(required)
                )
                implied = [
                    other
                    for other, definition in actions.items()
                    if other != code and set(definition[1:]) <= required
                ]
                options.append(
                    ActionOption(code=code, name=action[0], disabled=not enabled, requires=implied)
                )
            nodes[menu.id] = PermissionNode(
                code=menu.code, name=menu.name, icon=menu.icon, actions=options, children=[]
            )
        roots = []
        for menu in self.menus:
            if menu.parent_id in nodes:
                nodes[menu.parent_id].children.append(nodes[menu.id])
            else:
                roots.append(nodes[menu.id])
        return roots

    def selected(self, rules: set[Rule]) -> list[MenuGrant]:
        result = []
        for menu in self.menus:
            if menu_rule(menu.code) not in rules or menu.menu_type == "catalog":
                continue
            actions = [
                key
                for key, action in self.actions(menu).items()
                if all(self.resources.get(code) in rules for code in action[1:])
            ]
            if actions:
                result.append(MenuGrant(menu_code=menu.code, actions=actions))
        return result

    def resolve(self, grants: list[MenuGrant], previous: set[Rule], scope: RoleScope) -> set[Rule]:
        menus = {m.code: m for m in self.menus}
        selected = set()
        required = set(BASE_APIS)
        for grant in grants:
            menu = menus.get(grant.menu_code)
            if not menu or menu.menu_type == "catalog" or not grant.actions:
                raise HTTPException(422, "请选择有效菜单及操作")
            actions = self.actions(menu)
            selected.add(menu_rule(menu.code))
            for action in {*grant.actions, "view"}:
                if action not in actions:
                    raise HTTPException(422, "未知的菜单操作")
                required.update(actions[action][1:])
        selected.update(self.api_rules(required))
        if not scope.allows(selected):
            raise HTTPException(403, "不能授予超出自身范围的权限")
        # Preserve grants outside this editor (e.g. hidden developer tools).
        managed = {menu_rule(m.code) for m in self.menus}
        for menu in self.menus:
            for definition in self.actions(menu).values():
                managed.update(self.resources[c] for c in definition[1:] if c in self.resources)
        return (previous - managed) | selected
