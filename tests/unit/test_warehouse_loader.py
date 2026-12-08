import unittest
from unittest.mock import Mock, patch

from src.ingestion.warehouse_loader import load_batch


class TestWarehouseLoader(unittest.TestCase):

    def setUp(self):
        self.connection = Mock()
        self.cursor = self.connection.cursor.return_value
        self.cursor.sfqid = "test-query-id"

        self.plan = {
            "source_system": "mobile",
            "batch_id": "a" * 64,
            "contract_version": "1.0",
            "target_table":
                "CUSTOMER360.RAW.RAW_MOBILE_EVENTS",
            "object_key":
                f"raw/mobile/{'a' * 64}/records.csv.gz",
            "object_sha256": "b" * 64,
            "object_size_bytes": 1000,
            "expected_records": 100,
            "rejected_records": 0,
            "copy_sql": "COPY TEST FIXTURE"
        }

        self.audit = {
            **self.plan,
            "loaded_records": 100,
            "load_status": "LOADED"
        }

        prefix = "src.ingestion.warehouse_loader."

        for name in (
            "read_audit",
            "warehouse_count",
            "insert_audit"
        ):
            patcher = patch(prefix + name)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)

    def statements(self):
        return [
            call.args[0]
            for call in self.cursor.execute.call_args_list
        ]

    def test_successful_transaction(self):
        self.read_audit.side_effect = [[], [self.audit]]
        self.warehouse_count.side_effect = [0, 100]

        result = load_batch(self.connection, self.plan)

        self.assertEqual(result["action"], "COPY")
        self.assertEqual(result["loaded_records"], 100)

        self.assertEqual(self.statements(), [
            "BEGIN TRANSACTION",
            self.plan["copy_sql"],
            "COMMIT"
        ])

        self.insert_audit.assert_called_once()
        self.cursor.close.assert_called_once()

    def test_completed_replay(self):
        self.read_audit.return_value = [self.audit]
        self.warehouse_count.return_value = 100

        result = load_batch(self.connection, self.plan)

        self.assertEqual(result["action"], "SKIP_LOADED")
        self.assertEqual(result["loaded_records"], 0)

        self.assertNotIn(
            self.plan["copy_sql"], self.statements()
        )

        self.insert_audit.assert_not_called()

    def test_reconciliation_failure(self):
        self.read_audit.return_value = []
        self.warehouse_count.side_effect = [0, 99]

        with self.assertRaises(RuntimeError):
            load_batch(self.connection, self.plan)

        self.assertIn("ROLLBACK", self.statements())
        self.assertNotIn("COMMIT", self.statements())
        self.insert_audit.assert_not_called()

    def test_audit_conflict(self):
        self.read_audit.return_value = [
            dict(self.audit, object_sha256="c" * 64)
        ]

        self.warehouse_count.return_value = 100

        with self.assertRaisesRegex(
            RuntimeError, "BLOCK_CONFLICT"
        ):
            load_batch(self.connection, self.plan)

        self.assertIn("ROLLBACK", self.statements())
        self.assertNotIn(
            self.plan["copy_sql"], self.statements()
        )

    def test_audit_insert_failure(self):
        self.read_audit.return_value = []
        self.warehouse_count.side_effect = [0, 100]

        self.insert_audit.side_effect = RuntimeError(
            "Simulated audit insertion failure"
        )

        with self.assertRaises(RuntimeError):
            load_batch(self.connection, self.plan)

        self.assertIn("ROLLBACK", self.statements())
        self.assertNotIn("COMMIT", self.statements())

    def test_copy_failure(self):
        self.read_audit.return_value = []
        self.warehouse_count.return_value = 0

        def execute(statement):
            if statement == self.plan["copy_sql"]:
                raise RuntimeError("Simulated COPY failure")

        self.cursor.execute.side_effect = execute

        with self.assertRaises(RuntimeError):
            load_batch(self.connection, self.plan)

        self.assertIn("ROLLBACK", self.statements())
        self.assertNotIn("COMMIT", self.statements())
        self.insert_audit.assert_not_called()

    def test_empty_batch(self):
        plan = dict(
            self.plan,
            expected_records=0,
            copy_sql=None
        )

        audit = {
            **plan,
            "loaded_records": 0,
            "load_status": "SKIPPED_EMPTY"
        }

        self.read_audit.side_effect = [[], [audit]]
        self.warehouse_count.return_value = 0

        result = load_batch(self.connection, plan)

        self.assertEqual(result["action"], "SKIP_EMPTY")

        self.assertEqual(self.statements(), [
            "BEGIN TRANSACTION",
            "COMMIT"
        ])

        self.insert_audit.assert_called_once()

    def test_final_audit_failure(self):
        self.read_audit.side_effect = [[], []]
        self.warehouse_count.side_effect = [0, 100]

        with self.assertRaisesRegex(
            RuntimeError, "Audit reconciliation failed"
        ):
            load_batch(self.connection, self.plan)

        self.assertIn("ROLLBACK", self.statements())
        self.assertNotIn("COMMIT", self.statements())


if __name__ == "__main__":
    unittest.main()
