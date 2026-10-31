import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from contracts_equipment_coverage import analyze, code


class EquipmentContractCoverageTests(unittest.TestCase):
    def run_report(self, equipment, contracts, limit=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for name, rows in (("equipment", equipment), ("contracts", contracts)):
            path = root / name
            path.mkdir()
            (path / "chunk.jsonl").write_text(
                "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8-sig"
            )
        with contextlib.redirect_stdout(io.StringIO()):
            report = analyze(root / "equipment", root / "contracts", root / "report", limit)
        return report, root

    @staticmethod
    def contract(code_value, buyer, tender, **extra):
        return {"id": code_value, "contractCode": code_value, "investorCode": buyer,
                "notifyNo": tender, "contractVersion": "00", "version": "00", **extra}

    def test_unique_buyers_denominator_and_two_distinct_match_levels(self):
        equipment = ([{"maCdt": "A", "maTbmt": "T1"}] * 10
                     + [{"maCdt": "B", "maTbmt": "T2"}, {"maCdt": "C", "maTbmt": "T3"}])
        contracts = [self.contract("H1", "A", "UNRELATED"), self.contract("H2", "B", "T2"),
                     self.contract("H3", "OTHER", "T3")]
        report, root = self.run_report(equipment, contracts)
        result = report["latest_per_contract"]
        self.assertEqual(result["equipment_investors_total"], 3)
        self.assertEqual(result["investors_with_at_least_one_contract"], 2)
        self.assertEqual(result["investor_coverage_percent"], 66.6667)
        self.assertEqual(result["investors_with_same_buyer_and_tender_contract"], 1)
        self.assertEqual(result["equipment_rows_from_matched_investors"], 11)
        self.assertEqual(result["equipment_rows_with_same_buyer_and_tender_contract"], 1)
        self.assertEqual(result["equipment_tenders_present_in_contracts_any_buyer"], 2)
        with (root / "report/unmatched_investors.csv").open(encoding="utf-8-sig") as file:
            self.assertEqual([r["investor_code"] for r in csv.DictReader(file)], ["C"])

    def test_no_contract_code_in_equipment_is_unavailable_not_zero(self):
        report, _ = self.run_report([{"maCdt": "A", "maTbmt": "H1", "soQuyetDinh": "H1"}],
                                    [self.contract("H1", "A", "T1")])
        direct = report["latest_per_contract"]["direct_contract_code_and_buyer_match"]
        self.assertFalse(direct["available"])
        self.assertIsNone(direct["investors"])
        self.assertEqual(report["latest_per_contract"]["investors_with_same_buyer_and_tender_contract"], 0)

    def test_direct_contract_code_requires_same_buyer(self):
        report, _ = self.run_report([
            {"maCdt": "A", "contractCode": "H1"}, {"maCdt": "B", "maHopDong": "H1"},
        ], [self.contract("H1", "A", "T1")])
        direct = report["latest_per_contract"]["direct_contract_code_and_buyer_match"]
        self.assertTrue(direct["available"])
        self.assertEqual(direct["investors"], 1)
        self.assertEqual(direct["percent_of_equipment_investors"], 50)

    def test_latest_version_can_change_buyer_and_does_not_union_old_versions(self):
        contracts = [self.contract("H1", "A", "T1"),
                     self.contract("H1", "B", "T1", id="new", version="01")]
        report, _ = self.run_report([{"maCdt": "A", "maTbmt": "T1"}], contracts)
        self.assertEqual(report["all_contract_records"]["investors_with_at_least_one_contract"], 1)
        self.assertEqual(report["latest_per_contract"]["investors_with_at_least_one_contract"], 0)

    def test_null_invalid_codes_and_case_sensitivity(self):
        for value in (None, 123, [], {}, " "):
            self.assertEqual(code(value), "")
        report, _ = self.run_report([
            {"maCdt": " VN001 ", "maTbmt": "T1"}, {"maCdt": None}, {"maCdt": 123},
        ], [self.contract("H1", "vn001", "T1"), self.contract("H2", None, "T1")])
        result = report["latest_per_contract"]
        self.assertEqual(result["equipment_investors_total"], 1)
        self.assertEqual(result["investors_with_at_least_one_contract"], 0)
        self.assertEqual(result["case_insensitive_sensitivity"]["matched_investors"], 1)
        self.assertEqual(report["equipment_quality"]["rows_without_valid_buyer_code"], 2)

    def test_empty_denominator_and_sample_are_explicit(self):
        report, _ = self.run_report([{}], [self.contract("H1", "A", "T1")], limit=1)
        self.assertEqual(report["scope"], "bounded_sample_each_source")
        self.assertIsNone(report["latest_per_contract"]["investor_coverage_percent"])


if __name__ == "__main__":
    unittest.main()
