"""Run from backend with an explicit disposable Redis and a local MySQL server."""

import argparse
import hashlib
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen

import pymysql
from overlay import BEFORE_INITIAL, HERE, ROOT, backend, frontend, legacy_checkout

sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import get_settings  # noqa: E402

API = "/api/v1/admin"
DEVICE = API + "/equipment"
ITEM = {"name": "仓库扫码器", "serial": "WH-001"}
FILE = b"private equipment inventory"
BRAND = "演练企业"
RTO = 120
MENU_CODES = {
    "admin": "system",
    "admin.accounts": "system.accounts",
    "admin.departments": "system.departments",
    "admin.permissions": "developer",
    "admin.roles": "system.roles",
    "admin.menus": "system.menus",
    "admin.api_resources": "developer.resources",
    "admin.policies": "developer.policies",
    "admin.logs": "logs",
    "admin.logs.login": "logs.login",
    "admin.logs.operation": "logs.operation",
}


@contextmanager
def database():
    cfg = get_settings()
    if cfg.database_host not in ("127.0.0.1", "localhost") or cfg.environment not in (
        "dev",
        "test",
    ):
        raise RuntimeError("Local test server required")
    name = "tpl_check_upgrade_" + secrets.token_hex(8)
    with (
        pymysql.connect(
            host=cfg.database_host,
            port=cfg.database_port,
            user=cfg.database_user,
            password=cfg.database_password.get_secret_value(),
            autocommit=True,
            charset="utf8mb4",
        ) as conn,
        conn.cursor() as db,
    ):
        db.execute(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4")
        try:
            conn.select_db(name)
            os.environ["DATABASE_NAME"] = name
            yield db
        finally:
            db.execute(f"DROP DATABASE `{name}`")


def rows(db, sql):
    db.execute(sql)
    return db.fetchall()


def snapshot(db):
    # A stopped, tiny fixture only. Preserve native types and auto-increment positions.
    return {
        table: (
            rows(db, f"SHOW CREATE TABLE `{table}`")[0][1],
            sorted(rows(db, f"SELECT * FROM `{table}`"), key=repr),
        )
        for (table,) in rows(db, "SHOW TABLES")
    }


def restore(db, backup):
    db.execute("SET FOREIGN_KEY_CHECKS=0")
    try:
        for ddl, _records in backup.values():
            db.execute(ddl)
        for table, (_, records) in backup.items():
            if records:
                # MySQL recomputes generated columns (e.g. admin_department.parent_key).
                columns = rows(db, f"SHOW COLUMNS FROM `{table}`")
                writable = [
                    i
                    for i, col in enumerate(columns)
                    if "STORED GENERATED" not in col[5] and "VIRTUAL GENERATED" not in col[5]
                ]
                names = ",".join(f"`{columns[i][0]}`" for i in writable)
                params = ",".join(["%s"] * len(writable))
                db.executemany(
                    f"INSERT INTO `{table}` ({names}) VALUES ({params})",
                    [tuple(record[i] for i in writable) for record in records],
                )
    finally:
        db.execute("SET FOREIGN_KEY_CHECKS=1")
    assert snapshot(db) == backup


def run(folder, *args):
    subprocess.run([sys.executable, *args], cwd=folder, check=True)


@contextmanager
def serve(folder):
    from tests import release_smoke as api

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    api.origin = "http://127.0.0.1:" + port
    with subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            port,
            "--log-level",
            "warning",
        ],
        cwd=folder,
    ) as server:
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("API startup failed")
                try:
                    with urlopen(api.origin + "/health/ready", timeout=2):
                        break
                except URLError:
                    time.sleep(0.2)
            assert api.call("GET", "/health/ready")["status"] == "ready"
            api.call("GET", "/health/live")
            yield api
        finally:
            server.terminate()


def populate(api):
    root = api.login("smoke_owner", "Owner-test-only")["access_token"]
    api.call("POST", API + "/departments", token=root, data={"name": "设备部"}, status=201)
    api.call(
        "PUT",
        API + "/settings/groups/basic",
        token=root,
        data={"revision": 0, "values": {"system_name": BRAND}},
    )
    upload = (
        b'--test-profile\r\nContent-Disposition: form-data; name="file"; filename="test.txt"'
        b"\r\nContent-Type: application/octet-stream\r\n\r\n" + FILE + b"\r\n--test-profile--\r\n"
    )
    code = api.call("POST", API + "/files/upload", token=root, data=upload, status=201)["file_code"]
    tokens = {}
    for name, actions in [("reader", ["view"]), ("writer", ["view", "create"])]:
        role = api.call(
            "POST",
            API + "/roles",
            token=root,
            status=201,
            data={"name": name, "permissions": [{"menu_code": "equipment", "actions": actions}]},
        )
        password = "Initial-test-only"
        api.call(
            "POST",
            API + "/accounts",
            token=root,
            status=201,
            data=dict(username=name, password=password, role_id=role["id"]),
        )
        api.call(
            "POST",
            API + "/auth/password",
            token=api.login(name, password)["access_token"],
            data={"current_password": password, "new_password": "Changed-test-only"},
            status=204,
        )
        tokens[name] = api.login(name, "Changed-test-only")["access_token"]
    item = api.call("POST", DEVICE, token=tokens["writer"], data=ITEM, status=201)
    assert item == dict(ITEM, id=item["id"])
    credentials = dict(identifier="client@example.com", password="Client-test-only")
    api.call("POST", "/api/v1/app/auth/register", data=dict(credentials, identity_type="email"))
    client = api.call("POST", "/api/v1/app/auth/login", data=credentials)
    return tokens, item, code, client["access_token"]


def verify(api, tokens, item, code, client):
    api.call("GET", "/api/v1/app/auth/me", token=client)
    api.call("GET", DEVICE, token=client, status=401)
    api.call("GET", "/api/v1/app/auth/me", token=tokens["reader"], status=401)
    assert api.call("GET", "/api/v1/public/settings")["system_name"] == BRAND
    api.call("GET", DEVICE, status=401)
    api.call("POST", DEVICE, data=ITEM, status=401)
    for name, token in tokens.items():
        menus = api.call("GET", API + "/menus/current", token=token)
        assert [m["path"] for m in menus] == ["/equipment"]
        page = api.call("GET", DEVICE + "?page_size=1", token=token)
        assert page == {"items": [item], "total": 1, "can_create": name == "writer"}
        api.call("POST", DEVICE, token=token, data=ITEM, status=403 if name == "reader" else 409)
    root = api.login("smoke_owner", "Owner-test-only")["access_token"]
    roles = api.call("GET", API + "/roles", token=root)
    assert api.call("GET", API + "/roles?page=1&page_size=20", token=root)["items"] == roles
    content = api.call("GET", API + "/files/" + code + "/download", token=root)
    assert hashlib.sha256(content).digest() == hashlib.sha256(FILE).digest()


def grants(db, *, expect_upgrade=False):
    result = {}
    for table in ("casbin_rule", "admin_menu", "policy_revision", "admin_api_resources"):
        with db.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            result[table] = rows(cursor, f"SELECT * FROM {table} ORDER BY id")
    if expect_upgrade:
        # Only the approved menu paths may differ. Compare every other column as before.
        seed = json.loads((ROOT / "backend/scripts/data/menus.json").read_text())
        legacy = {new: old for old, new in MENU_CODES.items()}
        paths = {legacy.get(menu["code"], menu["code"]): menu["path"] for menu in seed}
        changed = 0
        for menu in result["admin_menu"]:
            if menu["code"] in paths and menu["path"] != paths[menu["code"]]:
                changed += 1
                menu["path"] = paths[menu["code"]]
        assert changed == 11
    return result


def check_menu_upgrade(db, template):
    run(template, "-m", "alembic", "upgrade", "0012_users")
    db.execute("""
        INSERT INTO admin_menu
            (code,name,path,menu_type,sort_order,status,created_at,updated_at)
        VALUES
            ('admin.roles','角色','/admin/roles','menu',1,'active',NOW(),NOW()),
            ('admin.menus','定制菜单','/custom/menus','menu',2,'active',NOW(),NOW()),
            ('admin.accounts','账号','/admin/accounts','menu',3,'active',NOW(),NOW()),
            ('custom.accounts','企业账号','/system/accounts','menu',4,'active',NOW(),NOW()),
            ('admin.logs','外链','/admin/logs','link',5,'active',NOW(),NOW())
    """)
    before = grants(db)
    run(template, "-m", "alembic", "upgrade", "0013_menu_paths")
    assert dict(rows(db, "SELECT code,path FROM admin_menu")) == {
        "admin.roles": "/system/roles",
        "admin.menus": "/custom/menus",
        "admin.accounts": "/admin/accounts",
        "custom.accounts": "/system/accounts",
        "admin.logs": "/admin/logs",
    }
    db.execute("""
        INSERT INTO admin_menu
            (code,name,path,menu_type,sort_order,status,created_at,updated_at)
        VALUES
            ('admin.permissions','开发工具','/system/developer','catalog',1,'active',NOW(),NOW()),
            ('admin.policies','策略','/company/policies','menu',2,'active',NOW(),NOW()),
            ('admin.api_resources','资源','/system/developer/resources',
             'menu',3,'active',NOW(),NOW()),
            ('custom.resources','定制资源','/developer/resources','menu',4,'active',NOW(),NOW())
    """)
    original = grants(db)
    run(template, "-m", "alembic", "upgrade", "0014_developer")
    paths = dict(rows(db, "SELECT code,path FROM admin_menu"))
    assert paths["admin.permissions"] == "/developer"
    assert paths["admin.policies"] == "/company/policies"
    assert paths["admin.api_resources"] == "/system/developer/resources"
    run(template, "-m", "alembic", "downgrade", "0013_menu_paths")
    assert grants(db) == original
    db.execute("""
        DELETE FROM admin_menu WHERE code IN
            ('admin.permissions','admin.policies','admin.api_resources','custom.resources')
    """)
    run(template, "-m", "alembic", "downgrade", "0012_users")
    assert grants(db) == before


def check_prefix(db, archived):
    """在独立库验证单一基线、旧库切换、冲突保护、往返改名和降级。"""
    backend_dir = archived

    def command(prefix, module, *args, fails=""):
        result = subprocess.run(
            [sys.executable, "-m", module, *args],
            cwd=backend_dir,
            env={**os.environ, "DATABASE_TABLE_PREFIX": prefix},
            capture_output=True,
            text=True,
        )
        if fails:
            assert result.returncode != 0 and fails in result.stderr, result.stderr
        elif result.returncode:
            raise RuntimeError(result.stderr)

    command("", "alembic", "upgrade", "0001_initial")
    backend_dir = ROOT / "backend"
    command("", "alembic", "upgrade", "head", fails="scripts.rebase_dev")
    command("", "scripts.rebase_dev", "--apply", fails="数据库结构与当前模型不一致")
    backend_dir = archived
    command("", "scripts.seed_data", "--fresh-install")
    original = {k: v[1] for k, v in snapshot(db).items() if k != "alembic_version"}
    assert len(original) == 24 and original["casbin_rule"]

    def verify(prefix):
        current = snapshot(db)
        assert set(current) == {"alembic_version", *(prefix + k for k in original)}
        for name, data in original.items():
            assert current[prefix + name][1] == data, name
        if backend_dir != archived:
            assert current["alembic_version"][1] == [("0002_user_username",)]
            command(prefix, "alembic", "check")

    # 在隔离测试库模拟上一轮同名的 23 表基线和后续开发修订。
    db.execute("DROP TABLE user_management")
    command("", "alembic", "upgrade", "head", fails="scripts.rebase_dev")
    command("", "scripts.rebase_dev")
    assert not rows(db, "SHOW TABLES LIKE 'user_management'")
    command("", "scripts.rebase_dev", "--apply")
    verify("")
    db.execute("ALTER TABLE user_management COMMENT = '客户端用户内部管理信息'")
    db.execute("ALTER TABLE user_management MODIFY user_id BIGINT NOT NULL COMMENT '客户端用户 ID'")
    for revision in ("0002_user_management", "0003_user_labels"):
        db.execute("UPDATE alembic_version SET version_num=%s", (revision,))
        command("", "scripts.rebase_dev", "--apply")
        verify("")
    command("", "alembic", "upgrade", "head")
    command("", "scripts.rename_tables", "--to", "tpl_", "--apply")
    # 验证新装的授权在降级、冲突终止、升级后保留相同的主键与操作。
    db.execute(
        "INSERT INTO tpl_casbin_rule(ptype,v0,v1,v2,v3,v4,v5) "
        "VALUES ('p','operator','/__menu__/system.accounts','MENU','','','')"
    )
    grant_id = db.lastrowid
    command("tpl_", "alembic", "downgrade", "0002_asset_example")
    assert rows(db, f"SELECT v1 FROM tpl_casbin_rule WHERE id={grant_id}") == (
        ("/__menu__/admin.accounts",),
    )
    db.execute(
        "INSERT INTO tpl_admin_menu(code,name,path,menu_type,sort_order,status,"
        "created_at,updated_at) VALUES ('logs.operation','企业自定义',"
        "'/custom','menu',0,'active',NOW(),NOW())"
    )
    previous = snapshot(db)
    command("tpl_", "alembic", "upgrade", "head", fails="目标菜单编码或授权已存在")
    assert snapshot(db) == previous
    db.execute("DELETE FROM tpl_admin_menu WHERE code='logs.operation'")
    command("tpl_", "alembic", "downgrade", "0001_initial")
    db.execute("UPDATE alembic_version SET version_num='0004_table_prefix'")
    command("tpl_", "scripts.rebase_dev")
    assert rows(db, "SELECT version_num FROM alembic_version") == (("0004_table_prefix",),)
    command("tpl_", "scripts.rebase_dev", "--apply")
    command("tpl_", "scripts.rebase_dev", "--apply")
    command("tpl_", "alembic", "upgrade", "head")
    assert rows(db, f"SELECT v1 FROM tpl_casbin_rule WHERE id={grant_id}") == (
        ("/__menu__/system.accounts",),
    )
    db.execute("DELETE FROM tpl_casbin_rule WHERE id=%s", (grant_id,))
    updated = snapshot(db)["tpl_policy_revision"][1]
    assert updated[0][1] == original["policy_revision"][0][1] + 2
    original["policy_revision"] = updated
    verify("tpl_")
    backend_dir = ROOT / "backend"
    before_switch = snapshot(db)
    command("tpl_", "alembic", "upgrade", "head", fails="scripts.rebase_dev")
    command("tpl_", "scripts.rebase_dev")
    assert snapshot(db) == before_switch
    command("tpl_", "scripts.rebase_dev", "--apply")
    command("tpl_", "scripts.rebase_dev", "--apply")
    command("tpl_", "alembic", "upgrade", "head")
    verify("tpl_")
    command("", "alembic", "upgrade", "head", fails="DATABASE_TABLE_PREFIX")
    command("tpl_", "scripts.rename_tables", "--to", "shop_")
    verify("tpl_")
    db.execute("CREATE TABLE shop_admin_account (id INT PRIMARY KEY)")
    command("tpl_", "scripts.rename_tables", "--to", "shop_", "--apply", fails="目标已存在")
    db.execute("DROP TABLE shop_admin_account")
    verify("tpl_")
    for old, new in [("tpl_", "shop_"), ("shop_", ""), ("", "user_")]:
        command(old, "scripts.rename_tables", "--to", new, "--apply")
        verify(new)
    command("user_", "alembic", "downgrade", "base")
    assert rows(db, "SHOW TABLES") == (("alembic_version",),)
    print("Prefix migration, conflict protection and rollback passed.")


def check_equipment_menu(new):
    with database() as db:
        run(ROOT / "backend", "-m", "alembic", "upgrade", "head")
        run(ROOT / "backend", "-m", "scripts.seed_data", "--fresh-install")
        run(new, "-m", "alembic", "upgrade", "head")
        assert rows(db, "SELECT path FROM admin_menu WHERE code='equipment'") == (("/equipment",),)


def drill(tmp, archived):
    old, new = tmp / "old", tmp / "new"
    bridge = legacy_checkout(tmp / "bridge")
    backend(old, legacy=bridge)
    backend(new)
    # 用合并前提交的原始模板与企业合并链完成最后一轮增量升级。
    previous = tmp / "previous-enterprise"
    subprocess.run(
        [
            sys.executable,
            "-c",
            "from overlay import backend; from pathlib import Path; import sys; "
            "backend(Path(sys.argv[1]))",
            previous,
        ],
        cwd=archived.parent / "examples/enterprise",
        check=True,
    )
    # 验证企业扩展在带前缀的新基线上可以直接安装。
    with database() as db:
        for args in [("upgrade", "head"), ("check",)]:
            subprocess.run(
                [sys.executable, "-m", "alembic", *args],
                cwd=new,
                env={**os.environ, "DATABASE_TABLE_PREFIX": "tpl_"},
                check=True,
            )
        assert rows(db, "SHOW TABLES LIKE 'tpl_equipment'") == (("tpl_equipment",),)
    # 已初始化过新版系统管理目录的模板也可以单独追加企业示例。
    check_equipment_menu(new)
    files = tmp / "private"
    os.environ.update(
        STORAGE_LOCAL_ROOT=str(files),
        STORAGE_DEFAULT="local",
        SMOKE_ORIGIN="",
        USER_REGISTRATION_ENABLED="true",
        AVATAR_DIR=str(tmp / "avatars"),
        PERMISSION_RESOURCE_SYNC_MODE="check",
        ADMIN_JWT_SECRET_KEY=secrets.token_hex(32),
        USER_JWT_SECRET_KEY=secrets.token_hex(32),
    )
    with database() as db:
        template = ROOT / "backend"
        run(template, "-m", "alembic", "upgrade", "head")
        run(template, "-m", "alembic", "downgrade", "base")
        assert rows(db, "SHOW TABLES") == (("alembic_version",),)
        run(template, "-m", "alembic", "upgrade", "head")
        run(template, "-m", "alembic", "check")
    with database() as db:
        run(old, "-m", "alembic", "upgrade", "0001_initial")
        rejected = subprocess.run(
            [sys.executable, "-m", "scripts.rebase_dev", "--apply"],
            cwd=template,
            capture_output=True,
            text=True,
        )
        assert rejected.returncode != 0 and "数据库结构与当前模型不一致" in rejected.stderr
        assert rows(db, "SELECT version_num FROM alembic_version") == (("0001_initial",),)
        run(old, "-m", "alembic", "upgrade", "0011_department")
        db.execute(
            "INSERT INTO user_account(mobile,status,registered_at,created_at,updated_at) "
            "VALUES ('13900000001','active',NOW(),NOW(),NOW())"
        )
        db.execute(
            "INSERT INTO user_refresh_token(account_id,token_hash,"
            "token_family,expires_at,created_at) "
            "SELECT id,'fixture','fixture',NOW()+INTERVAL 1 DAY,NOW() FROM user_account"
        )
        check_menu_upgrade(db, bridge)
        run(bridge, "-m", "alembic", "upgrade", "head")
        template = ROOT / "backend"
        run(archived, "-m", "scripts.rebase_dev")
        assert rows(db, "SELECT version_num FROM alembic_version") == (("0014_developer",),)
        run(archived, "-m", "scripts.rebase_dev", "--apply")
        run(archived, "-m", "alembic", "upgrade", "head")
        run(template, "-m", "scripts.rebase_dev", "--apply")
        assert rows(db, "SELECT version_num FROM alembic_version") == (("0001_initial",),)
        run(template, "-m", "alembic", "upgrade", "head")
        run(template, "-m", "alembic", "check")
        run(new, "-m", "alembic", "upgrade", "head")
        assert dict(rows(db, "SELECT code,path FROM admin_menu")) == {
            "system.roles": "/system/roles",
            "system.menus": "/custom/menus",
            "system.accounts": "/admin/accounts",
            "custom.accounts": "/system/accounts",
            "admin.logs": "/admin/logs",
        }
        assert rows(
            db, "SELECT username=CONCAT('user_',id),username_changed_at FROM user_account"
        ) == ((1, None),)
        assert rows(db, "SELECT revoked_at IS NOT NULL FROM user_refresh_token") == ((1,),)
        assert rows(
            db,
            "SELECT mobile,session_version,must_change_password,password_changed_at "
            "FROM user_account",
        ) == (("13900000001", 0, 0, None),)
        run(new, "-m", "alembic", "check")
    with database() as db:
        run(old, "-m", "alembic", "upgrade", "head")
        run(old, "-m", "scripts.seed_data", "--fresh-install")
        run(old, "-m", "scripts.sync_resources")
        run(
            old,
            "-c",
            "import asyncio; from scripts.create_admin import create_admin; "
            'asyncio.run(create_admin("smoke_owner","Owner-test-only",None))',
        )
        # Offline deliberate removal of one default grant before any instance starts.
        assert (
            db.execute(
                "DELETE FROM casbin_rule WHERE ptype='p' AND v0='operator' "
                "AND v1='/api/v1/admin/auth/logout' AND v2='POST'"
            )
            == 1
        )
        db.execute("UPDATE policy_revision SET version=version+1 WHERE id=1")
        with serve(old) as api:
            sample = populate(api)
            verify(api, *sample)
        assert rows(
            db,
            "SELECT username FROM sys_operation_log WHERE module='equipment' "
            "AND operation='create'",
        ) == (("writer",),)
        before = grants(db, expect_upgrade=True)
        backup = snapshot(db)
        shutil.copytree(files, tmp / "backup")
        for migration in (bridge.parent / "examples/enterprise").glob("enterprise_*.py"):
            shutil.copy(migration, bridge / "migrations/versions")
        run(bridge, "-m", "alembic", "upgrade", "head")
        assert grants(db) == before
        run(previous, "-m", "scripts.rebase_dev", "--apply")
        run(previous, "-m", "alembic", "upgrade", "head")
        run(new, "-m", "scripts.rebase_dev", "--apply")
        assert rows(db, "SELECT version_num FROM alembic_version") == (("enterprise_01",),)
        run(new, "-m", "alembic", "upgrade", "head")
        run(new, "-m", "scripts.sync_resources")
        after = grants(db)
        before["policy_revision"][0]["version"] += 1
        before["policy_revision"][0]["updated_at"] = after["policy_revision"][0]["updated_at"]
        for rule in before["casbin_rule"]:
            if rule["ptype"] == "p" and rule["v2"] == "MENU":
                legacy_code = rule["v1"].removeprefix("/__menu__/")
                if legacy_code in MENU_CODES:
                    rule["v1"] = "/__menu__/" + MENU_CODES[legacy_code]
        for menu in before["admin_menu"]:
            menu["code"] = MENU_CODES.get(menu["code"], menu["code"])
            if menu["code"] == "users.accounts" and menu["name"] == "客户端用户":
                menu["name"] = "用户管理"
        for key in ("casbin_rule", "admin_menu", "policy_revision"):
            assert after[key] == before[key]
        old_api = {r["code"]: r for r in before["admin_api_resources"]}
        new_api = {r["code"]: r for r in after["admin_api_resources"]}
        assert new_api.keys() - old_api.keys() == {
            "user.account.management",
            "user.account.remark",
            "assets.status",
            "assets.detail",
            "assets.update",
            "assets.delete",
            "system.log.operation.detail",
            "system.log.operation.payload",
        }
        from app.main import app

        # 旧库的空说明按模板路由补齐，其他字段仍与原记录逐项比对。
        descriptions = app.state.permission_resources
        for code, resource in old_api.items():
            if code in {"user.account.update", "user.account.delete"}:
                assert new_api[code]["status"] == "inactive"
            else:
                expected = dict(resource)
                if not resource["description"] and code in descriptions:
                    expected["description"] = descriptions[code].description
                    expected["updated_at"] = new_api[code]["updated_at"]
                if code.startswith("system.config.log."):
                    expected["name"] = resource["name"].replace("日志保留", "日志配置")
                    expected["description"] = descriptions[code].description
                    expected["updated_at"] = new_api[code]["updated_at"]
                if code.startswith("user.account.") and resource["group_name"] == "客户端用户":
                    expected["group_name"] = "用户"
                    expected["name"] = resource["name"].replace("客户端用户", "用户")
                    expected["updated_at"] = new_api[code]["updated_at"]
                assert expected == new_api[code], code
        for _ in range(2):
            run(new, "-m", "alembic", "upgrade", "head")
            run(new, "-m", "scripts.sync_resources", "--check-only")
            assert grants(db) == after
        run(new, "-m", "alembic", "check")
        run(new, "-m", "unittest", "tests.test_architecture")
        for _ in range(2):
            run(new, "-m", "scripts.seed_asset_categories")
        db.execute("INSERT INTO asset (name) VALUES ('historical')")
        historical = db.lastrowid
        from unittest.mock import patch

        with patch.dict(os.environ, ASSETS_ENABLED="false"), serve(new) as api:
            root = api.login("smoke_owner", "Owner-test-only")["access_token"]
            assert (
                api.call("GET", API + "/assets", token=root, status=404)["code"]
                == "ASSETS_DISABLED"
            )
            assert all(
                m["path"] != "/assets" for m in api.call("GET", API + "/menus/current", token=root)
            )
        with patch.dict(os.environ, ASSET_DATA_SCOPE="self"), serve(new) as api:
            root = api.login("smoke_owner", "Owner-test-only")["access_token"]
            path = API + "/assets"
            assert api.call("GET", path, token=root)["total"] == 0
            api.call("GET", f"{path}/{historical}", token=root, status=404)
            own = api.call("POST", path, token=root, data={"name": "owned"}, status=201)
            api.call(
                "POST",
                path + "/batch-status",
                token=root,
                data={"ids": [historical, own["id"]], "status": "disabled"},
                status=404,
            )
            assert api.call("GET", path, token=root)["items"][0]["status"] == "active"
        with serve(new) as api:
            verify(api, *sample)
            if os.environ.get("CHECK_UI") == "1":
                subprocess.run(
                    ["node", HERE / "browser.cjs", api.origin],
                    cwd=tmp / "frontend-admin",
                    check=True,
                )
    start = time.monotonic()
    with database() as db:
        restore(db, backup)
        os.environ["STORAGE_LOCAL_ROOT"] = str(tmp / "restored")
        shutil.copytree(tmp / "backup", tmp / "restored")
        with serve(old) as api:
            verify(api, *sample)
        elapsed = time.monotonic() - start
        print(f"Restored {len(backup)} tables and private file in {elapsed:.2f}s. No lost rows.")
        assert elapsed <= RTO


if __name__ == "__main__":
    if (
        not __debug__
        or not os.getenv("REDIS_URL")
        or not Path(os.environ["APP_ENV_FILE"]).is_absolute()
    ):
        raise SystemExit("Require assertions, explicit test REDIS_URL and absolute APP_ENV_FILE")
    parser = argparse.ArgumentParser()
    parser.add_argument("--install-only", action="store_true")
    if parser.parse_args().install_only:
        with database():
            subprocess.run(["bash", ROOT / "scripts/check_install.sh"], check=True)
        sys.exit(0)
    # 旧版夹具的原生 SQL 固定使用无前缀表名。
    os.environ["DATABASE_TABLE_PREFIX"] = ""
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        archived = legacy_checkout(tmp / "before-initial", BEFORE_INITIAL)
        with database() as prefix_db:
            check_prefix(prefix_db, archived)
        if os.environ.get("CHECK_UI") == "1":
            ui = tmp / "frontend-admin"
            frontend(ui)
            shutil.copy(ROOT / "VERSION", tmp)
            for cmd in (["install", "--frozen-lockfile"], ["run", "tsc"], ["run", "build"]):
                subprocess.run(["pnpm", *cmd], cwd=ui, check=True)
        drill(tmp, archived)
