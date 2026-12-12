r"""Chạy từ gốc dự án: ..\.venv\Scripts\python.exe -m unittest discover -s tests -v."""

import copy
import csv
import json
import sys
import tempfile
import unicodedata
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import equipments_profile as profile
from equipment_normalization import origins


class OriginRulesTests(unittest.TestCase):
    def setUp(self):
        origins.load_rules()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.output = Path(self.directory.name) / "origin_rule_report.csv"

    def test_required_cases_and_decision_precedence(self):
        cases = [
            ("đức", "accepted", "đức", ["đức"]),
            (" germany ", "mapped", "đức", ["đức"]),
            ("Germany", "mapped", "đức", ["đức"]),
            ("hoa kỳ", "mapped", "mỹ", ["mỹ"]),
            ("roche diagnostics gmbh, germany", "extracted_single", "đức", ["đức"]),
            ("germany - đức", "extracted_single", "đức", ["đức"]),
            ("đức / trung quốc", "multiple_candidates", None, ["đức", "trung quốc"]),
            ("xuất xứ máy chính: nhật bản", "scoped_origin", None, ["nhật bản"]),
            ("xuất xứ máy chính: mỹ", "scoped_origin", None, ["mỹ"]),
            ("máy chính: nhật bản; phụ kiện: trung quốc", "scoped_origin", None, ["nhật bản", "trung quốc"]),
            ("công ty anh minh - việt nam", "extracted_single", "việt nam", ["việt nam"]),
            ("theo tài liệu đính kèm", "unmapped", None, []),
            ("không phải đức", "needs_review", None, ["đức"]),
            ("xuất xứ: không phải mỹ", "needs_review", None, ["mỹ"]),
            ("đức hoặc trung quốc", "needs_review", None, ["đức", "trung quốc"]),
            ("anh hoặc mỹ", "needs_review", None, ["vương quốc anh", "mỹ"]),
            ("germany hoặc đức", "needs_review", None, ["đức"]),
            ("máy chính: mỹ hoặc nga", "needs_review", None, ["mỹ", "nga"]),
            ("tương đương germany", "needs_review", None, ["đức"]),
            ("not, germany", "needs_review", None, ["đức"]),
            ("thiết bị dùng trong bệnh viện, germany", "needs_review", None, ["đức"]),
            ("theo yêu cầu, germany", "needs_review", None, ["đức"]),
            ("bilirubin direct/elitech clinical systems sas/ pháp", "needs_review", None, ["pháp"]),
            ("reagent bottles 22 ml + caps (24 pcs)/ ams srl/ ý", "needs_review", None, ["ý"]),
            ("ký mã hiệu: abc, hãng sản xuất: xyz, germany", "needs_review", None, ["đức"]),
            ("model máy chính: abc, xuất xứ máy chính: germany", "scoped_origin", None, ["đức"]),
            ("jeil medical corporation, ns-3me-150-06, hàn quốc", "needs_review", None, ["hàn quốc"]),
            ("h.003.010, mdl-việt nam", "needs_review", None, ["việt nam"]),
            ("trung quốc, banapha, zhejiang inc, trung quốc", "extracted_single", "trung quốc", ["trung quốc"]),
            ("3m - mỹ", "extracted_single", "mỹ", ["mỹ"]),
            ("đài loan (trung quốc)", "extracted_single", "đài loan", ["đài loan", "trung quốc"]),
            ("đây là mô tả dài có nhắc tới germany trong tài liệu", "needs_review", None, ["đức"]),
            ("germany corp", "needs_review", None, ["đức"]),
            ("công nghệ germany", "needs_review", None, ["đức"]),
            ("xuất xứ: việt nam", "extracted_single", "việt nam", ["việt nam"]),
            ("nước sản xuất: mỹ", "extracted_single", "mỹ", ["mỹ"]),
            ("roche\nmỹ", "extracted_single", "mỹ", ["mỹ"]),
            ("germani", "auto_corrected", "đức", ["đức"]),
            ("korea", "mapped", "hàn quốc", ["hàn quốc"]),
            ("us", "needs_review", None, []),
            ("korea, germany", "multiple_candidates", None, ["hàn quốc", "đức"]),
            ("abc - korea", "extracted_single", "hàn quốc", ["hàn quốc"]),
            ("abc - korea, republic of", "extracted_single", "hàn quốc", ["hàn quốc"]),
            ("dominica", "accepted", "dominica", ["dominica"]),
            ("dominican republic", "mapped", "cộng hòa dominicana", ["cộng hòa dominicana"]),
            (None, "missing", None, []),
            (" \t", "missing", None, []),
            (123, "invalid_type", None, []),
        ]
        for value, status, standard, candidates in cases:
            with self.subTest(value=value):
                result = origins.normalize_origin(value)
                self.assertEqual(result["origin_status"], status)
                self.assertEqual(result["origin_standard"], standard)
                self.assertEqual(result["origin_candidates"], candidates)
                self.assertTrue(result["origin_reason"])
                if status in {"accepted", "mapped"}:
                    self.assertEqual(result["origin_rule"], origins.ORIGIN_RULES["rule_id"])

    def test_restricted_names_and_word_boundaries(self):
        cases = {
            "công ty anh minh - việt nam": ["việt nam"],
            "hồng thiện mỹ-việt nam": ["việt nam"],
            "công ty đức minh - việt nam": ["việt nam"],
            "mỹ phẩm abc": [],
            "anh minh": [],
            "ngai mỹ phẩm": [],
            "usa medical inc": [],
            "prefixgermanysuffix": [],
            "công ty abc - mỹ": ["mỹ"],
            "công ty abc - nga": ["nga"],
            "abc, usa": ["mỹ"],
            "xuất xứ: ý": ["ý"],
            "ai-len": ["ai-len"],
            "abc-ai-len": ["ai-len"],
        }
        for text, candidates in cases.items():
            with self.subTest(text=text):
                detection = origins.detect_origin_candidates(text)
                self.assertEqual(detection["origin_candidates"], candidates)
                self.assertNotIn("origin_standard", detection)
                self.assertNotIn("origin_status", detection)
        # Thêm một chữ có thể là lỗi chính tả; regex không được lấy riêng substring germany.
        detection = origins.detect_origin_candidates("germanyx / xgermany")
        self.assertEqual([match["matched_text"] for match in detection["origin_matches"]], ["germanyx", "xgermany"])
        self.assertTrue(all(match["match_kind"] == "auto_corrected" for match in detection["origin_matches"]))

    def test_new_structures_short_codes_and_priority_blockers(self):
        cases = [
            ("TQ", "mapped", "trung quốc"),
            ("acon biotech (hangzhou) co., ltd. trung quốc", "extracted_single", "trung quốc"),
            ("acon biotech (hangzhou) co., ltd. tq", "extracted_single", "trung quốc"),
            ("công ty aeonmed việt nam", "extracted_single", "việt nam"),
            ("công ty cổ phần nhựa y tế việt nam/ việt nam", "extracted_single", "việt nam"),
            ("germany, roche diagnostics gmbh", "extracted_single", "đức"),
            ("đức / hãng abc", "extracted_single", "đức"),
            ("roche diagnostics gmbh, germany", "extracted_single", "đức"),
            ("germany / đức", "extracted_single", "đức"),
            ("abc trung quốc", "needs_review", None),
            ("model tq123", "unmapped", None),
            ("công ty abc có trụ sở tại trung quốc", "needs_review", None),
            ("công ty abc việt nam / đức", "multiple_candidates", None),
            ("đức hoặc tương đương", "needs_review", None),
            ("nhật bản: máy chính", "scoped_origin", None),
            ("công ty anh minh - việt nam", "extracted_single", "việt nam"),
            ("abc ltd. tq123", "unmapped", None),
            ("abc ltd. không phải tq", "needs_review", None),
            ("abc ltd. máy chính tq", "scoped_origin", None),
            ("abc ltd. trụ sở tq", "needs_review", None),
            ("germany ltd. tq", "multiple_candidates", None),
            ("công ty abc 30ml trung quốc", "needs_review", None),
            ("công ty abc x-123 trung quốc", "needs_review", None),
            ("công ty abc 2 trung quốc", "needs_review", None),
            ("germany, roche x-123", "needs_review", None),
            ("germany, roche 30ml", "needs_review", None),
            ("đức, g7", "needs_review", None),
            ("germany, roche x1", "needs_review", None),
            ("germany, roche x1, germany", "needs_review", None),
            ("abc co. x1 trung quốc", "needs_review", None),
            ("abc unlimited trung quốc", "needs_review", None),
            ("abc microcorporation trung quốc", "needs_review", None),
            ("công ty abc " + "dài " * 13 + "trung quốc", "needs_review", None),
            ("abc co. (hangzhou tq", "unmapped", None),
            ("abc ltd. việt nam.;", "extracted_single", "việt nam"),
        ]
        for raw, status, standard in cases:
            with self.subTest(raw=raw):
                result = origins.normalize_origin(raw)
                self.assertEqual(result["origin_status"], status)
                self.assertEqual(result["origin_standard"], standard)
                for match in result["origin_matches"]:
                    self.assertEqual(raw[match["start"]:match["end"]], match["matched_text"])
        for raw in ("tq123", "xtq", "tqx", "abc-tq", "tq-123", "abc_tq", "abc.tq"):
            with self.subTest(code=raw):
                self.assertEqual(origins.detect_origin_candidates(raw)["origin_candidates"], [])
        self.assertIsNone(origins.auto_correct_origin("tq"))
        self.assertIsNone(origins.ORIGIN_RULES["organization_pattern"].search("abc microcorp."))
        self.assertNotIn("tq", [name for name, _ in origins.ORIGIN_RULES["typo_names"]])
        for raw in ("germany / đức", "công ty cổ phần nhựa y tế việt nam/ việt nam"):
            result = origins.normalize_origin(raw)
            self.assertEqual(len(result["origin_candidates"]), 1)
            self.assertEqual(len(result["origin_matches"]), 2)
        for raw, rule in [
            ("công ty aeonmed việt nam", "origin_organization_tail_v1"),
            ("acon biotech (hangzhou) co., ltd. tq", "origin_organization_tail_v1"),
            ("germany, roche diagnostics gmbh", "origin_country_first_v1"),
            ("roche diagnostics gmbh, germany", "origin_manufacturer_suffix_v2"),
        ]:
            self.assertEqual(origins.normalize_origin(raw)["origin_rule"], rule)

    def test_weighted_before_after_and_separate_organization_samples(self):
        baseline = Path(self.directory.name) / "before.csv"
        values = {"TQ": 3, "công ty aeonmed việt nam": 7, "đức / trung quốc": 4}
        with baseline.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=["origin", "origin_standard", "origin_status", "row_count"])
            writer.writeheader()
            for raw, count in values.items():
                writer.writerow(dict(origin=raw, origin_standard="", origin_status=(
                    "multiple_candidates" if raw == "đức / trung quốc" else "needs_review"
                ), row_count=count))
        summary = profile.evaluate_origin_rules(Counter(values), 0, 14, self.output, baseline)
        comparison = summary["comparison"]
        self.assertEqual(comparison["changed_status_rows"], 10)
        self.assertEqual(comparison["changed_status_values"], 2)
        self.assertEqual(comparison["changed_standard_rows"], 10)
        self.assertEqual(comparison["before_covered_rows"], 0)
        self.assertEqual(comparison["after_covered_rows"], 10)
        self.assertEqual(summary["candidate_review_rows"], 4)
        self.assertEqual(summary["organization_tail_rows"], 7)
        with Path(summary["organization_tail_sample_path"]).open(encoding="utf-8-sig", newline="") as file:
            samples = list(csv.DictReader(file))
        self.assertEqual(len(samples), 1)
        self.assertEqual(samples[0]["origin"], "công ty aeonmed việt nam")
        with self.assertRaises(ValueError):
            profile.evaluate_origin_rules(Counter({"TQ": 1}), 0, 1, self.output, baseline)
        with self.assertRaises(ValueError):
            profile.evaluate_origin_rules(Counter(values), 0, 14, self.output, self.output)

    def test_typo_threshold_margin_and_grouping(self):
        self.assertNotIn("spelling_aliases", origins.ORIGIN_RULES["config_snapshot"])
        corrected = origins.auto_correct_origin("viêt nam")
        self.assertEqual(corrected["origin_standard"], "việt nam")
        self.assertEqual(corrected["similarity"], 0.875)
        # strict > threshold, cũng như units; load_rules xóa cache khi đổi config.
        config = copy.deepcopy(origins.ORIGIN_RULES["config_snapshot"])
        path = Path(self.directory.name) / "rules.json"
        for threshold, margin in [(0.875, 0.1), (0.85, 1.0)]:
            config["typo_rules"].update(threshold=threshold, min_margin=margin)
            path.write_text(json.dumps(config), encoding="utf-8")
            with patch.object(origins, "RULES_PATH", path):
                origins.load_rules()
            self.assertIsNone(origins.auto_correct_origin("viêt nam"))
        origins.load_rules()
        for targets, expected in [
            ((("abcdefghi", "a"), ("abcdefghj", "b")), None),
            ((("abcdefghi", "a"), ("abcdefghj", "a")), "a"),
        ]:
            origins.auto_correct_origin.cache_clear()
            with patch.dict(origins.ORIGIN_RULES, {"typo_names": targets}):
                result = origins.auto_correct_origin("abcdefghk")
                self.assertEqual(result["origin_standard"] if result else None, expected)

    def test_typo_corrections_preserve_context_and_ambiguity(self):
        cases = [
            ("viêt nam", "auto_corrected", "việt nam", ["việt nam"]),
            ("trungquốc", "auto_corrected", "trung quốc", ["trung quốc"]),
            ("nhật bàn", "auto_corrected", "nhật bản", ["nhật bản"]),
            ("hãng abc, thổ nhỹ kỳ", "extracted_single", "thổ nhĩ kỳ", ["thổ nhĩ kỳ"]),
            ("xuất xứ máy chính: thổ nhỹ kỳ", "scoped_origin", None, ["thổ nhĩ kỳ"]),
            ("không phải viêt nam", "needs_review", None, ["việt nam"]),
            ("viêt nam hoặc trungquốc", "needs_review", None, ["việt nam", "trung quốc"]),
            ("viêt nam / trungquốc", "multiple_candidates", None, ["việt nam", "trung quốc"]),
            ("agilent", "unmapped", None, []),
            ("erba", "unmapped", None, []),
            ("sebia", "unmapped", None, []),
            ("secbia", "unmapped", None, []),
            ("sebia, pháp", "extracted_single", "pháp", ["pháp"]),
            ("nam phát", "unmapped", None, []),
            ("việt mỹ", "unmapped", None, []),
            ("mpv việt nam", "needs_review", None, ["việt nam"]),
            ("dominican", "needs_review", None, []),
            ("cộng hòa dominica", "needs_review", None, ["dominica"]),
            ("iran", "accepted", "iran", ["iran"]),
            ("iraq", "unmapped", None, []),
        ]
        for text, status, standard, candidates in cases:
            with self.subTest(text=text):
                result = origins.normalize_origin(text)
                self.assertEqual(result["origin_status"], status)
                self.assertEqual(result["origin_standard"], standard)
                self.assertEqual(result["origin_candidates"], candidates)
                for match in result["origin_matches"]:
                    if match["match_kind"] == "auto_corrected":
                        self.assertGreater(match["similarity"], 0.85)
                if status == "auto_corrected":
                    self.assertEqual(result["origin_rule"], "origin_typo_v1")

    def test_typo_report_counts_each_record_once(self):
        counts = Counter({"viêt nam": 3, "viêt nam - việtnam": 4, "viêt nam / trungquốc": 2})
        summary = profile.evaluate_origin_rules(counts, 0, 9, self.output)
        self.assertEqual(summary["typo_matched_rows"], 9)
        self.assertEqual(summary["typo_standardized_rows"], 7)
        self.assertEqual(summary["typo_status_counts"], {
            "auto_corrected": 3, "extracted_single": 4, "multiple_candidates": 2,
        })
        self.assertEqual(summary["auto_corrected_rows"], 3)
        self.assertEqual(summary["exact_rows"], 0)
        self.assertEqual(summary["covered_rows"], 7)

    def test_longest_overlap_deduplication_and_all_evidence(self):
        for text, country in [
            ("vương quốc anh", "vương quốc anh"),
            ("vương quốc liên hiệp anh và bắc ireland", "vương quốc anh"),
            ("united states of america", "mỹ"),
            ("korea, republic of", "hàn quốc"),
            ("switzerland", "thụy sĩ"),
            ("niu di lân", "new zealand"),
            ("niu di-lân", "new zealand"),
        ]:
            with self.subTest(text=text):
                detection = origins.detect_origin_candidates(text)
                self.assertEqual(detection["origin_candidates"], [country])
                self.assertEqual(len(detection["origin_matches"]), 1)
                self.assertEqual(detection["origin_matches"][0]["matched_name"], text)
        detection = origins.detect_origin_candidates("germany - đức / germany")
        self.assertEqual(detection["origin_candidates"], ["đức"])
        self.assertEqual(len(detection["origin_matches"]), 3)

    def test_unicode_whitespace_and_original_positions(self):
        original = " \tHãng ABC,\n" + unicodedata.normalize("NFD", "THUỴ") + "  SỸ  "
        detection = origins.detect_origin_candidates(original)
        self.assertEqual(detection["origin_candidates"], ["thụy sĩ"])
        match = detection["origin_matches"][0]
        self.assertEqual(match["matched_text"], original[match["start"]:match["end"]])
        self.assertEqual(origins._clean_text(match["matched_text"]), match["matched_name"])
        self.assertEqual(origins.normalize_origin(original)["origin_status"], "extracted_single")
        for text in ["  VIỆT\t NAM ", "việt\nnam", "A\u0302\u0301", "\u1100\u1161"]:
            cleaned, offsets = origins._normalized_with_offsets(text)
            self.assertEqual(cleaned, origins._clean_text(text))
            self.assertEqual(len(cleaned), len(offsets))

    def test_regex_compiled_only_during_load_and_names_escaped(self):
        config = copy.deepcopy(origins.ORIGIN_RULES["config_snapshot"])
        config["aliases"]["u.s.a."] = "mỹ"
        config["candidate_rules"]["restricted_names"].append("u.s.a.")
        path = Path(self.directory.name) / "rules.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        with patch.object(origins, "RULES_PATH", path):
            origins.load_rules()
        with patch.object(origins.re, "compile", side_effect=AssertionError("Recompile per record")):
            self.assertEqual(origins.normalize_origin("abc, u.s.a.")["origin_standard"], "mỹ")
            self.assertEqual(origins.detect_origin_candidates("abc, uxsyaz")["origin_candidates"], [])
            origins.normalize_origin("germany - đức")
            origins.detect_origin_candidates("vương quốc anh")

    def test_weighted_report_json_fields_and_separate_rates(self):
        counts = Counter({
            "đức": 10, "germany": 5, "hãng abc, germany": 4,
            "đức / mỹ": 3, "máy chính: nhật bản": 2, "korea": 1,
        })
        summary = profile.evaluate_origin_rules(counts, 2, 27, self.output)
        self.assertEqual(summary["status_counts"], {
            "accepted": 10, "mapped": 6, "auto_corrected": 0, "extracted_single": 4,
            "multiple_candidates": 3, "scoped_origin": 2, "needs_review": 0,
            "unmapped": 0, "missing": 2, "invalid_type": 0,
        })
        self.assertEqual(summary["covered_rows"], 20)
        self.assertEqual(summary["candidate_review_rows"], 5)
        self.assertEqual(summary["review_without_candidates_rows"], 0)
        self.assertAlmostEqual(summary["coverage_all_percent"], 20 / 27 * 100)
        self.assertAlmostEqual(summary["coverage_nonmissing_percent"], 20 / 25 * 100)
        self.assertAlmostEqual(summary["exact_percent_all"], 16 / 27 * 100)
        with self.output.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(sum(int(row["row_count"]) for row in rows), 27)
        for row in rows:
            self.assertIsInstance(json.loads(row["origin_candidates"]), list)
            self.assertIsInstance(json.loads(row["origin_matches"]), list)
        self.assertEqual(rows[3]["origin"], "đức / mỹ")
        self.assertEqual(rows[3]["origin_standard"], "")
        self.assertEqual(json.loads(summary["summary_path"].read_text(encoding="utf-8"))["covered_rows"], 20)

    def test_samples_include_common_and_random_remaining(self):
        counts = Counter({f"hãng {i}, germany": i + 1 for i in range(30)})
        summary = profile.evaluate_origin_rules(counts, 0, sum(counts.values()), self.output)
        with summary["sample_path"].open(encoding="utf-8-sig", newline="") as file:
            samples = list(csv.DictReader(file))
        self.assertEqual(len(samples), 20)
        self.assertEqual(Counter(row["sample_selection"] for row in samples), {
            "top_frequency": 10, "random_remaining_seed_0": 10,
        })
        self.assertEqual(len(set(row["origin"] for row in samples)), 20)

    def test_empty_and_all_missing_inputs(self):
        for total in (0, 4):
            with self.subTest(total=total):
                summary = profile.evaluate_origin_rules(Counter(), total, total, self.output)
                self.assertEqual(summary["covered_rows"], 0)
                self.assertEqual(summary["coverage_all_percent"], 0)
                self.assertEqual(summary["coverage_nonmissing_percent"], 0)

    def test_failed_run_keeps_previous_report(self):
        self.output.write_text("previous report", encoding="utf-8")
        with self.assertRaises(ValueError):
            profile.evaluate_origin_rules(Counter({"đức": 2}), 0, 3, self.output)
        with patch.object(origins, "normalize_origin", side_effect=RuntimeError("failed")):
            with self.assertRaises(RuntimeError):
                profile.evaluate_origin_rules(Counter({"đức": 2}), 0, 2, self.output)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "previous report")
        self.assertFalse(list(Path(self.directory.name).glob("*.tmp")))

    def test_frequency_counts_and_missing_validation(self):
        path = Path(self.directory.name) / "frequency.csv"
        path.write_text(
            "value,is_missing,row_count,percent_all_rows\n"
            "đức,False,10,0\ngermany,False,5,0\n,True,2,0\n",
            encoding="utf-8-sig",
        )
        self.assertEqual(profile.read_origin_frequency(path), (Counter({"đức": 10, "germany": 5}), 17, 2))
        for invalid_row in ("đức,True,10", ",False,2", "đức,False,-1", "đức,False,1.5"):
            with self.subTest(row=invalid_row):
                path.write_text("value,is_missing,row_count\n" + invalid_row + "\n", encoding="utf-8-sig")
                with self.assertRaises(ValueError):
                    profile.read_origin_frequency(path)

    def test_bad_config_rejected_before_replacing_loaded_rules(self):
        loaded_rules = origins.ORIGIN_RULES
        valid = loaded_rules["config_snapshot"]
        cases = [[], {"origin_rules": valid}]
        for key, value in [
            ("accepted", [*valid["accepted"], "đức"]),
            ("aliases", {**valid["aliases"], "đức": "đức"}),
            ("aliases", {**valid["aliases"], "unknown": "not accepted"}),
            ("candidate_rules", {**valid["candidate_rules"], "restricted_names": ["unknown"]}),
            ("candidate_rules", {**valid["candidate_rules"], "segment_separator_pattern": ".*"}),
            ("typo_rules", {**valid["typo_rules"], "threshold": True}),
            ("typo_rules", {**valid["typo_rules"], "threshold": float("nan")}),
            ("typo_rules", {**valid["typo_rules"], "min_margin": -1}),
            ("typo_rules", {**valid["typo_rules"], "min_characters": 0}),
        ]:
            config = copy.deepcopy(valid)
            config[key] = value
            cases.append(config)
        path = Path(self.directory.name) / "rules.json"
        for config in cases:
            with self.subTest(config=config):
                path.write_text(json.dumps(config), encoding="utf-8")
                with patch.object(origins, "RULES_PATH", path):
                    with self.assertRaises(ValueError):
                        origins.load_rules()
                self.assertIs(origins.ORIGIN_RULES, loaded_rules)


class SilverOriginIntegrationTests(unittest.TestCase):
    def setUp(self):
        import equipments_silver
        self.silver = equipments_silver
        self.silver.unit_normalization.load_rules()
        origins.load_rules()
        self.silver.cached_unit_fields.cache_clear()
        self.silver.cached_origin_fields.cache_clear()
        # Thư mục tạm nằm TRONG dự án để checkpoint ghi được đường dẫn tương đối: resolve_checkpoint_path
        # từ chối đường dẫn tuyệt đối kiểu Windows không đi qua thư mục 'data'.
        tmp_root = self.silver.PROJECT_DIR / "tests" / "_tmp"
        tmp_root.mkdir(exist_ok=True)
        self.addCleanup(self.remove_if_empty, tmp_root)  # đăng ký trước nên chạy sau cùng
        self.directory = tempfile.TemporaryDirectory(dir=tmp_root)
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    @staticmethod
    def remove_if_empty(directory):
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()

    def checkpoint_path_of(self, source):
        """Đường dẫn tương đối, dấu '/', hiểu được trên cả Windows và Linux."""
        return source.relative_to(self.silver.PROJECT_DIR).as_posix()

    def equipment(self, origin):
        return {
            "id": "ID-001", "maTbmt": " TB-01 ", "maCdt": "CDT-01",
            "tenThietBi": "Thiết bị", "kyMaHieu": "MX-01/AB",
            "nhanHieu": "Nhãn gốc", "hangSanXuat": "Hãng gốc",
            "xuatXu": origin, "donViTinh": "hộp/300 tests",
            "khoiLuongDouble": "2.000000000000001",
            "donGia": "12345.678901234567890",
            "ngayDangTaiKqlcnt": "2026-10-01T08:00:00",
            "ngayBanHanhQuyetDinh": "2026-09-30T08:00:00",
            "winningCode": ["SUP-01"], "winningName": ["Nhà cung cấp"],
            "diaDiem": [{"name": "Hà Nội"}],
        }

    def test_raw_offsets_values_and_json_storage(self):
        raw = "  Hãng ABC,\tGERMANY  "
        record, issues = self.silver.transform_equipment(self.equipment(raw), "bronze.jsonl", 1)
        self.assertEqual(record["origin_standard"], "đức")
        self.assertEqual(record["origin_status"], "extracted_single")
        match = record["origin_matches"][0]
        self.assertEqual(raw[match["start"]:match["end"]], "GERMANY")
        self.assertEqual(record["origin_raw"], raw)
        self.assertEqual(record["origin"], "hãng abc, germany")
        self.assertEqual(record["quantity"], Decimal("2.000000000000001"))
        self.assertEqual(record["unit_price"], Decimal("12345.678901234567890"))
        self.assertEqual(record["tender_code"], " TB-01 ")
        self.assertEqual(record["model_raw"], "MX-01/AB")
        self.assertEqual(record["manufacturer_raw"], "Hãng gốc")
        self.assertEqual(record["package_content_amount"], 300)
        prepared = self.silver.prepare_parquet_record(record, issues, "2026-10-01_2026-10-08", "test")
        self.assertEqual(json.loads(prepared["origin_candidates"]), ["đức"])
        self.assertEqual(json.loads(prepared["origin_matches"]), record["origin_matches"])
        self.assertIsInstance(self.silver.cached_origin_fields(raw)["origin_matches"], list)

    def test_cache_and_invalid_raw_types(self):
        with patch.object(origins, "normalize_origin", wraps=origins.normalize_origin) as normalize:
            for line in (1, 2):
                self.silver.transform_equipment(self.equipment("Germany"), "bronze.jsonl", line)
            self.assertEqual(normalize.call_count, 1)
        for raw in (123, ["germany"], {"country": "germany"}):
            with self.subTest(raw=raw):
                record, issues = self.silver.transform_equipment(self.equipment(raw), "bronze.jsonl", 1)
                self.assertEqual(record["origin_status"], "invalid_type")
                self.assertIsNone(record["origin_standard"])
                self.assertTrue(any(issue["field"] == "origin_raw" for issue in issues))

    def test_complete_run_parquet_csv_and_summary(self):
        import pyarrow.parquet as pq

        values = ["Germany", "viêt nam", "đức / trung quốc", "xuất xứ máy chính: nhật bản", 123, None,
                  "TQ", "acon biotech (hangzhou) co., ltd. tq", "công ty aeonmed việt nam",
                  "germany, roche diagnostics gmbh", "công ty abc có trụ sở tại trung quốc"]
        source = self.root / "bronze.jsonl"
        source.write_text("".join(json.dumps(self.equipment(value), ensure_ascii=False) + "\n" for value in values), encoding="utf-8")
        chunk = "2026-10-01_2026-10-08"
        checkpoint = self.root / "checkpoint.json"
        checkpoint.write_text(json.dumps({"completed": {chunk: {"path": self.checkpoint_path_of(source), "rows": len(values)}}}), encoding="utf-8")
        self.silver.cached_origin_fields("prewarmed cache")
        with patch.multiple(
            self.silver, CHECKPOINT_PATH=checkpoint, SILVER_DIR=self.root / "silver",
            REPORT_DIR=self.root / "reports", CSV_PATH=self.root / "equipments.csv",
            PROCESS_ALL_CHUNKS=True,
        ), patch.object(self.silver, "setup_logging"):
            self.silver.main()

        summary = json.loads(next((self.root / "reports").glob("equipment_run_*.json")).read_text(encoding="utf-8"))
        self.assertEqual(summary["status"], "completed")
        self.assertEqual(summary["total_parquet_rows"], len(values))
        self.assertEqual(summary["origin_status_counts"], {
            "mapped": 2, "auto_corrected": 1, "multiple_candidates": 1,
            "scoped_origin": 1, "invalid_type": 1, "missing": 1,
            "extracted_single": 3, "needs_review": 1,
        })
        self.assertEqual(summary["origin_standardized_rows"], 6)
        self.assertEqual(summary["origin_organization_tail_rows"], 2)
        self.assertEqual(summary["origin_exact_rows"], 2)
        self.assertEqual(summary["origin_extracted_single_rows"], 3)
        self.assertEqual(summary["origin_candidate_review_rows"], 3)
        self.assertAlmostEqual(summary["origin_exact_percent_all"], 2 / len(values) * 100)
        self.assertAlmostEqual(summary["origin_candidate_review_percent_all"], 3 / len(values) * 100)
        self.assertEqual(summary["origin_rules_sha256"], origins.ORIGIN_RULES["config_sha256"])
        self.assertEqual(summary["origin_rules_snapshot"], origins.ORIGIN_RULES["config_snapshot"])
        stats = summary["files"][0]
        self.assertEqual(stats["origin_status_counts"], summary["origin_status_counts"])
        with pq.ParquetFile(stats["output_file"]) as parquet:
            self.assertTrue(parquet.schema_arrow.equals(self.silver.SCHEMA))
            rows = parquet.read().to_pylist()
        self.assertEqual(rows[0]["origin_raw"], "Germany")
        self.assertEqual(json.loads(rows[0]["origin_matches"])[0]["matched_text"], "Germany")
        self.assertIsNone(rows[2]["origin_standard"])
        self.assertEqual(json.loads(rows[2]["origin_candidates"]), ["đức", "trung quốc"])
        self.assertEqual(rows[6]["origin_standard"], "trung quốc")
        self.assertEqual(rows[7]["origin_rule"], "origin_organization_tail_v1")
        self.assertEqual(rows[9]["origin_rule"], "origin_country_first_v1")
        self.assertIsNone(rows[10]["origin_standard"])
        self.assertEqual(stats["origin_rule_counts"], summary["origin_rule_counts"])
        with (self.root / "equipments.csv").open(encoding="utf-8-sig", newline="") as file:
            csv_rows = list(csv.DictReader(file))
        self.assertEqual(len(csv_rows), len(values))
        self.assertEqual(json.loads(csv_rows[0]["origin_candidates"]), ["đức"])
        with patch.object(origins, "normalize_origin", wraps=origins.normalize_origin) as normalize:
            self.silver.cached_origin_fields("prewarmed cache")
            normalize.assert_called_once()

    def test_profile_frequency_uses_origin_raw_with_newlines(self):
        """Hồi quy lỗi lệch origin_status: profile phải dùng origin_raw (giữ \r\n),
        cùng giá trị mà Silver truyền vào normalize_origin."""
        import pyarrow.parquet as pq

        raw = "+ Xuất xứ: Áo\r\n+ Hãng, nước sản xuất: Dialab/Áo\r\n+ Ký mã hiệu: D95595"
        values = [raw, "Germany", None]
        source = self.root / "bronze.jsonl"
        source.write_text(
            "".join(json.dumps(self.equipment(value), ensure_ascii=False) + "\n" for value in values),
            encoding="utf-8",
        )
        chunk = "2026-10-01_2026-10-08"
        checkpoint = self.root / "checkpoint.json"
        checkpoint.write_text(
            json.dumps({"completed": {chunk: {"path": self.checkpoint_path_of(source), "rows": len(values)}}}),
            encoding="utf-8",
        )
        self.silver.cached_origin_fields("prewarmed cache")
        with patch.multiple(
            self.silver, CHECKPOINT_PATH=checkpoint, SILVER_DIR=self.root / "silver",
            REPORT_DIR=self.root / "reports", CSV_PATH=self.root / "equipments.csv",
            PROCESS_ALL_CHUNKS=True,
        ), patch.object(self.silver, "setup_logging"):
            self.silver.main()

        silver_files = list((self.root / "silver").rglob("*.parquet"))
        self.assertEqual(len(silver_files), 1)
        with pq.ParquetFile(silver_files[0]) as parquet:
            stored_raw = parquet.read(columns=["origin_raw"]).column("origin_raw").to_pylist()
        self.assertEqual(stored_raw[0], raw)

        profile_report_dir = self.root / "reports_profile"
        with patch.object(profile, "REPORT_DIR", profile_report_dir):
            frequency_path = profile.profile_text_field(silver_files, "origin_raw")

        with frequency_path.open(encoding="utf-8-sig", newline="") as file:
            csv_rows = list(csv.DictReader(file))
        non_missing = {row["value"]: row for row in csv_rows if row["is_missing"] == "False"}
        self.assertIn(raw, non_missing)
        self.assertEqual(int(non_missing[raw]["row_count"]), 1)
        self.assertEqual(int(non_missing["Germany"]["row_count"]), 1)
        missing_csv_rows = [row for row in csv_rows if row["is_missing"] == "True"]
        self.assertEqual(len(missing_csv_rows), 1)
        self.assertEqual(int(missing_csv_rows[0]["row_count"]), 1)

        # Bảng tần suất này là đầu vào duy nhất của evaluate_origin_rules:
        # normalize_origin phải nhận đúng giá trị raw (kể cả xuống dòng) như Silver.
        counts, total_rows, missing_count = profile.read_origin_frequency(frequency_path)
        self.assertEqual(counts[raw], 1)
        self.assertEqual(total_rows, len(values))
        self.assertEqual(missing_count, 1)
        with patch.object(origins, "normalize_origin", wraps=origins.normalize_origin) as normalize:
            profile.evaluate_origin_rules(
                counts, missing_count, total_rows,
                output_path=profile_report_dir / "origin_rule_report.csv",
            )
        called_values = [call.args[0] for call in normalize.call_args_list]
        self.assertIn(raw, called_values)


if __name__ == "__main__":
    unittest.main()
