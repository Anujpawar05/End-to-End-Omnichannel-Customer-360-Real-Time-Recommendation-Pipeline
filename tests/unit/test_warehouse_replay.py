import unittest

from src.ingestion.warehouse_replay import decide_load_action


class TestWarehouseReplay(unittest.TestCase):

    def setUp(self):
        self.plan = {
            "source_system": "mobile",
            "batch_id": "a" * 64,
            "contract_version": "1.0",
            "target_table": "CUSTOMER360.RAW.RAW_MOBILE_EVENTS",
            "object_key": f"raw/mobile/{'a' * 64}/records.csv.gz",
            "object_sha256": "b" * 64,
            "object_size_bytes": 1000,
            "expected_records": 100,
            "rejected_records": 0
        }

        self.audit = {
            **self.plan,
            "loaded_records": 100,
            "load_status": "LOADED"
        }

    def test_new_batch(self):
        self.assertEqual(
            decide_load_action(self.plan, [], 0),
            "COPY"
        )

    def test_empty_batch(self):
        plan = dict(self.plan, expected_records=0)

        self.assertEqual(
            decide_load_action(plan, [], 0),
            "SKIP_EMPTY"
        )

    def test_completed_replay(self):
        self.assertEqual(
            decide_load_action(self.plan, [self.audit], 100),
            "SKIP_LOADED"
        )

    def test_empty_replay(self):
        plan = dict(self.plan, expected_records=0)

        audit = {
            **plan,
            "loaded_records": 0,
            "load_status": "SKIPPED_EMPTY"
        }

        self.assertEqual(
            decide_load_action(plan, [audit], 0),
            "SKIP_LOADED"
        )

    def test_identity_conflict(self):
        for field in self.plan:
            with self.subTest(field=field):
                audit = dict(self.audit)
                audit[field] = "different"

                self.assertEqual(
                    decide_load_action(self.plan, [audit], 100),
                    "BLOCK_CONFLICT"
                )

    def test_warehouse_count_mismatch(self):
        self.assertEqual(
            decide_load_action(self.plan, [self.audit], 99),
            "BLOCK_RECONCILIATION"
        )

    def test_audit_count_mismatch(self):
        audit = dict(self.audit, loaded_records=99)

        self.assertEqual(
            decide_load_action(self.plan, [audit], 100),
            "BLOCK_RECONCILIATION"
        )

    def test_invalid_status(self):
        audit = dict(self.audit, load_status="FAILED")

        self.assertEqual(
            decide_load_action(self.plan, [audit], 100),
            "BLOCK_RECONCILIATION"
        )

    def test_unaudited_records(self):
        self.assertEqual(
            decide_load_action(self.plan, [], 100),
            "BLOCK_UNAUDITED"
        )

    def test_duplicate_audit(self):
        self.assertEqual(
            decide_load_action(
                self.plan, [self.audit, self.audit], 100
            ),
            "BLOCK_DUPLICATE_AUDIT"
        )

    def test_invalid_warehouse_count(self):
        for count in (-1, True, None, 1.5):
            with self.subTest(count=count):
                with self.assertRaises(ValueError):
                    decide_load_action(self.plan, [], count)

    def test_invalid_expected_count(self):
        for count in (-1, True, None, 1.5):
            with self.subTest(count=count):
                plan = dict(self.plan, expected_records=count)

                with self.assertRaises(ValueError):
                    decide_load_action(plan, [], 0)


if __name__ == "__main__":
    unittest.main()
