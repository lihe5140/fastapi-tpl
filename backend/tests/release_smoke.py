"""Exercise a running local server against an isolated release-check database."""

import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

origin = os.environ["SMOKE_ORIGIN"]
prefix = "/api/v1/admin"


def call(method, path, *, data=None, token=None, status=200):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = Request(
        origin + path,
        method=method,
        headers=headers,
        data=None if data is None else json.dumps(data).encode(),
    )
    try:
        response = urlopen(request, timeout=15)
    except HTTPError as error:
        response = error
    with response:
        body = response.read()
        assert response.status == status, (method, path, response.status, status)
        return json.loads(body) if body else None


def login(username, password):
    return call("POST", prefix + "/auth/login", data=dict(username=username, password=password))


def main():
    assert os.environ["DATABASE_NAME"].startswith("tpl_check_")
    assert origin.startswith("http://127.0.0.1:")
    assert call("GET", "/health/ready") == {"status": "ready"}
    with open("../VERSION") as version:
        assert call("GET", "/openapi.json")["info"]["version"] == version.read().strip()
    root = login("smoke_owner", "Owner-test-only")["access_token"]
    catalog = prefix + "/policy-resources"
    resources = call("GET", catalog, token=root)
    codes = {row["code"] for row in resources}
    assert len(codes) == len(resources)
    assert {"assets.create", "system.policy.sync", "system.auth.me"} <= codes
    assert not any(row["path"].endswith(("/login", "/refresh")) and
                   "/auth/" in row["path"] for row in resources)
    filtered = call("GET", catalog + "?module=assets&method=GET&keyword=assets", token=root)
    assert [row["code"] for row in filtered] == ["assets.list"]
    assert not any(call("POST", catalog + "/sync", token=root).values())
    roles = call("GET", prefix + "/roles", token=root)
    operator = next(role for role in roles if role["code"] == "operator")
    user = call(
        "POST",
        prefix + "/accounts",
        token=root,
        status=201,
        data=dict(username="smoke_reader", password="Initial-test-only"),
    )
    role_path = prefix + "/roles/" + str(operator["id"])
    call("PUT", role_path + "/bindings", token=root, data={"admin_ids": [user["id"]]}, status=204)
    temp = login("smoke_reader", "Initial-test-only")
    assert call("GET", prefix + "/auth/me", token=temp["access_token"])["must_change_password"]
    call("GET", prefix + "/menus/current", token=temp["access_token"], status=403)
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
    reader = login("smoke_reader", "Changed-test-only")
    reader = call("POST", prefix + "/auth/refresh", data={"refresh_token": reader["refresh_token"]})
    token = reader["access_token"]
    call("POST", catalog + "/sync", token=token, status=403)
    call("PUT", role_path + "/permissions", token=root, status=422,
         data={"permissions": [{"path": prefix + "/auth/login", "method": "POST"}]})
    assets = prefix + "/assets"
    assert call("GET", prefix + "/menus/current", token=token) == []
    call("GET", assets, token=token, status=403)
    call(
        "PUT",
        role_path + "/permissions",
        token=root,
        status=204,
        data={
            "permissions": [
                {"method": "GET", "path": assets},
                {"method": "GET", "path": prefix + "/auth/me"},
            ]
        },
    )
    call("PUT", role_path + "/menus", token=root, status=204, data={"menu_codes": ["assets"]})
    assert [m["path"] for m in call("GET", prefix + "/menus/current", token=token)] == ["/assets"]
    row = call("POST", assets, token=root, data={"name": "测试资产"}, status=201)
    page = call("GET", assets + "?page_size=1", token=token)
    assert page["items"] == [row] and not page["can_create"]
    assert call("GET", assets + "?name=missing", token=root) == {
        "items": [],
        "total": 0,
        "can_create": True,
    }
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
    logs = call("GET", prefix + "/logs/operation", token=root)
    assert {"reset_password", "change_password", "revoke_sessions", "create"} <= {
        item["operation"] for item in logs["items"]
    }
    print("Release smoke passed: version, authentication, revocation, grants, asset and audit.")


if __name__ == "__main__":
    main()
