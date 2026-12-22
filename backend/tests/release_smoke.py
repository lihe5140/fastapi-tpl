"""Exercise a running local server against an isolated release-check database."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from io import BytesIO
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image

origin = os.environ["SMOKE_ORIGIN"]
prefix = "/api/v1/admin"


def call(method, path, *, data=None, token=None, status=200):
    headers = {"Content-Type": "application/json"}
    if isinstance(data, bytes):
        headers["Content-Type"] = "multipart/form-data; boundary=test-profile"
    elif data is not None:
        data = json.dumps(data).encode()
    if token:
        headers["Authorization"] = "Bearer " + token
    request = Request(
        origin + path,
        method=method,
        headers=headers,
        data=data,
    )
    try:
        response = urlopen(request, timeout=15)
    except HTTPError as error:
        response = error
    with response:
        body = response.read()
        expected = status if isinstance(status, tuple) else (status,)
        assert response.status in expected, (method, path, response.status, status)
        if response.headers.get_content_type() in ("image/webp", "application/octet-stream"):
            return body
        result = json.loads(body) if body else None
        if response.status >= 400 and __name__ == "__main__":
            assert result["request_id"] == response.headers["X-Request-ID"]
            assert result["message"] and result["code"] and "detail" in result
        return result


def login(username, password):
    return call("POST", prefix + "/auth/login", data=dict(username=username, password=password))


def check_files(root, token, role_path):
    files = prefix + "/files"
    call("GET", files, status=401)
    call("GET", files, token=token, status=403)
    call(
        "PATCH",
        role_path,
        token=root,
        data={
            "permissions": [
                {
                    "menu_code": "files.list",
                    "actions": ["view", "upload", "delete", "download", "preview"],
                }
            ]
        },
    )
    call("GET", files + "/recycle", token=token, status=403)

    def upload(name, content, status):
        body = (
            (
                f'--test-profile\r\nContent-Disposition: form-data; name="file"; '
                f'filename="{name}"\r\n'
                "Content-Type: application/octet-stream\r\n\r\n"
            ).encode()
            + content
            + b"\r\n--test-profile--\r\n"
        )
        return call("POST", files + "/upload", token=token, data=body, status=status)

    upload("../test.txt", b"x", 422)
    upload("x.jpg", b"not an image", 422)
    upload("x.svg", b"<svg/>", 422)
    config = prefix + "/settings/groups/upload"
    call(
        "PUT",
        config,
        token=root,
        data={"revision": 0, "values": {"storage_default": "unknown"}},
        status=422,
    )
    call("PUT", config, token=root, data={"revision": 0, "values": {"enabled": False}}, status=200)
    upload("x.txt", b"hello", 403)
    call(
        "PUT",
        config,
        token=root,
        data={"revision": 1, "values": {"enabled": True, "file_max_size_mb": 1}},
    )
    upload("x.txt", b"x" * (1024 * 1024 + 1), 413)
    call("POST", config + "/reset", token=root, data={"revision": 2})
    image = BytesIO()
    Image.new("RGB", (4, 4), "red").save(image, "PNG")
    data = image.getvalue()
    avatar = prefix + "/auth/avatar"
    avatar_body = (
        b'--test-profile\r\nContent-Disposition: form-data; name="file"; filename="test.png"'
        b"\r\nContent-Type: image/png\r\n\r\n" + data + b"\r\n--test-profile--\r\n"
    )
    avatar_url = call("POST", avatar, token=token, data=avatar_body)["avatar"]
    avatar_file = files + "/" + avatar_url.rsplit("/", 1)[-1][:-5]
    assert call("GET", avatar_file + "/references", token=token) == ["个人中心头像"]
    call("DELETE", avatar_file, token=token, status=409)
    current = call("GET", config, token=root)
    switched = call(
        "PUT",
        config,
        token=root,
        data={"revision": current["revision"], "values": {"storage_default": "archive"}},
    )
    assert call("GET", avatar_url, token=token)
    call("DELETE", avatar, token=token)
    call("GET", avatar_file + "/detail", token=token, status=404)
    result = upload("image.png", data, 201)
    assert result["storage_name"] == "archive"
    call("POST", config + "/reset", token=root, data={"revision": switched["revision"]})
    code = result["file_code"]
    url = files + "/" + code
    assert (
        "object_key" not in result and call("GET", files + "?name=image", token=token)["total"] == 1
    )
    call("GET", url + "/detail", token=root, status=404)
    call("GET", url + "/download", token=root, status=404)
    assert call("GET", url + "/download", token=token) == data
    assert Image.open(BytesIO(call("GET", url + "/preview", token=token))).format == "WEBP"
    call("DELETE", url, token=token, status=204)
    call("GET", url + "/download", token=token, status=404)
    call("POST", url + "/restore", token=token, status=403)
    call(
        "PATCH",
        role_path,
        token=root,
        data={"permissions": [{"menu_code": "files.recycle", "actions": ["restore"]}]},
    )
    assert any(
        row["file_code"] == code for row in call("GET", files + "/recycle", token=token)["items"]
    )
    call("POST", url + "/restore", token=token)
    call("GET", files, token=token, status=403)


def check_dictionaries(root, token, role_path):
    types = prefix + "/dict-types"
    items = prefix + "/dict-items"
    options = prefix + "/dictionaries/"
    group = {"name": "测试字典", "code": "test_numeric", "value_type": "integer"}
    call("GET", types, status=401)
    call(
        "PATCH",
        role_path,
        token=root,
        data={"permissions": [{"menu_code": "settings.dictionaries", "actions": ["view"]}]},
    )
    call("GET", types, token=token)
    call("POST", types, token=token, data=group, status=403)
    call("GET", options + "test_numeric", token=token, status=403)
    created = call("POST", types, token=root, data=group, status=201)
    call("POST", types, token=root, data=group, status=409)
    path = f"{types}/{created['id']}"
    data = {"dict_type_id": created["id"], "label": "零", "value": 0, "is_default": True}
    call("POST", items, token=root, data={**data, "value": "0"}, status=422)
    first = call("POST", items, token=root, data=data, status=201)
    call("POST", items, token=root, data=data, status=409)
    call("DELETE", path, token=root, status=409)
    second = call("POST", items, token=root, data={**data, "label": "一", "value": 1}, status=201)
    rows = call("GET", path + "/items", token=token)
    assert [r["is_default"] for r in rows] == [False, True]
    call(
        "PATCH",
        role_path,
        token=root,
        data={"permissions": [{"menu_code": "assets", "actions": ["dictionary"]}]},
    )
    call("GET", types, token=token, status=403)
    assert [r["value"] for r in call("GET", options + "test_numeric", token=token)] == [0, 1]
    call("PATCH", items + "/" + str(second["id"]), token=root, data={"status": "disabled"})
    batch = call(
        "POST", options + "batch", token=token, data={"codes": ["test_numeric", "unknown"]}
    )
    assert batch["unknown"] == [] and [r["value"] for r in batch["test_numeric"]] == [0]
    call("PATCH", path, token=root, data={"status": "disabled"})
    assert call("GET", options + "test_numeric", token=token) == []
    for item in (first, second):
        call("DELETE", items + "/" + str(item["id"]), token=root, status=204)
    call("DELETE", path, token=root, status=204)


def check_mail(root, token, role_path):
    endpoint = prefix + "/settings/groups/mail"
    test = prefix + "/settings/mail/test"
    history = prefix + "/settings/history?group=mail"
    password = "smtp-test-only"
    recipient = "example@example.com"

    def grant(action):
        call(
            "PATCH",
            role_path,
            token=root,
            data={
                "permissions": [
                    {"menu_code": "settings.parameters", "actions": [action, "history"]}
                ]
            },
        )

    def update(revision, values, status=200):
        return call(
            "PUT",
            endpoint,
            token=token,
            data={"revision": revision, "values": values},
            status=status,
        )

    def send(revision, status):
        return call(
            "POST",
            test,
            token=token,
            data={"revision": revision, "recipient": recipient},
            status=status,
        )

    call("GET", endpoint, token=token, status=403)
    grant("mail_edit")
    send(0, 403)
    update(0, {"enabled": True}, 422)
    values = {
        "enabled": True,
        "smtp_host": "localhost",
        "smtp_port": 1465,
        "username": "service",
        "sender_email": "sender@example.com",
        "smtp_password": password,
    }
    update(0, {**values, "smtp_host": "smtp.example.com"}, 422)
    update(0, {**values, "sender_name": "bad\r\nBcc: name@example.com"}, 422)
    update(0, {**values, "sender_email": "invalid"}, 422)
    data = update(0, values)
    assert data["revision"] == 1 and password not in str(data)
    assert data["fields"]["smtp_password"]["configured"]
    assert "smtp_password" not in data["values"]
    update(1, {"username": "changed"}, 422)
    assert update(1, {"smtp_password": "", "sender_name": "测试"})["revision"] == 2
    assert update(2, {"smtp_password": "another-secret"})["revision"] == 3
    changes = call("GET", history, token=token)
    assert password not in str(changes) and "another-secret" not in str(changes)
    assert changes["items"][0]["after_value"]["smtp_password"] == "已更新"
    grant("mail_test")
    update(3, {"enabled": False}, 403)
    call("POST", test, token=token, data={"revision": 3, "recipient": "invalid"}, status=422)
    send(2, 409)
    call("POST", endpoint + "/reset", token=root, data={"revision": 3})
    assert not call("GET", endpoint, token=token)["fields"]["smtp_password"]["configured"]
    send(4, 409)
    send(4, 409)
    send(4, 429)


def check_departments(root, token, role_path, account_id):
    path = prefix + "/departments"
    accounts = prefix + "/accounts"
    account = f"{accounts}/{account_id}"
    options = prefix + "/department-options"
    call("GET", path, status=401)
    call("GET", path, token=token, status=403)

    def grant(actions):
        call(
            "PATCH",
            role_path,
            token=root,
            data={
                "permissions": [
                    {"menu_code": "system.accounts", "actions": actions},
                    {"menu_code": "system.departments", "actions": ["view"]},
                ]
            },
        )

    grant(["edit"])
    call("GET", options, token=token, status=403)
    call("GET", prefix + "/department-leaders", token=token, status=403)
    call("POST", path, token=token, data={"name": "未授权"}, status=403)
    assert all(
        set(x) == {"id", "username"}
        for x in call("GET", prefix + "/department-leaders", token=root)
    )
    parent = call("POST", path, token=root, data={"name": "技术部"}, status=201)
    pid = parent["id"]
    parent_url = f"{path}/{pid}"
    call("POST", path, token=root, data={"name": "技术部"}, status=409)
    child_data = {
        "name": "研发组",
        "parent_id": pid,
        "leader_id": account_id,
        "phone": "13812345678",
        "email": "abcdefgh@example.com",
    }
    child = call("POST", path, token=root, data=child_data, status=201)
    key = child["id"]
    url = f"{path}/{key}"

    def department_payload():
        logs = prefix + "/logs/operation"
        entry = call("GET", f"{logs}?module=department&business_id={key}", token=root)["items"][0]
        assert entry["request_path"] == url and entry["request_method"] == "PATCH"
        assert set(entry["request_params"]) == {"department_id"}
        return call("GET", f"{logs}/{entry['id']}/payload", token=root)

    values = {"phone": "13912340055", "email": "teamwork@example.com"}
    call("PATCH", url, token=root, data={**values, "remark": "内部信息"})
    audit = department_payload()
    masked = {"phone": "139****0055", "email": "te****rk@example.com"}
    assert audit["request_body"] == masked
    assert audit["changes"] == {
        "before": {"phone": "138****5678", "email": "ab****gh@example.com"},
        "after": masked,
    }
    call("PATCH", url, token=root, data={**values, "sort_order": 1})
    audit = department_payload()
    assert audit["request_body"] == {**masked, "sort_order": 1}
    assert audit["changes"] == {"before": {"sort_order": 0}, "after": {"sort_order": 1}}
    call("PATCH", url, token=root, data={"phone": None, "email": None})
    audit = department_payload()
    assert audit["changes"] == {"before": masked, "after": {"phone": None, "email": None}}
    call("POST", path, token=root, data=child_data, status=409)
    call("PATCH", parent_url, token=root, data={"parent_id": key}, status=409)
    call("PATCH", url, token=root, data={"parent_id": key}, status=409)
    call("DELETE", parent_url, token=root, status=409)
    call("PATCH", parent_url, token=root, data={"status": "disabled"}, status=409)
    call("PATCH", account + "/status", token=root, data={"status": "disabled"}, status=409)
    call("DELETE", account, token=root, status=409)
    call("PATCH", account, token=token, data={"department_id": key}, status=403)
    grant(["edit", "department"])
    assert call("GET", options, token=token)[0]["children"][0]["id"] == key
    assert call("PATCH", account, token=token, data={"department_id": key})["department_id"] == key
    assert (
        call("GET", prefix + "/auth/profile", token=token)["department_path"] == "技术部 / 研发组"
    )
    assert call("GET", accounts + f"?department_id={pid}", token=token)["total"] == 0
    assert (
        call("GET", accounts + f"?department_id={pid}&include_children=true", token=token)["total"]
        == 1
    )
    [match] = call("GET", path + "?" + urlencode({"name": "研发"}), token=token)
    assert match["id"] == pid and match["children"][0]["member_count"] == 1
    call("DELETE", url, token=root, status=409)
    call("PATCH", url, token=root, data={"leader_id": None, "status": "disabled"})
    assert call("PATCH", account, token=token, data={})["department_id"] == key
    call("PATCH", parent_url, token=root, data={"status": "disabled"})

    call("POST", path, token=root, data=child_data, status=409)
    assert (
        call("PATCH", account, token=token, data={"department_id": None})["department_id"] is None
    )
    assert account_id in {
        a["id"] for a in call("GET", accounts + "?department_id=0", token=token)["items"]
    }
    call("PATCH", account, token=token, data={"department_id": key}, status=422)
    call("PATCH", url, token=root, data={"status": "active"}, status=409)
    call("PATCH", url, token=root, data={"parent_id": None, "status": "active"})
    call("PATCH", account, token=token, data={"department_id": key})
    call("PATCH", account, token=token, data={"department_id": None})
    call("DELETE", url, token=root, status=204)
    call("DELETE", parent_url, token=root, status=204)


def check_settings(root, token, role_path):
    base = prefix + "/settings/groups"
    history = prefix + "/settings/history?group="
    public = "/api/v1/public/settings"
    original = call("GET", public)
    assert (
        "admin_creation_enabled" not in original
        and "registration_enabled" not in original
        and "login_rate_limit" not in original
    )
    call("GET", base, token=token, status=403)
    call(
        "PATCH",
        role_path,
        token=root,
        data={
            "permissions": [
                {"menu_code": "settings.parameters", "actions": ["basic_edit", "history"]}
            ]
        },
    )
    assert [g["code"] for g in call("GET", base, token=token)] == ["basic"]
    basic = base + "/basic"
    user = base + "/user"
    call("GET", user, token=token, status=403)
    call("GET", history + "user", token=token, status=403)
    call(
        "PUT",
        user,
        token=token,
        data={"revision": 0, "values": {"registration_enabled": True}},
        status=403,
    )
    call("POST", user + "/reset", token=token, data={"revision": 0}, status=403)
    call("PUT", basic, token=token, data={"revision": 0, "values": {"unknown": 1}}, status=422)
    data = {"revision": 0, "values": {"system_name": "测试系统", "footer_enabled": True}}
    result = call("PUT", basic, token=token, data=data)
    assert result["revision"] == 1
    assert call("GET", public)["system_name"] == "测试系统"
    call("PUT", basic, token=token, data=data, status=409)
    call("POST", basic + "/reset", token=token, data={"revision": 1}, status=403)
    call("POST", basic + "/reset", token=root, data={"revision": 1})
    assert call("GET", public) == original
    changes = call("GET", history + "basic", token=token)
    assert changes["total"] == 2 and changes["items"][0]["operation"] == "reset"
    call(
        "PUT",
        base + "/security",
        token=root,
        data={"revision": 0, "values": {"admin_login_max_failures": 0}},
        status=422,
    )
    call(
        "PUT",
        user,
        token=root,
        data={"revision": 0, "values": {"registration_enabled": "true"}},
        status=422,
    )
    security = base + "/security"
    limits = call(
        "PUT", security, token=root, data={"revision": 0, "values": {"login_rate_limit": 1}}
    )
    probe = {"username": f"probe{os.getpid()}", "password": "Probe-test-only"}
    for expected in (401, 429):
        call("POST", prefix + "/auth/login", data=probe, status=expected)
    call("POST", security + "/reset", token=root, data={"revision": limits["revision"]})
    old = call("GET", user, token=root)
    for enabled in [False, True]:
        old = call(
            "PUT",
            user,
            token=root,
            data={"revision": old["revision"], "values": {"registration_enabled": enabled}},
        )
        call(
            "POST",
            "/api/v1/app/auth/register",
            data={
                "identity_type": "email",
                "identifier": "config-reader@example.com",
                "password": "Config-test-only",
            },
            status=200 if enabled else 403,
        )
    call("POST", user + "/reset", token=root, data={"revision": old["revision"]})
    app = "/api/v1/app"
    credentials = {"identifier": "config-reader@example.com", "password": "Config-test-only"}
    call("POST", app + "/auth/register", data={**credentials, "identity_type": "email"}, status=409)
    signed = call("POST", app + "/auth/login", data=credentials)
    assert (
        call("GET", prefix + "/logs/login?account_type=user", token=root)["items"][0]["username"]
        == "conf****eader@example.com"
    )
    access = signed["access_token"]
    call("GET", prefix + "/auth/me", token=access, status=401)
    call("GET", app + "/auth/me", token=root, status=401)
    profile = app + "/profile"
    initial = call("GET", profile, token=access)
    assert initial["nickname"] is None and initial["can_change_username"]
    generated = initial["username"]
    assert (
        generated.startswith("user_")
        and generated == call("GET", app + "/auth/me", token=access)["username"]
    )
    for invalid in [None, "  ", "x" * 65, "a\nb"]:
        call("PATCH", profile, token=access, data={"username": invalid}, status=422)
    unchanged = call("PATCH", profile, token=access, data={"username": generated})
    assert unchanged["can_change_username"]
    renamed = call("PATCH", profile, token=access, data={"username": "  registered_reader  "})
    assert not renamed["can_change_username"] and renamed["username"] == "registered_reader"
    denied = call(
        "PATCH",
        profile,
        token=access,
        data={"username": "another", "nickname": "未提交"},
        status=409,
    )
    assert denied["code"] == "USERNAME_CHANGE_LIMIT"
    assert call("GET", profile, token=access)["nickname"] is None
    assert call("GET", app + "/auth/me", token=access)["username"] == "registered_reader"
    call("PATCH", app + "/profile", token=access, data={"nickname": "注册用户"})
    rotated = call("POST", app + "/auth/refresh", data={"refresh_token": signed["refresh_token"]})
    assert call("GET", app + "/profile", token=rotated["access_token"])["nickname"] == "注册用户"
    refresh = {"refresh_token": rotated["refresh_token"]}
    call("POST", app + "/auth/logout", token=rotated["access_token"], data=refresh, status=204)
    call("POST", app + "/auth/refresh", data=refresh, status=401)


def check_users(root, token, role_path):
    users = prefix + "/users"
    app = "/api/v1/app"
    auth = app + "/auth"
    credentials = {"identifier": "13900000055", "password": "temporary-Only1"}
    body = {**credentials, "identity_type": "mobile"}
    config = prefix + "/settings/groups/user"
    initial = call("GET", config, token=root)
    assert initial["values"]["admin_creation_enabled"] is False
    call("POST", users, data=body, token=root, status=403)
    assert not call("GET", users, token=root)["admin_creation_enabled"]
    updated = call(
        "PUT",
        config,
        token=root,
        data={
            "revision": initial["revision"],
            "values": {"admin_creation_enabled": True, "registration_enabled": False},
        },
    )
    call("POST", auth + "/register", data=body, status=403)
    assert call("GET", users, token=root)["admin_creation_enabled"]
    call("POST", users, data={**body, "nickname": "不允许"}, token=root, status=422)
    call("GET", users, token=token, status=403)
    call(
        "PATCH",
        role_path,
        token=root,
        data={"permissions": [{"menu_code": "users.accounts", "actions": ["view"]}]},
    )
    call("POST", users, data=body, token=token, status=403)
    call("POST", users, data={**body, "username": "chosen"}, token=root, status=422)
    result = call("POST", users, data=body, token=root, status=201)
    assert set(result) == {"id"}
    path = users + "/" + str(result["id"])
    logs = prefix + "/logs/operation"
    for kind, masked in [("mobile", "139****0055"), ("email", "ab****gh@example.com")]:
        if kind == "email":
            call(
                "POST",
                users,
                data={**body, "identity_type": "email", "identifier": "abcdefgh@example.com"},
                token=root,
                status=201,
            )
        log = call("GET", logs + "?module=user_management", token=root)["items"][0]
        assert log["operation"] == "create" and set(log["request_params"]) == {"user_id"}
        audit = call("GET", logs + f"/{log['id']}/payload", token=root)
        assert audit["request_body"] == {"identity_type": kind, kind: masked}
        assert audit["changes"]["after"] == {"status": "active", kind: masked}

    # 关闭邮箱脱敏时，载荷查看权限不能代替客户端完整联系方式权限。
    settings = prefix + "/settings/groups/log"
    revision = call("GET", settings, token=root)["revision"]
    revision = call(
        "PUT", settings, token=root, data={"revision": revision, "values": {"mask_email": False}}
    )["revision"]
    plain = "contact-test@example.com"
    call(
        "POST",
        users,
        data={**body, "identity_type": "email", "identifier": plain},
        token=root,
        status=201,
    )
    latest = call("GET", logs + "?module=user_management", token=root)["items"][0]
    url = logs + f"/{latest['id']}/payload"
    assert call("GET", url, token=root)["request_body"]["email"] == plain
    viewer = {"menu_code": "users.accounts", "actions": ["view"]}
    audit_grant = {"menu_code": "logs.operation", "actions": ["view", "payload"]}
    call("PATCH", role_path, token=root, data={"permissions": [viewer, audit_grant]})
    restricted = call("GET", url, token=token)
    assert (
        plain not in str(restricted)
        and restricted["request_body"]["email"] == "cont****test@example.com"
    )
    call("PATCH", role_path, token=root, data={"permissions": [viewer]})
    call("POST", settings + "/reset", token=root, data={"revision": revision})
    assert call("GET", url, token=root) == restricted
    call("POST", users, data=body, token=root, status=409)
    page = call(
        "GET",
        users + "?keyword=13900000055&status=active&identity_type=mobile"
        "&registered_start=2000-01-01T00:00:00&page_size=1",
        token=token,
    )
    assert page["total"] == 1 and page["items"][0]["mobile"] == "139****0055"
    assert len(check_pages(users, token)) >= 2
    for suffix in ("", "/identities", "/contacts", "/login-logs"):
        call("GET", path + suffix, token=token, status=403)
    call("POST", config + "/reset", token=root, data={"revision": updated["revision"]})
    call("POST", users, data=body, token=root, status=403)
    assert "remark" not in page["items"][0]
    assert not call("GET", users + "?keyword=13900", token=token)["total"]
    call("PATCH", path, token=root, data={"nickname": "修改"}, status=405)
    call("DELETE", path, token=root, status=405)
    call("GET", path + "/management", token=token, status=403)
    call("PATCH", path + "/remark", token=token, data={"remark": "内部"}, status=403)
    call(
        "POST",
        path + "/reset-password",
        token=token,
        data={"password": body["password"]},
        status=403,
    )
    call(
        "PATCH",
        path + "/remark",
        token=root,
        data={"remark": "内部", "nickname": "修改"},
        status=422,
    )
    call("PATCH", path + "/remark", token=root, data={"remark": "内部"}, status=204)
    assert call("GET", path + "/management", token=root)["remark"] == "内部"
    assert (
        call("GET", users + "?user_id=" + str(result["id"]), token=root)["items"][0]["remark"]
        == "内部"
    )
    assert "remark" not in call("GET", users, token=token)["items"][0]
    # 授予编辑备注会同时授予管理信息读取，不会授予重置密码、状态或个人资料权限。
    call(
        "PATCH",
        role_path,
        token=root,
        data={"permissions": [{"menu_code": "users.accounts", "actions": ["view", "remark"]}]},
    )
    assert call("GET", path + "/management", token=token)["remark"] == "内部"
    call("PATCH", path + "/remark", token=token, data={"remark": "内部"}, status=204)
    call("GET", path, token=token, status=403)
    call(
        "PATCH",
        path + "/status",
        token=token,
        data={"status": "disabled", "reason": "测试"},
        status=403,
    )
    call("PATCH", path + "/remark", token=token, data={"remark": "字" * 501}, status=422)
    for invalid_status in [
        {"status": "disabled"},
        {"status": "disabled", "reason": "  "},
        {"status": "active", "nickname": "修改"},
    ]:
        call("PATCH", path + "/status", token=root, data=invalid_status, status=422)
    assert call("GET", path + "/contacts", token=root)["mobile"] == credentials["identifier"]
    identities = call("GET", path + "/identities", token=root)
    assert "credential_hash" not in identities[0] and identities[0]["identifier"] == "139****0055"

    def sign():
        return call("POST", auth + "/login", data=credentials)

    def invalid(tokens):
        call("GET", auth + "/me", token=tokens["access_token"], status=401)
        call("POST", auth + "/refresh", data={"refresh_token": tokens["refresh_token"]}, status=401)

    first = sign()
    assert first["must_change_password"]
    access = first["access_token"]
    call("GET", app + "/profile", token=access, status=403)
    call("POST", auth + "/refresh", data={"refresh_token": first["refresh_token"]}, status=403)
    new = "my-new-password"
    call(
        "POST",
        auth + "/password",
        token=access,
        data={"current_password": "bad", "new_password": new},
        status=400,
    )
    call(
        "POST",
        auth + "/password",
        token=access,
        data={"current_password": credentials["password"], "new_password": new},
        status=204,
    )
    invalid(first)
    credentials["password"] = new
    signed = sign()
    assert not signed["must_change_password"]
    access = signed["access_token"]
    personal = app + "/profile"
    initial = call("GET", personal, token=access)
    assert initial["username"].startswith("user_") and initial["can_change_username"]
    conflict = call(
        "PATCH", personal, token=access, data={"username": "registered_reader"}, status=409
    )
    assert conflict["code"] == "USERNAME_TAKEN"
    assert call("GET", personal, token=access) == initial

    def claim(name):
        return call("PATCH", personal, token=access, data={"username": name}, status=(200, 409))

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(claim, ["concurrent_one", "concurrent_two"]))
    [winner] = [item for item in results if "username" in item]
    [loser] = [item for item in results if "code" in item]
    assert loser["code"] == "USERNAME_CHANGE_LIMIT" and not winner["can_change_username"]
    assert call("GET", path, token=root)["username"] == winner["username"]
    found = call("GET", users + "?keyword=concurrent_", token=token)
    assert found["total"] == 1 and found["items"][0]["username"] == winner["username"]
    profile = call(
        "PATCH",
        personal,
        token=access,
        data={"username": winner["username"], "nickname": "本人编辑"},
    )
    assert "remark" not in profile and call("GET", path, token=root)["nickname"] == "本人编辑"
    call("PATCH", app + "/profile", token=access, data={"remark": "覆盖"}, status=422)
    avatar = app + "/profile/avatar"
    buf = BytesIO()
    Image.new("RGB", (30, 30), "blue").save(buf, "PNG")
    upload = (
        b'--test-profile\r\nContent-Disposition: form-data; name="file"; filename="a.png"\r\n'
        b"Content-Type: image/png\r\n\r\n" + buf.getvalue() + b"\r\n--test-profile--\r\n"
    )
    uploaded = call("POST", avatar, token=access, data=upload)
    assert uploaded["username"] == winner["username"] and not uploaded["can_change_username"]
    url = uploaded["avatar"]
    image = call("GET", url, token=access)
    admin_url = call("GET", path, token=root)["avatar"]
    assert image == call("GET", admin_url, token=token)
    call("PATCH", app + "/profile", token=access, data={"avatar": url}, status=422)
    call("DELETE", avatar, token=access)
    call("GET", admin_url, token=root, status=404)
    call("DELETE", path + "/sessions", token=root, status=204)
    invalid(signed)
    signed = sign()

    def refresh():
        try:
            return call("POST", auth + "/refresh", data={"refresh_token": signed["refresh_token"]})
        except AssertionError as exc:
            assert exc.args[0][2] == 401
            return None

    with ThreadPoolExecutor() as pool:
        future = pool.submit(refresh)
        call(
            "PATCH",
            path + "/status",
            token=root,
            data={"status": "disabled", "reason": "异常登录"},
            status=204,
        )
        rotated = future.result()
    info = call("GET", path + "/management", token=root)
    assert info["disabled_reason"] == "异常登录" and info["disabled_at"] and info["disabled_by"]
    call("POST", auth + "/login", data=credentials, status=401)
    call("PATCH", path + "/status", token=root, data={"status": "active"}, status=204)
    info = call("GET", path + "/management", token=root)
    assert (
        info["remark"] == "内部" and info["disabled_reason"] is None and info["disabled_at"] is None
    )
    call("PATCH", path + "/remark", token=root, data={"remark": None}, status=204)
    assert call("GET", path + "/management", token=root)["remark"] is None
    invalid(signed)
    if rotated:
        invalid(rotated)
    signed = sign()
    call(
        "POST",
        path + "/reset-password",
        token=root,
        data={"password": body["password"]},
        status=204,
    )
    invalid(signed)
    credentials["password"] = body["password"]
    signed = sign()
    assert signed["must_change_password"]
    logs = call("GET", path + "/login-logs", token=root)
    assert logs["total"] > 0 and "username" not in logs["items"][0]
    call("DELETE", path + "/sessions", token=root, status=204)
    invalid(signed)


def check_delegation(root, roles, user, operator):
    """The account editor and role editor must enforce delegation on the server."""
    accounts = prefix + "/accounts"
    role_url = prefix + "/roles"
    owner = call("GET", prefix + "/auth/me", token=root)
    root_role = next(r for r in roles if r["code"] == "super_admin")
    owner_path = accounts + "/" + str(owner["id"])
    call("PATCH", owner_path, token=root, data={"role_id": operator["id"]}, status=409)
    call("PATCH", owner_path + "/status", token=root, data={"status": "disabled"}, status=409)
    call(
        "PATCH",
        role_url + "/" + str(root_role["id"]),
        token=root,
        data={"permissions": []},
        status=409,
    )
    limited = call(
        "POST",
        role_url,
        token=root,
        status=201,
        data={
            "code": "limited_manager",
            "name": "受限管理员",
            "status": "disabled",
            "permissions": [
                {"menu_code": "system.accounts", "actions": ["create", "edit"]},
                {"menu_code": "system.roles", "actions": ["create", "edit"]},
            ],
        },
    )
    role_path = role_url + "/" + str(limited["id"])
    existing = accounts + "/" + str(user["id"])
    call("PATCH", existing, token=root, data={"role_id": limited["id"]}, status=422)
    call("PATCH", role_path, token=root, data={"status": "active"})
    detail = call("GET", role_path, token=root)
    grants = {g["menu_code"]: set(g["actions"]) for g in detail["permissions"]}
    assert grants["system.accounts"] == {"view", "create", "edit", "assign"}
    call("PATCH", existing, token=root, data={"role_id": limited["id"]})
    assert call("GET", role_url + "/" + str(operator["id"]), token=root)["member_count"] == 0
    token = login("smoke_reader", "Changed-test-only")["access_token"]
    assert root_role["id"] not in {
        r["id"] for r in call("GET", prefix + "/role-options", token=token)
    }
    call("PATCH", existing, token=token, data={"role_id": root_role["id"]}, status=409)
    call("PATCH", owner_path, token=token, data={"email": "invalid@example.com"}, status=403)
    call(
        "POST",
        accounts,
        token=token,
        status=403,
        data={
            "username": "forbidden_user",
            "password": "Never-created",
            "role_id": root_role["id"],
        },
    )
    call(
        "POST",
        role_url,
        token=token,
        status=403,
        data={
            "code": "forbidden_role",
            "name": "禁止授权",
            "permissions": [{"menu_code": "assets", "actions": ["create"]}],
        },
    )
    call(
        "PATCH",
        role_path,
        token=root,
        data={"permissions": [{"menu_code": "system.roles", "actions": ["create", "grant"]}]},
    )
    call(
        "POST",
        role_url,
        token=token,
        status=403,
        data={
            "code": "outside_scope",
            "name": "超出授权范围",
            "permissions": [{"menu_code": "assets", "actions": ["create"]}],
        },
    )
    resources = prefix + "/policy-resources"
    policies = prefix + "/policies"
    call("GET", resources, token=token, status=403)
    call("GET", policies, token=token, status=403)
    [lookup] = call("GET", resources + "?keyword=system.policy.resource_roles", token=root)["items"]
    lookup_path = f"{resources}/{lookup['id']}/roles"
    for code, allowed, denied in [
        ("developer.resources", resources, policies),
        ("developer.policies", policies, resources),
    ]:
        call(
            "PATCH",
            role_path,
            token=root,
            data={"permissions": [{"menu_code": code, "actions": ["view"]}]},
        )
        call("GET", allowed, token=token)
        call("GET", denied, token=token, status=403)
        call("GET", lookup_path, token=token, status=403)
        call("POST", resources + "/sync", token=token, status=403)
        [group] = call("GET", prefix + "/menus/current", token=token)
        assert group["name"] == "开发工具"
        assert [child["code"] for child in group["children"]] == [code]

    call(
        "PATCH",
        role_path,
        token=root,
        data={"permissions": [{"menu_code": "developer.resources", "actions": ["roles"]}]},
    )
    assert call("GET", lookup_path, token=token) == ["limited_manager", "super_admin"]
    call("GET", policies, token=token, status=403)
    call("POST", resources + "/sync", token=token, status=403)

    check_departments(root, token, role_path, user["id"])
    check_settings(root, token, role_path)
    check_users(root, token, role_path)
    check_mail(root, token, role_path)
    check_dictionaries(root, token, role_path)
    check_files(root, token, role_path)
    menus = prefix + "/menus"
    catalog = {"name": "测试目录", "menu_type": "catalog", "code": "test_catalog"}
    parent = call("POST", menus, token=root, status=201, data=catalog)
    parent_url = menus + "/" + str(parent["id"])
    link = {"name": "测试链接", "menu_type": "link", "code": "test_link", "parent_id": parent["id"]}
    call("POST", menus, token=root, status=422, data={**link, "external_url": "file:///test"})
    link["external_url"] = "https://example.com/"
    child = call("POST", menus, token=root, status=201, data=link)
    call("PATCH", parent_url, token=root, status=409, data={"parent_id": parent["id"]})
    call("PATCH", parent_url, token=root, status=422, data={"parent_id": child["id"]})
    call(
        "PATCH",
        parent_url,
        token=root,
        status=409,
        data={"menu_type": "link", "external_url": link["external_url"]},
    )
    call("DELETE", menus + "/" + str(child["id"]), token=root, status=204)
    call("DELETE", parent_url, token=root, status=204)

    call("PATCH", role_path, token=root, data={"status": "disabled"})
    call("GET", prefix + "/auth/me", token=token, status=401)
    call("PATCH", role_path, token=root, data={"status": "active"})
    call("GET", prefix + "/auth/me", token=token, status=401)
    call("PATCH", existing, token=root, data={"role_id": operator["id"]})
    call("DELETE", role_path, token=root, status=204)


def check_pages(path, token):
    first = call("GET", path + "?page=1", token=token)
    assert first["page"] == 1 and first["page_size"] == 20
    assert len(first["items"]) == min(first["total"], 20)
    items = []
    for page in range(1, (first["total"] + 6) // 7 + 1):
        result = call("GET", f"{path}?page={page}&page_size=7", token=token)
        assert (result["total"], result["page"], result["page_size"]) == (first["total"], page, 7)
        items.extend(result["items"])
    assert items[:20] == first["items"]
    assert len({row["id"] for row in items}) == len(items) == first["total"]
    empty = call("GET", f"{path}?page={first['total'] + 1}", token=token)
    assert not empty["items"] and empty["total"] == first["total"]
    for invalid in ["page=0", "page_size=101", "page_size=0"]:
        call("GET", f"{path}?{invalid}", token=token, status=422)
    return items


def check_log_masking(root, token):
    settings = prefix + "/settings/groups/log"
    logs = prefix + "/logs/operation"
    group = call("GET", settings, token=root)
    assert group["values"]["mask_mobile"] and group["values"]["mask_email"]
    for mobile, email, expected in [
        (True, False, {"mobile": "138****5678", "email": "abcdefgh@example.com"}),
        (False, True, {"mobile": "13812345678", "email": "ab****gh@example.com"}),
    ]:
        group = call(
            "PUT",
            settings,
            token=root,
            data={
                "revision": group["revision"],
                "values": {"mask_mobile": mobile, "mask_email": email},
            },
        )
        call(
            "PATCH",
            prefix + "/auth/profile",
            token=token,
            data={"mobile": "13812345678", "email": "abcdefgh@example.com"},
        )
        entry = call("GET", logs + "?module=admin_auth", token=root)["items"][0]
        url = logs + f"/{entry['id']}/payload"
        assert call("GET", url, token=root)["request_body"] == expected
        login_logs = prefix + "/logs/login?account_type=user"
        for key, identifier in [("mobile", "13812345678"), ("email", "abcdefgh@example.com")]:
            call(
                "POST",
                "/api/v1/app/auth/login",
                data={"identifier": identifier, "password": "Wrong-test-only"},
                status=401,
            )
            entry = call("GET", login_logs, token=root)["items"][0]
            assert entry["username"] == expected[key]
    call("POST", settings + "/reset", token=root, data={"revision": group["revision"]})
    logins = call("GET", login_logs, token=root)["items"]
    assert [row["username"] for row in logins[:4]] == ["ab****gh@example.com", "138****5678"] * 2
    assert call("GET", url, token=root)["request_body"] == {
        "mobile": "138****5678",
        "email": "ab****gh@example.com",
    }


def check_profile(root, token):
    path = prefix + "/auth/profile"
    avatar = prefix + "/auth/avatar"
    call("GET", path, status=401)
    before = call("GET", path, token=token)
    assert before["username"] == "smoke_reader" and before["role_name"] == "普通管理员"
    for data in [
        {"admin_id": 1},
        {"role_id": 1},
        {"username": "other"},
        {"bio": "x" * 501},
        {"email": "invalid"},
        {"mobile": "invalid"},
    ]:
        call("PATCH", path, token=token, data=data, status=422)
    values = {
        "real_name": "张三",
        "bio": "个人简介",
        "position": "测试",
        "email": "new@example.com",
    }
    updated = call("PATCH", path, token=token, data=values)
    assert updated == {**before, **values}
    assert call("GET", path, token=token) == updated
    assert call("GET", prefix + "/auth/me", token=token)["real_name"] == "张三"
    assert call("GET", path, token=root)["real_name"] is None
    assert call("PATCH", path, token=token, data={"bio": "  "})["bio"] is None

    def upload(image, status=200):
        data = (
            b'--test-profile\r\nContent-Disposition: form-data; name="file"; filename="test.png"'
            b"\r\nContent-Type: image/png\r\n\r\n" + image + b"\r\n--test-profile--\r\n"
        )
        return call("POST", avatar, data=data, token=token, status=status)

    upload(b"invalid", 422)
    upload(b"0" * (2 * 1024 * 1024 + 1), 413)
    image = BytesIO()
    Image.new("RGB", (480, 320), "blue").save(image, "PNG")
    url = upload(image.getvalue())["avatar"]
    call("GET", url, token=root, status=404)
    call("GET", url, status=401)
    with Image.open(BytesIO(call("GET", url, token=token))) as saved:
        assert saved.size == (256, 256) and saved.format == "WEBP"
    assert call("GET", prefix + "/auth/me", token=token)["avatar"] == url
    assert call("DELETE", avatar, token=token) == {"avatar": None}
    call("GET", url, token=token, status=404)


def check_local_docs():
    for page, files in {
        "/docs": ("swagger-ui/swagger-ui-bundle.js", "swagger-ui/swagger-ui.css"),
        "/redoc": ("redoc/bundles/redoc.standalone.js",),
    }.items():
        with urlopen(origin + page, timeout=10) as response:
            html = response.read().decode()
        assert "https://" not in html and "/openapi.json" in html
        for name in (*files, "favicon.png"):
            path = "/static/swagger/" + name
            assert path in html
            with urlopen(origin + path, timeout=10) as response:
                assert response.status == 200 and response.read(1)
    call("GET", "/static/upload/private.txt", status=404)


def main():
    assert os.environ["DATABASE_NAME"].startswith("tpl_check_")
    assert origin.startswith("http://127.0.0.1:")
    assert call("GET", "/health/ready") == {"status": "ready"}
    check_local_docs()
    with open("../VERSION") as version:
        assert call("GET", "/openapi.json")["info"]["version"] == version.read().strip()
    root = login("smoke_owner", "Owner-test-only")["access_token"]
    owner = call("GET", prefix + "/auth/me", token=root)
    login_time = datetime.fromisoformat(owner["last_login_at"])
    beijing_now = datetime.now(UTC).replace(tzinfo=None) + timedelta(hours=8)
    assert abs(beijing_now - login_time) < timedelta(minutes=1)
    menus = {item["code"]: item for item in call("GET", prefix + "/menus/current", token=root)}
    catalogs = {m["code"]: m for m in call("GET", prefix + "/menus", token=root)}
    for code in ("system", "developer", "logs"):
        directory = catalogs[code]
        assert directory["bound"]
        assert all(
            item["bound"] and item["code"] == item["path"][1:].replace("/", ".")
            for item in directory["children"]
        )
        call(
            "PATCH",
            f"{prefix}/menus/{directory['id']}",
            token=root,
            data={"code": "changed"},
            status=409,
        )
    assert menus["logs"]["name"] == "审计日志"
    assert [item["code"] for item in menus["logs"]["children"]] == [
        "logs.login",
        "logs.operation",
    ]
    catalog = prefix + "/policy-resources"
    resources = check_pages(catalog, root)
    policies = prefix + "/policies"
    rules = check_pages(policies, root)
    for kind in ["p", "g"]:
        subset = call("GET", policies + "?ptype=" + kind, token=root)
        assert subset["total"] == sum(rule["ptype"] == kind for rule in rules)
        assert all(rule["ptype"] == kind for rule in subset["items"])
    call("GET", policies + "?ptype=invalid", token=root, status=422)
    call("GET", catalog + "/99999999/roles", token=root, status=404)
    codes = {row["code"] for row in resources}
    assert len(codes) == len(resources)
    assert {"assets.create", "system.policy.sync", "system.auth.me"} <= codes
    assert not any(
        row["path"].endswith(("/login", "/refresh")) and "/auth/" in row["path"]
        for row in resources
    )
    filtered = call("GET", catalog + "?module=assets&method=GET&keyword=assets", token=root)
    assert filtered["total"] == 2
    assert {row["code"] for row in filtered["items"]} == {"assets.list", "assets.detail"}
    assert not any(call("POST", catalog + "/sync", token=root).values())
    roles = call("GET", prefix + "/roles", token=root)
    assert check_pages(prefix + "/roles", root) == roles
    second = call("GET", prefix + "/roles?page=2&page_size=1", token=root)
    assert second["items"] == roles[1:2] and second["total"] == len(roles)
    created = call(
        "POST",
        prefix + "/roles",
        token=root,
        status=201,
        data={"name": "备注测试", "remark": "原备注", "status": "disabled"},
    )
    for term in ["备注测试", created["code"].upper(), "原备注"]:
        query = urlencode({"keyword": term, "status": "disabled"})
        [match] = call("GET", prefix + "/roles?" + query, token=root)
        assert match["id"] == created["id"]
        filtered_roles = call("GET", prefix + "/roles?page_size=1&" + query, token=root)
        assert filtered_roles["items"] == [match] and filtered_roles["total"] == 1
    assert not call("GET", prefix + "/roles?status=active&keyword=" + created["code"], token=root)
    call("GET", prefix + "/roles?status=unknown", token=root, status=422)
    auto_path = prefix + "/roles/" + str(created["id"])
    assert created["code"].startswith("role_") and created["remark"] == "原备注"
    call("PATCH", auto_path, token=root, data={"remark": "新备注"})
    updated = call("GET", auto_path, token=root)
    assert updated["remark"] == "新备注" and updated["code"] == created["code"]
    call("PATCH", auto_path, token=root, data={"remark": None})
    assert call("GET", auto_path, token=root)["remark"] is None
    call("DELETE", auto_path, token=root, status=204)
    operator = next(role for role in roles if role["code"] == "operator")
    user = call(
        "POST",
        prefix + "/accounts",
        token=root,
        status=201,
        data=dict(username="smoke_reader", password="Initial-test-only", role_id=operator["id"]),
    )
    role_path = prefix + "/roles/" + str(operator["id"])
    assert user["role_id"] == operator["id"]
    assert call("GET", role_path, token=root)["member_count"] == 1
    call("DELETE", role_path, token=root, status=409)
    call(
        "PATCH",
        prefix + "/accounts/" + str(user["id"]),
        token=root,
        data={"email": "reader@example.com", "mobile": "13800001111", "role_id": operator["id"]},
    )
    call("PATCH", role_path, token=root, data={"status": "disabled"})
    accounts = prefix + "/accounts"
    for term in ["_reader", "example.com", "00001111"]:
        query = urlencode({"keyword": term, "role_name": operator["name"][:2], "status": "active"})
        page = call("GET", accounts + "?" + query, token=root)
        assert page["total"] == 1 and page["items"][0]["id"] == user["id"]
    for query in ["keyword=%25", "role_name=unknown", "keyword=reader&status=disabled"]:
        assert call("GET", accounts + "?" + query, token=root)["total"] == 0
    page = call("GET", accounts + "?keyword=smoke&page_size=1&page=2", token=root)
    assert page["total"] == 2 and len(page["items"]) == 1
    call("GET", accounts + "?status=unknown", token=root, status=422)
    call(
        "POST",
        prefix + "/auth/login",
        data=dict(username="smoke_reader", password="Initial-test-only"),
        status=401,
    )
    assert call("GET", role_path, token=root)["member_count"] == 1
    call("PATCH", role_path, token=root, data={"status": "active"})
    temp = login("smoke_reader", "Initial-test-only")
    assert call("GET", prefix + "/auth/me", token=temp["access_token"])["must_change_password"]
    call("GET", prefix + "/menus/current", token=temp["access_token"], status=403)
    call("GET", prefix + "/auth/profile", token=temp["access_token"], status=403)
    call(
        "POST",
        prefix + "/auth/password",
        token=temp["access_token"],
        status=204,
        data={"current_password": "Initial-test-only", "new_password": "Changed-test-only"},
    )
    call(
        "POST", prefix + "/auth/refresh", data={"refresh_token": temp["refresh_token"]}, status=401
    )
    call("GET", prefix + "/auth/me", token=temp["access_token"], status=401)
    check_delegation(root, roles, user, operator)
    reader = login("smoke_reader", "Changed-test-only")
    reader = call("POST", prefix + "/auth/refresh", data={"refresh_token": reader["refresh_token"]})
    token = reader["access_token"]
    check_profile(root, token)
    check_log_masking(root, token)
    call("POST", catalog + "/sync", token=token, status=403)
    call(
        "PATCH",
        role_path,
        token=root,
        status=422,
        data={"permissions": [{"path": prefix + "/auth/login", "method": "POST"}]},
    )
    assets = prefix + "/assets"
    assert call("GET", prefix + "/menus/current", token=token) == []
    call("GET", assets, token=token, status=403)
    call(
        "PATCH",
        role_path,
        token=root,
        status=422,
        data={"name": "回滚", "permissions": [{"menu_code": "assets", "actions": ["bad"]}]},
    )
    assert call("GET", role_path, token=root)["name"] == operator["name"]
    tree = call("GET", prefix + "/role-permission-tree", token=root)
    assert any(menu["code"] == "assets" for menu in tree)
    call(
        "PATCH",
        role_path,
        token=root,
        data={"permissions": [{"menu_code": "assets", "actions": ["view"]}]},
    )
    assert call("GET", role_path, token=root)["permissions"] == [
        {"menu_code": "assets", "actions": ["view"]}
    ]
    assert [m["path"] for m in call("GET", prefix + "/menus/current", token=token)] == ["/assets"]
    for resource in resources:
        if resource["module"] == "assets":
            associated = call("GET", f"{catalog}/{resource['id']}/roles", token=root)
            expected = (
                ["operator", "super_admin"]
                if resource["code"] == "assets.list"
                else ["super_admin"]
            )
            assert associated == expected
    row = call("POST", assets, token=root, data={"name": "测试资产"}, status=201)
    page = call("GET", assets + "?page_size=1", token=token)
    assert page["items"] == [row] and not page["can_create"]
    assert call("GET", assets + "?name=missing", token=root) == {
        "items": [],
        "total": 0,
        "can_create": True,
        "page": 1,
        "page_size": 20,
    }
    path = f"{assets}/{row['id']}"
    call("GET", path, token=token, status=403)
    call("DELETE", path, token=token, status=403)
    call("PUT", path, token=token, data={"name": "越权"}, status=403)
    invalid = call(
        "POST", assets, token=root, data={"name": "X", "password": "do-not-echo"}, status=422
    )
    assert invalid["code"] == "VALIDATION_ERROR" and "do-not-echo" not in str(invalid)
    call("GET", assets + "?sort_by=other", token=root, status=422)
    call("GET", assets + "?created_from=2025-03-02&created_to=2025-03-01", token=root, status=422)
    call("PUT", path, token=root, data={"name": "修改", "category": "missing"}, status=422)
    body = (
        b'--test-profile\r\nContent-Disposition: form-data; name="file"; filename="asset.txt"'
        b"\r\nContent-Type: application/octet-stream\r\n\r\nasset\r\n--test-profile--\r\n"
    )
    file_code = call("POST", prefix + "/files/upload", token=root, data=body, status=201)[
        "file_code"
    ]
    attachment = prefix + "/files/" + file_code
    edited = call(
        "PUT", path, token=root, data={"name": "修改", "category": "office", "file_code": file_code}
    )
    assert edited["category"] == "office" and edited["created_at"].endswith("+08:00")
    assert call("GET", path, token=root)["file_code"] == file_code
    logs_url = prefix + "/logs/operation"
    system_logs = call("GET", logs_url + "?account_type=system", token=root)["items"]
    assert all(item["account_type"] == "system" for item in system_logs)
    query = logs_url + f"?module=asset&business_id={row['id']}"
    entry = call("GET", query, token=root)["items"][0]
    assert entry["request_id"] and "request_body" not in entry and "changes" not in entry
    detail_url = logs_url + f"/{entry['id']}"
    assert call("GET", logs_url + "?request_id=" + entry["request_id"], token=root)["items"] == [
        entry
    ]
    detail = call("GET", detail_url, token=root)
    assert "user_agent" not in entry and "user_agent" in detail
    assert {k: detail[k] for k in entry} == entry
    payload_url = detail_url + "/payload"
    audit_data = call("GET", payload_url, token=root)
    assert audit_data["request_body"] == {"name": "修改", "category": "office"}
    assert audit_data["changes"]["before"]["name"] == "测试资产"
    assert audit_data["changes"]["after"]["name"] == "修改"
    assert file_code not in str(audit_data)
    call("GET", logs_url + "/999999999", token=root, status=404)
    for actions in [["view"], ["view", "detail"], ["view", "payload"]]:
        call(
            "PATCH",
            role_path,
            token=root,
            data={"permissions": [{"menu_code": "logs.operation", "actions": actions}]},
        )
        assert call("GET", query, token=token)["items"][0] == entry
        call("GET", detail_url, token=token, status=200 if len(actions) > 1 else 403)
        call("GET", payload_url, token=token, status=200 if "payload" in actions else 403)
    call(
        "PATCH",
        role_path,
        token=root,
        data={"permissions": [{"menu_code": "assets", "actions": ["view"]}]},
    )
    settings_url = prefix + "/settings/groups/log"
    revision = call("GET", settings_url, token=root)["revision"]
    for capture_body, capture_changes in [(False, True), (True, False), (False, False)]:
        revision = call(
            "PUT",
            settings_url,
            token=root,
            data={
                "revision": revision,
                "values": {"record_body": capture_body, "record_changes": capture_changes},
            },
        )["revision"]
        name = f"审计开关{capture_body}{capture_changes}"
        call("PUT", path, token=root, data={"name": name})
        current = call("GET", query, token=root)["items"][0]
        saved = call("GET", logs_url + f"/{current['id']}/payload", token=root)
        assert (
            bool(saved["request_body"]) == capture_body
            and bool(saved["changes"]) == capture_changes
        )
        assert call("GET", payload_url, token=root) == audit_data
    call("POST", settings_url + "/reset", token=root, data={"revision": revision})
    call("PUT", path, token=root, data={"name": "修改"})
    call("DELETE", attachment, token=root, status=409)
    batch = assets + "/batch-status"
    data = {"status": "disabled", "ids": [row["id"]]}
    call("POST", batch, token=token, data=data, status=403)
    call("POST", batch, token=root, data={**data, "ids": [row["id"], 99999999]}, status=404)
    assert call("GET", path, token=root)["status"] == "active"
    call("POST", batch, token=root, data=data, status=204)
    assert (
        call("GET", assets + "?status=disabled&sort_by=name&sort_order=asc", token=root)["total"]
        == 1
    )
    call("DELETE", path, token=root, status=204)
    assert call("GET", path, token=root, status=404)["code"] == "ASSET_NOT_FOUND"
    assert call("GET", assets, token=root)["total"] == 0
    call("DELETE", attachment, token=root, status=204)
    call("POST", assets, token=token, data={"name": "测试"}, status=403)
    account = prefix + "/accounts/" + str(user["id"])
    call("DELETE", account + "/sessions", token=root, status=204)
    call("GET", assets, token=token, status=401)
    call(
        "POST",
        prefix + "/auth/refresh",
        data={"refresh_token": reader["refresh_token"]},
        status=401,
    )
    call(
        "POST",
        account + "/reset-password",
        data={"new_password": "Temporary-test-only"},
        token=root,
        status=204,
    )
    after_reset = login("smoke_reader", "Temporary-test-only")["access_token"]
    call("GET", assets, token=after_reset, status=403)
    logs = check_pages(prefix + "/logs/operation", root)
    client_logs = [row for row in logs if row["module"] == "user_management"]
    assert {"create", "contacts", "remark", "status", "revoke", "reset"} <= {
        row["operation"] for row in client_logs
    }
    assert all(set(row["request_params"]) == {"user_id"} for row in client_logs)
    assert {
        "reset_password",
        "change_password",
        "revoke_sessions",
        "create",
        "update_profile",
        "upload_avatar",
        "reset_avatar",
    } <= {item["operation"] for item in logs}
    print("Release smoke passed: version, authentication, revocation, grants, asset and audit.")


if __name__ == "__main__":
    main()
