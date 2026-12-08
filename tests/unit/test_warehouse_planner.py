import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

from src.ingestion.warehouse_planner import (
    read_copy_templates,
    build_load_plan,
    TARGET_TABLES
)


class TestWarehousePlanner(unittest.TestCase):

    def setUp(self):
        self.batch_id = "a" * 64

        self.manifest = {
            "source_system": "mobile",
            "batch_id": self.batch_id,
            "contract_version": "1.0",
            "accepted_count": 100,
            "rejected_count": 0,
            "objects": {
                "raw": {
                    "object_key": (
                        f"raw/mobile/{self.batch_id}/records.csv.gz"
                    ),
                    "sha256": "b" * 64,
                    "size_bytes": 1000
                }
            }
        }

        self.prefix = "src.ingestion.warehouse_planner."

    def test_template_coverage(self):
        templates = read_copy_templates()

        self.assertEqual(
            set(templates), set(TARGET_TABLES)
        )

    def test_missing_template(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.sql"
            path.write_text("SELECT 1;", encoding="utf-8")

            with self.assertRaises(ValueError):
                read_copy_templates(path)

    def test_unsafe_template(self):
        templates = read_copy_templates()

        text = "\n".join(templates.values())
        text = text.replace("FORCE = FALSE", "FORCE = TRUE")

        with TemporaryDirectory() as directory:
            path = Path(directory) / "unsafe.sql"
            path.write_text(text, encoding="utf-8")

            with self.assertRaises(ValueError):
                read_copy_templates(path)

    def test_valid_loading_plan(self):
        with patch(
            self.prefix + "discover_manifests",
            return_value=[self.manifest]
        ):
            plans = build_load_plan()

        self.assertEqual(len(plans), 1)

        plan = plans[0]

        self.assertEqual(plan["action"], "COPY")
        self.assertEqual(plan["expected_records"], 100)

        self.assertEqual(
            plan["target_table"],
            "CUSTOMER360.RAW.RAW_MOBILE_EVENTS"
        )

        self.assertIn(
            f"FILES = ('{self.batch_id}/records.csv.gz')",
            plan["copy_sql"]
        )

        self.assertNotIn("<BATCH_ID>", plan["copy_sql"])

    def test_deterministic_plan(self):
        with patch(
            self.prefix + "discover_manifests",
            return_value=[self.manifest]
        ):
            self.assertEqual(
                build_load_plan(), build_load_plan()
            )

    def test_empty_batch(self):
        manifest = dict(self.manifest, accepted_count=0)

        with patch(
            self.prefix + "discover_manifests",
            return_value=[manifest]
        ):
            plan = build_load_plan()[0]

        self.assertEqual(plan["action"], "SKIP_EMPTY")
        self.assertIsNone(plan["copy_sql"])

    def test_duplicate_batch(self):
        with patch(
            self.prefix + "discover_manifests",
            return_value=[self.manifest, self.manifest]
        ):
            with self.assertRaises(ValueError):
                build_load_plan()

    def test_invalid_placeholder(self):
        templates = read_copy_templates()

        text = "\n".join(templates.values())
        text = text.replace("<BATCH_ID>", "INVALID")

        with TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.sql"
            path.write_text(text, encoding="utf-8")

            with self.assertRaises(ValueError):
                read_copy_templates(path)


if __name__ == "__main__":
    unittest.main()
