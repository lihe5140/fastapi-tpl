"""Convert existing UTC DATETIME values to China Standard Time."""

from alembic import op

revision = "0006_china_time"
down_revision = "0005_permission_menu"
branch_labels = None
depends_on = None

# 固定本次迁移的字段范围，避免降级时误改后续版本或业务扩展表。
_AUDIT = ("created_at", "updated_at")
_TOKEN = ("created_at", "expires_at", "revoked_at")
_COLUMNS = {
    "admin_account": (
        *_AUDIT,
        "deleted_at",
        "last_login_at",
        "locked_until",
        "password_changed_at",
    ),
    "admin_api_resources": _AUDIT,
    "admin_menu": _AUDIT,
    "admin_profile": _AUDIT,
    "admin_refresh_token": _TOKEN,
    "admin_role": _AUDIT,
    "policy_revision": ("updated_at",),
    "sys_login_log": ("created_at",),
    "sys_operation_log": ("created_at",),
    "user_account": (*_AUDIT, "deleted_at", "last_login_at", "registered_at"),
    "user_auth_identity": _AUDIT,
    "user_profile": _AUDIT,
    "user_refresh_token": _TOKEN,
}


def _shift(hours: int) -> None:
    for table, columns in _COLUMNS.items():
        assignments = ", ".join(
            f"`{column}` = DATE_ADD(`{column}`, INTERVAL {hours} HOUR)" for column in columns
        )
        op.execute(f"UPDATE `{table}` SET {assignments}")


def upgrade() -> None:
    _shift(8)


def downgrade() -> None:
    _shift(-8)
