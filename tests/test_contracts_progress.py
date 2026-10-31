import contextlib
import io
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from contracts_progress import Metrics, analyze, classify, identity, latest_rank, parse_day


class ContractProgressTests(unittest.TestCase):
    as_of = date(2026, 10, 20)

    def test_example_and_three_categories(self):
        row = {"completePlanDate": "2025-12-11T00:00:00"}
        for actual, category, delta in (
            ("2025-12-02T00:00:00", "early", -9),
            ("2025-12-11T23:59:59", "on_time", 0),
            ("2025-12-14T00:00:00", "late", 3),
        ):
            with self.subTest(actual=actual):
                result = classify({**row, "completeRealityDate": actual}, self.as_of)
                self.assertEqual((result["category"], result["delta_days"]), (category, delta))

    def test_validate_dates_and_convert_vietnam_day(self):
        for value in ("2025-02-29", "2025-12-11garbage", 20251211, [], True):
            self.assertEqual(parse_day(value), (None, "invalid"))
        for value in (None, "", "  "):
            self.assertEqual(parse_day(value), (None, "missing"))
        self.assertEqual(parse_day("2025-12-10T18:00:00Z"), (date(2025, 12, 11), "valid"))

    def test_missing_and_invalid_completion_are_separate(self):
        row = {"completePlanDate": "2025-12-11"}
        missing = classify(row, self.as_of)
        invalid = classify({**row, "completeRealityDate": "bad"}, self.as_of)
        self.assertEqual(missing["category"], "unclassified")
        self.assertTrue(missing["missing_actual_past_plan"])
        self.assertFalse(invalid["missing_actual_past_plan"])
        self.assertTrue(invalid["invalid_actual_past_plan"])

    def test_anomalies_are_flagged_without_changing_classification(self):
        result = classify({"completePlanDate": "2025-12-11", "completeRealityDate": "2025-12-02",
                           "contractSignDate": "2025-12-12"}, self.as_of)
        self.assertEqual(result["category"], "early")
        self.assertTrue(result["actual_before_sign"])
        self.assertTrue(result["plan_before_sign"])

    def test_numeric_version_precedes_timestamp_and_version_strings(self):
        old = {"contractVersion": "02", "version": "99", "updatedDate": "2026-10-20",
               "source_file": "a", "source_line": 1}
        newer = {**old, "contractVersion": "10", "version": "00", "updatedDate": "2025-01-01"}
        self.assertGreater(latest_rank(newer), latest_rank(old))
        self.assertGreater(latest_rank({**old, "version": "100"}), latest_rank(old))

    def test_identity_does_not_merge_unidentified_rows(self):
        self.assertEqual(identity({"contractCode": " HD1 "}), ("contractCode", "HD1"))
        self.assertEqual(identity({"idNo": "CS1"}), ("idNo", "CS1"))
        self.assertNotEqual(identity({"source_file": "a", "source_line": 1}),
                            identity({"source_file": "a", "source_line": 2}))

    def test_rates_exclude_unclassified_and_empty_rates_are_null(self):
        metrics = Metrics()
        self.assertIsNone(metrics.summary()["on_or_ahead_percent_of_classified"])
        for actual in ("2025-12-02", "2025-12-11", "2025-12-21", None):
            row = {"completePlanDate": "2025-12-11", "completeRealityDate": actual}
            metrics.add(row, classify(row, self.as_of))
        summary = metrics.summary()
        self.assertEqual(summary["counts"], {"early": 1, "on_time": 1, "late": 1, "unclassified": 1})
        self.assertEqual(summary["on_or_ahead_percent_of_classified"], 66.6667)
        self.assertEqual(summary["classified_coverage_percent"], 75)
        self.assertEqual(summary["days"]["mean_late_days_among_late"], 10)
        self.assertEqual(sum(summary["late_buckets_days"].values()), 1)

    def test_end_to_end_dedup_and_input_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "bronze" / "contracts"
            source.mkdir(parents=True)
            old = {"id": "1", "idNo": "CS1", "contractCode": "HD1", "contractVersion": "00",
                   "version": "00", "completePlanDate": "2025-12-11", "completeRealityDate": "2025-12-02"}
            newer = {**old, "id": "2", "version": "01", "completeRealityDate": "2025-12-14"}
            path = source / "chunk.jsonl"
            path.write_text("\n".join(json.dumps(r) for r in (old, newer, newer)) + "\nnull\nBAD\n\n", encoding="utf-8-sig")
            original_bytes = path.read_bytes()
            with contextlib.redirect_stdout(io.StringIO()):
                report = analyze(source, root / "report", self.as_of)
            self.assertEqual(report["all_bronze_records"]["total"], 3)
            self.assertEqual(report["latest_per_contract"]["counts"]["late"], 1)
            self.assertEqual(report["deduplication"]["discarded_older_or_duplicate_rows"], 2)
            self.assertEqual(report["deduplication"]["duplicate_id_rows"], 1)
            self.assertEqual(report["input_quality"]["invalid_json"], 1)
            self.assertEqual(report["input_quality"]["non_object"], 1)
            self.assertEqual(path.read_bytes(), original_bytes)
            self.assertEqual(len(list((root / "report").glob("*.csv"))), 4)
            with contextlib.redirect_stdout(io.StringIO()):
                sample = analyze(source, root / "sample", self.as_of, max_rows=1)
            self.assertEqual(sample["scope"], "bounded_sample")
            self.assertEqual(sample["all_bronze_records"]["total"], 1)
            with self.assertRaises(ValueError):
                analyze(source, source / "reports", self.as_of)


if __name__ == "__main__":
    unittest.main()
