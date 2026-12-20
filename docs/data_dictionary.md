# 数据字典

从「系统配置 → 数据字典」维护企业业务选项。左侧按名称或编码搜索字典，右侧维护选中类型的字典项。新库不预填示例分类。管理员账号状态、角色状态、HTTP 方法等程序枚举继续由代码管理。

## 使用示例

1. 新增类型「资产分类」，编码填写 `asset_category`，值类型选字符串。编码以小写字母开头，仅含小写字母、数字或下划线，最长 64 个字符。
2. 新增字典项「办公设备」，键值填写 `office`。可选图标、六位十六进制标签颜色、排序和默认项。排序值越小越靠前，同序按 ID 升序显示。
3. 在角色管理中按需勾选「系统配置 → 数据字典」下的查看、新增、编辑、删除类型和维护字典项。以上为管理权限。
4. 需要消费业务选项的角色可勾选「资产登记 → 读取业务字典」。该操作包含资产列表查看权限，可读取全部启用字典的选项，不授予字典管理权限。当前资产表仅有名称字段，示例不改变资产表结构。

编码、值类型和键值创建后不可修改。字符串键值最长 128 字符，整数允许范围为 ±9007199254740991。同一类型内键值唯一。启用新默认项会取消旧默认项，停用默认项也会清除默认标记。前端表单可根据 is_default 初始化新记录，编辑已有记录时保留历史值。

内置记录禁止删除，非空类型需先清空字典项。删除普通字典项不会检查其他业务表中的引用。已被引用的选项建议停用，历史记录仍可显示原键值。字典为全公司共享，不能存放敏感数据。

## 接口与组件

接口前缀为 `/api/v1/admin`。所有写入均在同一事务内记录操作审计。

| 接口 | 用途 |
| --- | --- |
| GET、POST /dict-types | 获取类型列表、新增类型 |
| PATCH、DELETE /dict-types/{type_id} | 编辑、删除类型 |
| GET /dict-types/{type_id}/items | 获取指定类型的所有字典项 |
| POST /dict-items | 新增字典项，传入 dict_type_id |
| PATCH、DELETE /dict-items/{item_id} | 编辑、删除字典项 |
| GET /dictionaries/{code} | 读取启用选项 |
| POST /dictionaries/batch | 提交 `{"codes":["asset_category","file_category"]}`，每批 1 至 50 个编码 |

业务查询仅返回启用类型的启用项，未知或停用的类型返回空列表。每项包含 label、value、color、icon、is_default。字符串和整数保留原类型。管理页按类型加载全量字典项，前端分页，适合规模较小的业务选项。

```tsx
import { DictSelect, DictRadio, DictCheckbox, DictTag, useDict, fetchDictionaries } from '@/components/Dictionary';

<DictSelect code="asset_category" />
<DictRadio code="asset_category" />
<DictCheckbox code="asset_category" />
<DictTag code="asset_category" value="office" />
```

组件内部使用 `useDict(code)` 返回 options、loading、error。同一页面对同一编码的并发请求会合并，维护操作会通知当前窗口重新加载。多个类型可用 `await fetchDictionaries(['asset_category', 'file_category'])` 批量查询。其他浏览器窗口在重新加载时获取最新数据。

业务模块可将 `dict.options` 和 `dict.batch` 加入自身 permissions.py 的独立操作或已有查看操作，随后检查角色授权。服务端保存业务记录时仍需校验键值有效性。业务查询权限对所有字典生效，不按编码隔离。

## 升级与回退

备份数据库，确认菜单编码 `settings.dictionaries` 和路径 `/settings/dictionaries` 没有被企业自定义菜单占用。进入 backend，指定目标 APP_ENV_FILE，执行 `./run.sh upgrade`、`./run.sh sync-resources`，重启后端并部署对应前端。0009_dictionary 创建 sys_dict_type 和 sys_dict_item 两张表，已有标准配置目录的库会补齐菜单，新库由初始化数据写入。发生菜单冲突时需人工核对路径。

回退前导出两表及角色授权。停止新服务后执行 `uv run --no-sync alembic downgrade 0008_system_config` 会删除两表和符合迁移条件的菜单，字典数据随之丢失。恢复旧版本后按旧版本同步权限资源并核对授权。
