"""Create initial application schema.

Revision ID: 0001_initial
Revises: None
"""
from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute('\nCREATE TABLE admin_account (\n\tid BIGINT NOT NULL AUTO_INCREMENT, \n\tusername VARCHAR(64) NOT NULL, \n\tpassword_hash VARCHAR(255) NOT NULL, \n\temail VARCHAR(128), \n\tmobile VARCHAR(32), \n\tstatus VARCHAR(16) NOT NULL, \n\tpassword_changed_at DATETIME, \n\tlast_login_at DATETIME, \n\tlast_login_ip VARCHAR(45), \n\tfailed_login_count INTEGER NOT NULL, \n\tlocked_until DATETIME, \n\tcreated_at DATETIME NOT NULL, \n\tupdated_at DATETIME NOT NULL, \n\tdeleted_at DATETIME, \n\tCONSTRAINT pk_admin_account PRIMARY KEY (id), \n\tCONSTRAINT uq_admin_account_username UNIQUE (username)\n)\n\n')
    op.execute('\nCREATE TABLE admin_menu (\n\tid BIGINT NOT NULL AUTO_INCREMENT, \n\tparent_id BIGINT, \n\tname VARCHAR(64) NOT NULL, \n\tpath VARCHAR(255), \n\tcomponent VARCHAR(255), \n\tpermission_path VARCHAR(255), \n\tpermission_method VARCHAR(16), \n\tsort_order INTEGER NOT NULL, \n\tstatus VARCHAR(16) NOT NULL, \n\tcreated_at DATETIME NOT NULL, \n\tupdated_at DATETIME NOT NULL, \n\tCONSTRAINT pk_admin_menu PRIMARY KEY (id), \n\tCONSTRAINT fk_admin_menu_parent_id_admin_menu FOREIGN KEY(parent_id) REFERENCES admin_menu (id) ON DELETE SET NULL\n)\n\n')
    op.execute('CREATE INDEX ix_admin_menu_parent_sort ON admin_menu (parent_id, sort_order)')
    op.execute('\nCREATE TABLE admin_role (\n\tid BIGINT NOT NULL AUTO_INCREMENT, \n\tname VARCHAR(64) NOT NULL, \n\tcode VARCHAR(64) NOT NULL, \n\tstatus VARCHAR(16) NOT NULL, \n\tcreated_at DATETIME NOT NULL, \n\tupdated_at DATETIME NOT NULL, \n\tCONSTRAINT pk_admin_role PRIMARY KEY (id), \n\tCONSTRAINT uq_admin_role_code UNIQUE (code)\n)\n\n')
    op.execute('\nCREATE TABLE casbin_rule (\n\tid INTEGER NOT NULL AUTO_INCREMENT, \n\tptype VARCHAR(16) COLLATE ascii_bin NOT NULL, \n\tv0 VARCHAR(255) COLLATE ascii_bin NOT NULL, \n\tv1 VARCHAR(255) COLLATE ascii_bin NOT NULL, \n\tv2 VARCHAR(255) COLLATE ascii_bin NOT NULL, \n\tv3 VARCHAR(255) COLLATE ascii_bin NOT NULL, \n\tv4 VARCHAR(255) COLLATE ascii_bin NOT NULL, \n\tv5 VARCHAR(255) COLLATE ascii_bin NOT NULL, \n\tCONSTRAINT pk_casbin_rule PRIMARY KEY (id), \n\tCONSTRAINT uq_casbin_rule UNIQUE (ptype, v0, v1, v2, v3, v4, v5)\n)\n\n')
    op.execute('CREATE INDEX ix_casbin_rule_ptype_v0 ON casbin_rule (ptype, v0)')
    op.execute('\nCREATE TABLE policy_revision (\n\tid INTEGER NOT NULL AUTO_INCREMENT, \n\tversion BIGINT NOT NULL, \n\tupdated_at DATETIME NOT NULL, \n\tCONSTRAINT pk_policy_revision PRIMARY KEY (id)\n)\n\n')
    op.execute('\nCREATE TABLE sys_login_log (\n\tid BIGINT NOT NULL AUTO_INCREMENT, \n\taccount_type VARCHAR(16) NOT NULL, \n\taccount_id BIGINT, \n\tusername VARCHAR(191) NOT NULL, \n\tlogin_type VARCHAR(32) NOT NULL, \n\tevent_type VARCHAR(32) NOT NULL, \n\tstatus VARCHAR(16) NOT NULL, \n\tfail_reason VARCHAR(255), \n\tip VARCHAR(45), \n\tuser_agent VARCHAR(512), \n\tcreated_at DATETIME NOT NULL, \n\tCONSTRAINT pk_sys_login_log PRIMARY KEY (id)\n)\n\n')
    op.execute('CREATE INDEX ix_sys_login_account_created ON sys_login_log (account_type, account_id, created_at)')
    op.execute('CREATE INDEX ix_sys_login_created_at ON sys_login_log (created_at)')
    op.execute('\nCREATE TABLE sys_operation_log (\n\tid BIGINT NOT NULL AUTO_INCREMENT, \n\taccount_type VARCHAR(16) NOT NULL, \n\taccount_id BIGINT NOT NULL, \n\tusername VARCHAR(64) NOT NULL, \n\tmodule VARCHAR(64) NOT NULL, \n\toperation VARCHAR(64) NOT NULL, \n\tdescription VARCHAR(255), \n\trequest_method VARCHAR(16) NOT NULL, \n\trequest_path VARCHAR(512) NOT NULL, \n\trequest_params JSON, \n\tresponse_status INTEGER NOT NULL, \n\tip VARCHAR(45), \n\tuser_agent VARCHAR(512), \n\tduration_ms INTEGER NOT NULL, \n\tresult VARCHAR(16) NOT NULL, \n\terror_message TEXT, \n\tcreated_at DATETIME NOT NULL, \n\tCONSTRAINT pk_sys_operation_log PRIMARY KEY (id)\n)\n\n')
    op.execute('CREATE INDEX ix_sys_operation_account_created ON sys_operation_log (account_type, account_id, created_at)')
    op.execute('CREATE INDEX ix_sys_operation_created_at ON sys_operation_log (created_at)')
    op.execute('\nCREATE TABLE user_account (\n\tid BIGINT NOT NULL AUTO_INCREMENT, \n\tmobile VARCHAR(32), \n\temail VARCHAR(128), \n\tstatus VARCHAR(16) NOT NULL, \n\tregistered_at DATETIME NOT NULL, \n\tlast_login_at DATETIME, \n\tlast_login_ip VARCHAR(45), \n\tcreated_at DATETIME NOT NULL, \n\tupdated_at DATETIME NOT NULL, \n\tdeleted_at DATETIME, \n\tCONSTRAINT pk_user_account PRIMARY KEY (id), \n\tCONSTRAINT uq_user_account_mobile UNIQUE (mobile), \n\tCONSTRAINT uq_user_account_email UNIQUE (email)\n)\n\n')
    op.execute('\nCREATE TABLE admin_profile (\n\tid BIGINT NOT NULL AUTO_INCREMENT, \n\tadmin_id BIGINT NOT NULL, \n\treal_name VARCHAR(64), \n\tdepartment_id BIGINT, \n\tposition VARCHAR(64), \n\tavatar VARCHAR(512), \n\tcreated_at DATETIME NOT NULL, \n\tupdated_at DATETIME NOT NULL, \n\tCONSTRAINT pk_admin_profile PRIMARY KEY (id), \n\tCONSTRAINT uq_admin_profile_admin_id UNIQUE (admin_id), \n\tCONSTRAINT fk_admin_profile_admin_id_admin_account FOREIGN KEY(admin_id) REFERENCES admin_account (id) ON DELETE CASCADE\n)\n\n')
    op.execute('\nCREATE TABLE admin_refresh_token (\n\tid BIGINT NOT NULL AUTO_INCREMENT, \n\taccount_id BIGINT NOT NULL, \n\ttoken_hash VARCHAR(64) NOT NULL, \n\ttoken_family VARCHAR(36) NOT NULL, \n\texpires_at DATETIME NOT NULL, \n\trevoked_at DATETIME, \n\treplaced_by_id BIGINT, \n\tcreated_at DATETIME NOT NULL, \n\tcreated_ip VARCHAR(45), \n\tuser_agent VARCHAR(512), \n\tCONSTRAINT pk_admin_refresh_token PRIMARY KEY (id), \n\tCONSTRAINT uq_admin_refresh_token_hash UNIQUE (token_hash), \n\tCONSTRAINT fk_admin_refresh_token_account_id_admin_account FOREIGN KEY(account_id) REFERENCES admin_account (id) ON DELETE CASCADE, \n\tCONSTRAINT fk_admin_refresh_token_replaced_by_id_admin_refresh_token FOREIGN KEY(replaced_by_id) REFERENCES admin_refresh_token (id) ON DELETE SET NULL\n)\n\n')
    op.execute('CREATE INDEX ix_admin_refresh_account_family ON admin_refresh_token (account_id, token_family)')
    op.execute('\nCREATE TABLE user_auth_identity (\n\tid BIGINT NOT NULL AUTO_INCREMENT, \n\tuser_id BIGINT NOT NULL, \n\tidentity_type VARCHAR(32) NOT NULL, \n\tidentifier VARCHAR(191) NOT NULL, \n\tcredential_hash VARCHAR(255), \n\tprovider VARCHAR(32), \n\tcreated_at DATETIME NOT NULL, \n\tupdated_at DATETIME NOT NULL, \n\tCONSTRAINT pk_user_auth_identity PRIMARY KEY (id), \n\tCONSTRAINT uq_user_auth_identity_type_identifier UNIQUE (identity_type, identifier), \n\tCONSTRAINT fk_user_auth_identity_user_id_user_account FOREIGN KEY(user_id) REFERENCES user_account (id) ON DELETE CASCADE\n)\n\n')
    op.execute('CREATE INDEX ix_user_auth_identity_user_id ON user_auth_identity (user_id)')
    op.execute('\nCREATE TABLE user_profile (\n\tid BIGINT NOT NULL AUTO_INCREMENT, \n\tuser_id BIGINT NOT NULL, \n\tnickname VARCHAR(64), \n\tavatar VARCHAR(512), \n\tgender INTEGER, \n\tbirthday DATE, \n\tsignature VARCHAR(255), \n\tcreated_at DATETIME NOT NULL, \n\tupdated_at DATETIME NOT NULL, \n\tCONSTRAINT pk_user_profile PRIMARY KEY (id), \n\tCONSTRAINT uq_user_profile_user_id UNIQUE (user_id), \n\tCONSTRAINT fk_user_profile_user_id_user_account FOREIGN KEY(user_id) REFERENCES user_account (id) ON DELETE CASCADE\n)\n\n')
    op.execute('\nCREATE TABLE user_refresh_token (\n\tid BIGINT NOT NULL AUTO_INCREMENT, \n\taccount_id BIGINT NOT NULL, \n\ttoken_hash VARCHAR(64) NOT NULL, \n\ttoken_family VARCHAR(36) NOT NULL, \n\texpires_at DATETIME NOT NULL, \n\trevoked_at DATETIME, \n\treplaced_by_id BIGINT, \n\tcreated_at DATETIME NOT NULL, \n\tcreated_ip VARCHAR(45), \n\tuser_agent VARCHAR(512), \n\tCONSTRAINT pk_user_refresh_token PRIMARY KEY (id), \n\tCONSTRAINT uq_user_refresh_token_hash UNIQUE (token_hash), \n\tCONSTRAINT fk_user_refresh_token_account_id_user_account FOREIGN KEY(account_id) REFERENCES user_account (id) ON DELETE CASCADE, \n\tCONSTRAINT fk_user_refresh_token_replaced_by_id_user_refresh_token FOREIGN KEY(replaced_by_id) REFERENCES user_refresh_token (id) ON DELETE SET NULL\n)\n\n')
    op.execute('CREATE INDEX ix_user_refresh_account_family ON user_refresh_token (account_id, token_family)')
    op.execute(
        "INSERT INTO policy_revision (id, version, updated_at) "
        "VALUES (1, 0, UTC_TIMESTAMP())"
    )


def downgrade() -> None:
    op.drop_table("user_refresh_token")
    op.drop_table("user_profile")
    op.drop_table("user_auth_identity")
    op.drop_table("admin_refresh_token")
    op.drop_table("admin_profile")
    op.drop_table("user_account")
    op.drop_table("sys_operation_log")
    op.drop_table("sys_login_log")
    op.drop_table("policy_revision")
    op.drop_table("casbin_rule")
    op.drop_table("admin_role")
    op.drop_table("admin_menu")
    op.drop_table("admin_account")
