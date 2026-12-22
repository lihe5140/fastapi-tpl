"""OpenAPI 分组。列表顺序决定 Swagger UI 的默认展示顺序。"""


class ApiTag:
    HEALTH = "健康检查"
    ADMIN_AUTH = "管理员认证"
    ADMIN_ACCOUNT = "管理员账号"
    DEPARTMENT = "部门管理"
    ROLE = "角色与权限"
    MENU = "菜单管理"
    USER_MANAGEMENT = "用户管理"
    SYSTEM_CONFIG = "系统配置"
    DICTIONARY = "数据字典"
    FILE = "文件管理"
    AUDIT_LOG = "审计日志"
    ASSET = "资产登记"
    USER_AUTH = "用户认证"
    USER_PROFILE = "用户资料"


OPENAPI_TAGS = [
    {"name": ApiTag.HEALTH, "description": "检查 API 进程及 MySQL、Redis 的可用性。"},
    {
        "name": ApiTag.ADMIN_AUTH,
        "description": "管理员登录、刷新令牌、退出登录及维护本人的资料、密码和头像。",
    },
    {
        "name": ApiTag.ADMIN_ACCOUNT,
        "description": "维护管理员账号，分配角色和部门，重置密码或撤销会话。",
    },
    {
        "name": ApiTag.DEPARTMENT,
        "description": "维护部门层级和负责人，查询部门选项及直属成员数。",
    },
    {
        "name": ApiTag.ROLE,
        "description": "管理角色与菜单授权，查询 Casbin 策略并同步 API 权限资源。",
    },
    {
        "name": ApiTag.MENU,
        "description": "维护目录、页面菜单和外链，获取当前管理员可见的菜单树。",
    },
    {
        "name": ApiTag.USER_MANAGEMENT,
        "description": "后台查询客户端用户资料和登录记录，维护管理备注、账号状态及会话。",
    },
    {
        "name": ApiTag.SYSTEM_CONFIG,
        "description": (
            "读取公开品牌参数。管理员可按权限维护各组配置、查询变更记录及测试邮件发送。"
        ),
    },
    {
        "name": ApiTag.DICTIONARY,
        "description": "维护字典类型和字典项，按编码单独或批量获取业务选项。",
    },
    {
        "name": ApiTag.FILE,
        "description": "上传、预览和下载本人的私有文件，查看业务引用并管理回收站。",
    },
    {
        "name": ApiTag.AUDIT_LOG,
        "description": "查询管理员与客户端用户的登录事件以及后台操作记录。",
    },
    {
        "name": ApiTag.ASSET,
        "description": "在授权范围内登记、查询、编辑和删除资产，关联附件或批量启停资产。",
    },
    {
        "name": ApiTag.USER_AUTH,
        "description": "客户端用户注册、登录、刷新令牌、退出登录、修改密码及查询当前账号。",
    },
    {
        "name": ApiTag.USER_PROFILE,
        "description": "客户端用户查询和更新本人资料，读取、更换或重置头像。",
    },
]
