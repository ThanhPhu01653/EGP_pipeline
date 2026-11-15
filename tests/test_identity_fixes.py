"""Kiểm tra src/equipment_normalization/identity_fixes.py (sửa định danh chốt 12/11 và 15/11/2026).

Chạy: PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_identity_fixes -v
Ví dụ lấy từ dữ liệu thật (tên hãng/model trong reports/identity_fix_sim/v3, v4b) trừ khi ghi chú; số dòng và giá trong
test A là TỰ TẠO để kiểm tra biên.
"""
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

import equipments_silver as silver  # noqa: E402
from equipment_normalization import identity_fixes as fx  # noqa: E402
from test_silver_identity import bronze_row  # noqa: E402


class RuleATests(unittest.TestCase):
    """Luật a: chỉ chặn TÊN TRẦN; không chặn ngành + địa danh."""

    def test_bare_place_names_are_blocked(self):
        for key in ("tianjin", "shenzhen", "jiangsu", "bình phước", "hangzhou", "huaian", "suzhou", "hà nội", "hong kong"):
            with self.subTest(key=key):
                self.assertTrue(fx.is_bare_name(key))

    def test_fixed_generic_words_are_blocked(self):
        for key in ("prime", "biotech", "demo", "suture", "sản xuất thương mại"):
            with self.subTest(key=key):
                self.assertTrue(fx.is_bare_name(key))

    def test_industry_plus_place_is_a_real_company_and_not_blocked(self):
        for key in ("dược vật tư y tế hải dương", "dược phẩm vĩnh phúc", "thiết bị y tế sài gòn", "an phú", "bình an", "gia hưng",
                    "huaian helen", "prime tech surgico", "tianjin grand paper industry", "hangzhou demo medical technology"):
            with self.subTest(key=key):
                self.assertFalse(fx.is_bare_name(key))

    def test_bare_name_cannot_bridge_two_brands(self):
        # Hai hãng riêng chỉ chung tên trần "prime" (dữ liệu thật: prime tech surgico, prime dental manufacturing).
        edges = [("prime tech surgico", "prime"), ("prime", "prime dental manufacturing")]
        self.assertEqual(fx.build_alias_clusters(edges), [])

    def test_bare_name_does_not_break_other_members_of_cluster(self):
        # "tianjin" bị loại khỏi cạnh nhưng hai tên đầy đủ vẫn gộp (tên trần của hãng vẫn ở cụm của hãng).
        edges = [("tianjin grand paper industry", "tianjin grand paper"), ("tianjin grand paper", "tianjin")]
        self.assertEqual(fx.build_alias_clusters(edges), [frozenset({"tianjin grand paper industry", "tianjin grand paper"})])

    def test_industry_plus_place_edge_still_merges(self):
        edges = [("dược vật tư y tế hải dương", "dược vật tư hải dương")]
        self.assertEqual(fx.build_alias_clusters(edges), [frozenset(edges[0])])

    def test_manual_verdict_overrides_rule_a(self):
        # Cụm đã soát tay (verdict dong_y) được miễn luật a: tên trần vẫn gộp.
        edges = [("tianjin grand paper", "tianjin")]
        reviewed = frozenset({"tianjin grand paper", "tianjin"})
        self.assertEqual(fx.build_alias_clusters(edges, reviewed_keys=reviewed), [frozenset(edges[0])])


class RuleBTests(unittest.TestCase):
    """Luật b: chỉ dùng dấu hiệu (csh, nsx, hãng sản xuất, chủ sở hữu, oem, cho, hoặc)."""

    def test_markers_detected(self):
        for key in ("nouvag ag hãng csh richard wolf", "hsx dsrv inc csh siemens healthcare diagnostic product", "abc nsx xyz",
                    "integra neurosciences pr cho integra lifesciences ireland", "vitaltec corporation hoặc covidien",
                    "hãng sản xuất máy chính progetti", "chủ sở hữu bruker daltonics gmbh co kg", "contract maker oem acme"):
            with self.subTest(key=key):
                self.assertTrue(fx.is_compound_name(key))

    def test_marker_must_be_a_whole_token(self):
        # "cho" chỉ tính khi là token riêng; "chocolate", "ocho" không phải dấu hiệu. Tên trần không phải tên ghép.
        for key in ("chocolate labs", "ocho medical", "roche diagnostic", "b braun surgical", "oemer medical"):
            with self.subTest(key=key):
                self.assertFalse(fx.is_compound_name(key))

    def test_no_name_containment_criterion(self):
        # Tiêu chí "chứa tên hai cụm" đã bỏ: tên có hai hãng nhưng không có dấu hiệu thì KHÔNG bị coi là tên ghép.
        self.assertFalse(fx.is_compound_name("sharma ortho system"))
        self.assertFalse(fx.is_compound_name("rudolf riester"))


class SubcontractRuleTests(unittest.TestCase):
    """Luật gia công (15/11): công ty con cùng chủ thì gộp; "A sản xuất cho B" đứng riêng."""

    def test_subsidiaries_of_same_owner_merge(self):
        # B. Braun - Aesculap, Abbott - St. Jude: cạnh (chứa nhau/ model chung) đã được duyệt thì gộp.
        edges = [("b braun surgical", "aesculap"), ("abbott", "st jude medical")]
        clusters = fx.build_alias_clusters(edges)
        self.assertEqual(set(clusters), {frozenset({"b braun surgical", "aesculap"}), frozenset({"abbott", "st jude medical"})})

    def test_contract_manufacturing_name_stands_alone(self):
        # Tên ghép gia công: không gộp vào A, không gộp vào B, và A, B không bị nối qua nó.
        compound = "integra neurosciences pr cho integra lifesciences ireland"
        edges = [("integra neurosciences pr", compound), ("integra lifesciences ireland", compound)]
        self.assertEqual(fx.build_alias_clusters(edges), [])

    def test_bare_names_of_both_brands_stay_in_own_clusters(self):
        compound = "streck csh sysmex"
        edges = [("streck", "streck laboratories"), ("sysmex", "sysmex corporation"), ("streck", compound), ("sysmex", compound)]
        clusters = set(fx.build_alias_clusters(edges))
        self.assertEqual(clusters, {frozenset({"streck", "streck laboratories"}), frozenset({"sysmex", "sysmex corporation"})})
        self.assertFalse(any(compound in c for c in clusters))

    def test_manual_exclusion_is_not_a_bridge(self):
        # verdict tach/loai_ten: tên rời cụm, đứng riêng, không làm cầu nối giữa hai tên còn lại.
        edges = [("a hãng", "b hãng"), ("b hãng", "c hãng")]
        self.assertEqual(fx.build_alias_clusters(edges, manually_excluded=frozenset({"b hãng"})), [])
        self.assertEqual(fx.build_alias_clusters(edges), [frozenset({"a hãng", "b hãng", "c hãng"})])

    def test_manual_verdict_overrides_rule_b(self):
        compound = "nouvag ag hãng csh richard wolf"
        edges = [("nouvag", compound)]
        self.assertEqual(fx.build_alias_clusters(edges), [])
        self.assertEqual(fx.build_alias_clusters(edges, reviewed_keys=frozenset({"nouvag", compound})), [frozenset({"nouvag", compound})])

    def test_representative_is_largest_then_alphabetical(self):
        self.assertEqual(fx.choose_representative(frozenset({"b", "a", "c"}), {"a": 5, "b": 9, "c": 9}), "b")
        self.assertEqual(fx.choose_representative(frozenset({"b", "a"}), {"a": 3, "b": 3}), "a")


class RepresentativeRuleTests(unittest.TestCase):
    """Luật chọn tên đại diện (chốt 15/11): nhiều dòng nhất, bỏ qua tên chứa từ chỉ địa điểm sản xuất; ví dụ lấy từ cụm thật."""

    def test_location_words_come_from_config_not_code(self):
        rules = fx.load_representative_rules()
        words = {" ".join(p) for p in rules["location_phrases"]}
        self.assertEqual(words, {"factory", "plant", "office", "facility", "division", "operations", "manufacturing", "nhà máy", "chi nhánh"})
        import json
        cfg = json.loads(fx.REPRESENTATIVE_RULES_PATH.read_text(encoding="utf-8"))
        self.assertEqual(set(cfg["location_words"]), words)

    def test_skips_largest_name_that_contains_location_word(self):
        # Cụm thật (dược hậu giang): tên nhiều dòng nhất chứa "chi nhánh nhà máy" nên bị bỏ qua.
        cluster = frozenset({"dược hậu giang chi nhánh nhà máy dược phẩm dhg tại hậu giang", "dược phẩm dhg", "dược phẩm dhg mtv"})
        rows = {"dược hậu giang chi nhánh nhà máy dược phẩm dhg tại hậu giang": 102, "dược phẩm dhg": 40, "dược phẩm dhg mtv": 3}
        self.assertEqual(fx.choose_representative(cluster, rows), "dược phẩm dhg")

    def test_real_examples(self):
        self.assertEqual(fx.choose_representative(frozenset({"ashitaka factory of terumo", "terumo"}), {"ashitaka factory of terumo": 1200, "terumo": 300}), "terumo")
        self.assertEqual(fx.choose_representative(frozenset({"abbott ireland diagnostic division", "abbott ireland"}),
                                                  {"abbott ireland diagnostic division": 5353, "abbott ireland": 84}), "abbott ireland")
        self.assertEqual(fx.choose_representative(frozenset({"nhà máy trang thiết bị y tế usm healthcare", "usm healthcare"}),
                                                  {"nhà máy trang thiết bị y tế usm healthcare": 2000, "usm healthcare": 700}), "usm healthcare")

    def test_all_names_contain_location_word_keeps_old_rule(self):
        cluster = frozenset({"arkray factory", "arkray plant", "arkray office"})
        self.assertEqual(fx.choose_representative(cluster, {"arkray factory": 5, "arkray plant": 9, "arkray office": 7}), "arkray plant")

    def test_tie_among_eligible_is_alphabetical(self):
        cluster = frozenset({"zeta", "alpha", "beta factory"})
        self.assertEqual(fx.choose_representative(cluster, {"zeta": 4, "alpha": 4, "beta factory": 99}), "alpha")

    def test_whole_token_match_only(self):
        # "plantation" không phải "plant"; "office" trong "officer" cũng không; "nhà máy" cần đủ hai token liền nhau.
        for key in ("plantation medical", "officer health", "nhà thuốc máy tính"):
            with self.subTest(key=key):
                self.assertFalse(fx.has_location_word(key))
        for key in ("x manufacturing co", "y division", "z nhà máy a", "chi nhánh b"):
            with self.subTest(key=key):
                self.assertTrue(fx.has_location_word(key))

    def test_empty_rules_reproduce_old_rule(self):
        cluster = frozenset({"terumo", "ashitaka factory of terumo"})
        old = {"location_phrases": ()}
        self.assertEqual(fx.choose_representative(cluster, {"terumo": 3, "ashitaka factory of terumo": 9}, old), "ashitaka factory of terumo")

    def test_invalid_config_is_rejected(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for bad in ({"location_words": []}, {"location_words": ["", "factory"]}, {"location_words": "factory"}, {}):
                path = Path(tmp) / "bad.json"
                path.write_text(json.dumps(bad), encoding="utf-8")
                with self.subTest(bad=bad), self.assertRaises((ValueError, KeyError)):
                    fx.load_representative_rules.__wrapped__(path)

    def test_alias_chain_free_after_new_representative(self):
        # Alias thật trong config: đích không bao giờ là khóa nguồn (alias chỉ tra một lần).
        import json
        aliases = json.loads((ROOT / "config" / "manufacturer_aliases.json").read_text(encoding="utf-8"))
        self.assertTrue(all(target not in aliases for target in aliases.values()))
        self.assertTrue(all(k != v for k, v in aliases.items()))


def units(**kwargs):
    """{đơn_vị: (số_dòng, [giá...])}. Giá và số dòng TỰ TẠO."""
    return {name: (rows, [Decimal(str(p)) for p in prices]) for name, (rows, prices) in kwargs.items()}


class UnitEquivalenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = fx.load_unit_equivalence_rules()

    def test_config_values(self):
        self.assertEqual(self.rules["count_units"], frozenset({"cái", "chiếc", "cây", "sợi", "bộ", "ống"}))
        self.assertEqual((self.rules["min_priced_rows"], self.rules["ratio_min"], self.rules["ratio_max"]), (2, Decimal("0.77"), Decimal("1.3")))

    def test_similar_median_price_merges_into_larger_unit(self):
        got = fx.unit_equivalence_map(units(cái=(10, [100, 100, 110]), ống=(3, [120, 130, 125])), self.rules)
        self.assertEqual(got, {"ống": "cái"})

    def test_price_double_is_rejected(self):
        # Ví dụ thật: bộ đắt gần gấp đôi cái (wenzhou jianda ak20811: cái 144.000, bộ 253.375 → 1,76).
        got = fx.unit_equivalence_map(units(cái=(65, [144000, 144000]), bộ=(28, [253375, 253375])), self.rules)
        self.assertEqual(got, {})

    def test_boundaries_are_inclusive(self):
        self.assertEqual(fx.unit_equivalence_map(units(cái=(5, [100, 100]), bộ=(4, [130, 130])), self.rules), {"bộ": "cái"})   # 1,3
        self.assertEqual(fx.unit_equivalence_map(units(cái=(5, [100, 100]), bộ=(4, [77, 77])), self.rules), {"bộ": "cái"})     # 0,77
        self.assertEqual(fx.unit_equivalence_map(units(cái=(5, [100, 100]), bộ=(4, [131, 131])), self.rules), {})
        self.assertEqual(fx.unit_equivalence_map(units(cái=(5, [100, 100]), bộ=(4, [76, 76])), self.rules), {})

    def test_needs_two_priced_rows_each_side(self):
        self.assertEqual(fx.unit_equivalence_map(units(cái=(10, [100, 100]), sợi=(5, [100])), self.rules), {})
        self.assertEqual(fx.unit_equivalence_map(units(cái=(10, [100, 100]), sợi=(5, [])), self.rules), {})

    def test_units_outside_count_group_are_ignored(self):
        self.assertEqual(fx.unit_equivalence_map(units(cái=(10, [100, 100]), hộp=(5, [100, 100])), self.rules), {})

    def test_transitive_merge_inside_group(self):
        # cái-cây 1,25 đạt; cây-sợi 1,2 đạt; cái-sợi 1,5 không đạt, nhưng gộp bắc cầu cả ba về cái.
        got = fx.unit_equivalence_map(units(cái=(10, [100, 100]), cây=(5, [125, 125]), sợi=(3, [150, 150])), self.rules)
        self.assertEqual(got, {"cây": "cái", "sợi": "cái"})

    def test_apply_unit_equivalence_rewrites_unit_compare_and_key_in_parquet(self):
        # Chạy bước hậu xử lý thật của Silver trên Parquet tạm (dòng và giá TỰ TẠO).
        def row(i, mk, ml, unit, price, tier="identified"):
            key = f"{mk}|{ml}|{unit}" if tier == "identified" else None
            # Như Silver thật (trước bước A): base_unit = đơn vị gốc của dòng, base_factor = 1 với đơn vị đếm đơn.
            return {"source_id": str(i), "manufacturer_key": mk, "model_loose": ml, "unit_compare": unit, "unit_price": Decimal(price),
                    "identity_tier": tier, "comparison_key": key, "base_unit": unit, "base_factor": 1}

        rows = [row(i, "hãng x", "m1", "cái", 100) for i in range(3)] + [row(10 + i, "hãng x", "m1", "ống", 110) for i in range(2)]
        rows += [row(20 + i, "hãng x", "m2", "cái", 100) for i in range(2)] + [row(30 + i, "hãng x", "m2", "bộ", 300) for i in range(2)]
        rows += [row(40, "hãng x", "m1", "ống", 110, tier="unidentified")]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            path = tmp / "equipments_test.parquet"
            pq.write_table(pa.Table.from_pylist(rows, schema=silver.SCHEMA), path)
            files = [{"output_file": str(path), "parquet_rows": len(rows), "chunk": "test"}]
            old_dir = silver.REPORT_DIR
            silver.REPORT_DIR = tmp
            try:
                result = silver.apply_unit_equivalence(files, "run_test")
            finally:
                silver.REPORT_DIR = old_dir
            out = pq.read_table(path).to_pylist()
        self.assertEqual(result["rows_changed"], 2)
        self.assertEqual(files[0]["unit_equivalence_rows"], 2)
        by_id = {r["source_id"]: r for r in out}
        self.assertEqual(by_id["10"]["unit_compare"], "cái")
        self.assertEqual(by_id["10"]["comparison_key"], "hãng x|m1|cái")
        self.assertEqual(by_id["10"]["base_unit"], "cái")                # base_unit đi theo unit_compare mới (chốt 15/11)
        self.assertEqual(by_id["10"]["base_factor"], 1)
        self.assertEqual(by_id["30"]["unit_compare"], "bộ")              # m2: bộ đắt gấp 3 lần, giữ riêng
        self.assertEqual(by_id["30"]["comparison_key"], "hãng x|m2|bộ")
        self.assertEqual(by_id["40"]["unit_compare"], "ống")             # không identified: không đổi
        self.assertEqual(by_id["40"]["base_unit"], "ống")
        self.assertIsNone(by_id["40"]["comparison_key"])
        # Bất biến Gold: mỗi comparison_key đúng một base_unit và một unit_compare (trước khi sửa: m1 có cả "cái" và "ống")
        per_key = {}
        for r in out:
            if r["identity_tier"] == "identified":
                per_key.setdefault(r["comparison_key"], set()).add((r["unit_compare"], r["base_unit"]))
        self.assertTrue(all(len(v) == 1 for v in per_key.values()), per_key)

    def _run_a_on(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            path = tmp / "equipments_test.parquet"
            pq.write_table(pa.Table.from_pylist(rows, schema=silver.SCHEMA), path)
            files = [{"output_file": str(path), "parquet_rows": len(rows), "chunk": "test"}]
            old_dir = silver.REPORT_DIR
            silver.REPORT_DIR = tmp
            try:
                silver.apply_unit_equivalence(files, "run_test")
            finally:
                silver.REPORT_DIR = old_dir
            return pq.read_table(path).to_pylist()

    @staticmethod
    def _row(i, unit, base_unit, base_factor, price=100):
        return {"source_id": str(i), "manufacturer_key": "hãng x", "model_loose": "m1", "unit_compare": unit, "unit_price": Decimal(price),
                "identity_tier": "identified", "comparison_key": f"hãng x|m1|{unit}", "base_unit": base_unit, "base_factor": base_factor}

    def test_apply_stops_if_a_changed_row_has_base_factor_other_than_1(self):
        # ống/cái có giá gần nhau nên A gộp; dòng "ống" có base_factor = 10 (vd quy cách) -> DỪNG, không đoán.
        rows = [self._row(i, "cái", "cái", 1) for i in range(3)]
        rows += [self._row(10, "ống", "ống", 10), self._row(11, "ống", "ống", 1)]
        with self.assertRaises(ValueError) as ctx:
            self._run_a_on(rows)
        self.assertIn("base_factor", str(ctx.exception))

    def test_apply_stops_if_base_unit_is_not_the_old_unit(self):
        rows = [self._row(i, "cái", "cái", 1) for i in range(3)]
        rows += [self._row(10, "ống", "bộ", 1), self._row(11, "ống", "ống", 1)]
        with self.assertRaises(ValueError) as ctx:
            self._run_a_on(rows)
        self.assertIn("base_unit", str(ctx.exception))

    def test_apply_leaves_rows_not_changed_by_a_untouched_including_d7_conversion(self):
        # D7 giữ nguyên: lít -> ml (hệ số 1000) không thuộc nhóm đếm nên A không chạm, base_unit/base_factor không đổi.
        rows = [self._row(i, "cái", "cái", 1) for i in range(3)] + [self._row(10, "ống", "ống", 1), self._row(11, "ống", "ống", 1)]
        rows += [self._row(20, "lít", "ml", 1000), self._row(21, "hộp 100 test", "test", 100)]
        out = {r["source_id"]: r for r in self._run_a_on(rows)}
        self.assertEqual((out["20"]["unit_compare"], out["20"]["base_unit"], out["20"]["base_factor"]), ("lít", "ml", 1000))
        self.assertEqual((out["21"]["unit_compare"], out["21"]["base_unit"], out["21"]["base_factor"]), ("hộp 100 test", "test", 100))
        self.assertEqual(out["10"]["base_unit"], "cái")

    def test_rebase_unit_pure_function(self):
        self.assertEqual(fx.rebase_unit_after_equivalence("ống", 1, "ống", "cái"), "cái")
        for bad in ((None, None), ("ống", 2), ("ống", None), ("bộ", 1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fx.rebase_unit_after_equivalence(bad[0], bad[1], "ống", "cái")


class ModelMoTaFlagTests(unittest.TestCase):
    """C: cờ model_mo_ta; không loại dòng khỏi identified."""

    def test_vietnamese_description_with_three_accented_words(self):
        # Mẫu thật (v3): "Ký mã hiệu/ Nhãn mác sản phẩm (bộ ghi): SEER 1000"
        self.assertTrue(fx.is_model_mo_ta("Ký mã hiệu/ Nhãn mác sản phẩm (bộ ghi): SEER 1000", "hệ thống holter nhịp tim 24h"))

    def test_mostly_equal_to_equipment_name(self):
        # Mẫu thật: model "Anti-AB (IgM)" cho "thuốc thử nhóm máu ab (anti ab)": 2/3 token trùng.
        self.assertTrue(fx.is_model_mo_ta("Anti-AB (IgM)", "thuốc thử nhóm máu ab (anti ab)"))

    def test_phrases(self):
        for model in ("Không có", "theo hồ sơ mời thầu", "các cỡ", "Size M, L (các cỡ)"):
            with self.subTest(model=model):
                self.assertTrue(fx.is_model_mo_ta(model, "x"))

    def test_normal_model_codes_are_not_flagged(self):
        for model in ("BT.VKC.01", "ODD: MPV", "DI-HL", "7K71-01", "KR", "THEODORE 12", "Ký hiệu 12"):
            with self.subTest(model=model):
                self.assertFalse(fx.is_model_mo_ta(model, "bơm tiêm 10ml"))

    def test_missing_or_non_text_model(self):
        for model in (None, "", "   ", 771200):
            with self.subTest(model=model):
                self.assertFalse(fx.is_model_mo_ta(model, "x"))

    @classmethod
    def setUpClass(cls):
        silver.unit_normalization.load_rules()
        silver.origin_normalization.load_rules()
        silver.identity_normalization.load_rules()
        silver.cached_unit_fields.cache_clear()
        silver.cached_origin_fields.cache_clear()
        silver.cached_identity_fields.cache_clear()

    def transform(self, model):
        record, _ = silver.transform_equipment(bronze_row("Bio-Rad Laboratories Inc.", model), Path("x.json"), 1)
        return record

    def test_schema_has_flag_column(self):
        self.assertIn("model_mo_ta", silver.SCHEMA.names)
        self.assertEqual(silver.SCHEMA.field("model_mo_ta").type, pa.bool_())

    def test_flag_does_not_change_identity_tier_in_silver_record(self):
        normal = self.transform("BT-01")
        self.assertFalse(normal["model_mo_ta"])
        self.assertEqual(normal["identity_tier"], "identified")
        described = self.transform("Hộp đựng bơm tiêm dùng một lần")
        self.assertTrue(described["model_mo_ta"])
        self.assertEqual(described["identity_tier"], "identified")      # model mô tả vẫn identified (chỉ gắn cờ)
        self.assertTrue(described["comparison_key"].startswith("bio rad laboratories|"))


if __name__ == "__main__":
    unittest.main()
