from unittest import TestCase

from pydantic import TypeAdapter, ValidationError

from app.core.config import TablePrefix, get_settings
from app.database import models as _models  # noqa: F401
from app.database.base import Base, logical_name, table_name
from app.database.prefix import rename_sql


class TablePrefixTests(TestCase):
    def test_validation(self):
        validator = TypeAdapter(TablePrefix)
        for value in ("", "tpl_", "company_2_", "x" * 23 + "_"):
            self.assertEqual(validator.validate_python(value), value)
        for value in (" ", "tpl", "_", "1_", "a.b_", "x`_", "A_", "x" * 24 + "_"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validator.validate_python(value)

    def test_model_names_and_foreign_keys(self):
        prefix = get_settings().database_table_prefix
        self.assertIn(prefix + "casbin_rule", Base.metadata.tables)
        for table in Base.metadata.sorted_tables:
            self.assertTrue(table.name.startswith(prefix))
            self.assertEqual(table_name(logical_name(table.name)), table.name)
            for fk in table.foreign_keys:
                self.assertIn(fk.column.table.name, Base.metadata.tables)
                self.assertTrue(fk.column.table.name.startswith(prefix))
            for item in [*table.indexes, *table.constraints]:
                if item.name:
                    self.assertLessEqual(len(item.name), 64)

    def test_single_rename_statement(self):
        self.assertEqual(rename_sql(["asset"], "", "", None), "")
        self.assertEqual(
            rename_sql(["asset", "casbin_rule"], "tpl_", "", None),
            "RENAME TABLE `tpl_asset` TO `asset`, `tpl_casbin_rule` TO `casbin_rule`",
        )
        for value in ("table`", "a" * 61):
            with self.assertRaises(ValueError):
                rename_sql([value], "", "tpl_", None)
