"""Kiểm tra pha 2 kiểm kê luật (24/11/2026): bảng quyết định theo nội dung, luật chung lỗi gõ token pháp nhân (M4), token SE/SAE và alias viết tắt (M5),
cụm tham chiếu mới, báo cáo quyết định lỗi thời.
Chạy: PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_rules_phase2 -v
Chuỗi hãng lấy từ dữ liệu thật của Silver (reports/rules_audit_v1/M4_candidates_claude.csv, M5_candidates_claude.csv, phat_hien_moi.csv); đây là nhãn do trợ lý AI chấm, chủ dự án đã chốt dùng.
"""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import review_decisions_stale as stale  # noqa: E402
from equipment_normalization import identity, product_groups  # noqa: E402
from equipment_normalization import identity_fixes as fx  # noqa: E402
from equipment_normalization import review_decisions as rd  # noqa: E402

HEADER = ",".join(rd.COLUMNS)


def table(*lines):
    path = Path(tempfile.mkdtemp()) / "review_decisions.csv"
    path.write_text("\ufeff" + HEADER + "\r\n" + "\r\n".join(lines) + "\r\n", encoding="utf-8")
    return path


def line(loai, a, b="", q="gop", why="lý do", ev="bằng chứng", who="Phú Thanh (duyệt 24/11, theo nhãn AI)", day="2026-11-24"):
    return ",".join([loai, a, b, q, why, ev, f'"{who}"', day])


class DecisionTableTests(unittest.TestCase):
    def test_loader_rejects_bad_structure(self):
        with self.assertRaises(ValueError):
            rd.load_decisions(table(line("alias_cap", "a", "b", "khong_hieu")))                    # quyet_dinh sai
        with self.assertRaises(ValueError):
            rd.load_decisions(table(line("loai_la", "a", "b")))                                    # loai sai
        with self.assertRaises(ValueError):
            rd.load_decisions(table(line("alias_don", "a", "")))                                   # thiếu gia_tri_b
        with self.assertRaises(ValueError):
            rd.load_decisions(table(line("alias_don", "a", "b"), line("alias_don", "a", "b")))     # trùng
        with self.assertRaises(ValueError):
            rd.load_decisions(table(line("alias_don", "a", "b", why="")))                          # thiếu lý do
        bad = Path(tempfile.mkdtemp()) / "x.csv"
        bad.write_text("loai,gia_tri_a\r\nalias_don,a\r\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            rd.load_decisions(bad)                                                                 # cột sai

    def test_merge_aliases_conflict_and_chain(self):
        rows = rd.load_decisions(table(line("alias_don", "a", "b"), line("alias_cum", "c", "d")))
        self.assertEqual(rd.merge_aliases({"x": "y"}, rows), {"x": "y", "a": "b", "c": "d"})
        with self.assertRaises(ValueError):
            rd.merge_aliases({"a": "khac"}, rows)                                                  # nguồn trùng, đích khác
        with self.assertRaises(ValueError):
            rd.merge_aliases({"b": "z"}, rows)                                                     # dây chuyền: đích b lại là nguồn
        self.assertEqual(rd.merge_aliases({"a": "b"}, rows)["a"], "b")                             # trùng y hệt là hợp lệ

    def test_clusters_are_built_from_content_only(self):
        rows = rd.load_decisions(table(
            line("alias_cap", "a", "b"), line("alias_cap", "b", "c"), line("alias_cap", "x", "y", "khong_gop"),
            line("alias_cap", "p", "q", "da_xoa"), line("alias_cau_noi", "c", "d")))
        self.assertEqual(set(rd.clusters_from_decisions(rows)), {frozenset("abcd")})               # khong_gop và da_xoa không tạo cụm

    def test_real_table_is_valid_and_complete(self):
        rows = rd.load_decisions()
        kinds = {r["loai"] for r in rows}
        self.assertEqual(kinds, set(rd.VALID))
        for r in rows:
            self.assertTrue(r["ly_do"] and r["nguoi_duyet"] and r["bang_chung"] or r["loai"] == "alias_cap", r)
            self.assertNotRegex(r["gia_tri_a"] + r["gia_tri_b"], r"^\d+$" if r["loai"].startswith("alias") else r"^$x")   # khóa theo nội dung, không theo số thứ tự
        old = [r for r in rows if r["nguoi_duyet"] == "Phú Thanh (duyệt 25/10, 15/11)"]
        new = [r for r in rows if r["nguoi_duyet"] == "Phú Thanh (duyệt 24/11, theo nhãn AI)"]
        self.assertGreater(len(old), 300)
        self.assertEqual(len(old) + len(new) + sum(1 for r in rows if r["nguoi_duyet"] == "Phú Thanh (duyệt 9/11)"), len(rows))
        dead = [r for r in rows if r["quyet_dinh"] == "da_xoa"]
        self.assertEqual(len(dead), 1)                                                             # FORCE_MERGE rank 79 đã chết, ghi lý do
        self.assertIn("đã chết", dead[0]["ly_do"])

    def test_real_clusters_match_alias_cum_rows(self):
        rows = rd.load_decisions()
        members = {k for c in rd.clusters_from_decisions(rows) for k in c}
        cum = [r for r in rows if r["loai"] == "alias_cum"]
        self.assertEqual(len(cum), 136)
        self.assertTrue(all(r["gia_tri_a"] in members for r in cum))                               # mọi alias_cum là thành viên của một cụm dựng từ bảng
        self.assertEqual(len(rd.clusters_from_decisions(rows)), 115)

    def test_code_reads_the_table_not_constants(self):
        rows = rd.load_decisions()
        self.assertEqual(fx.FIXED_GENERIC_NAMES, rd.fixed_generic_names(rows))
        self.assertEqual(fx.FIXED_GENERIC_NAMES, {"prime", "biotech", "demo", "suture", "sản xuất thương mại"})
        product_groups.load_rules()
        n09, n01_groups, n01_phrases = rd.hs_overrides(rows)
        self.assertEqual(product_groups.PRODUCT_GROUP_RULES["override_n09_for"], n09)
        self.assertEqual(product_groups.PRODUCT_GROUP_RULES["override_n01_for"], n01_groups)
        self.assertEqual(len(n01_phrases), 4)
        config = json.loads((ROOT / "config" / "product_group_rules.json").read_text(encoding="utf-8"))
        self.assertNotIn("hs_override_n01", config)
        self.assertNotIn("hs_override_n09_for_groups", config)
        self.assertEqual(rd.province_overrides(rows)[0][:2], ("411", "Thành phố Huế"))
        source = (ROOT / "reports" / "gold_prep" / "build_tinh_cu_moi.py").read_text(encoding="utf-8")
        self.assertNotIn('("411"', source)
        for name in ("NO_MERGE = {", "BRIDGE_106 = [", "BRIDGE_ROCHE = [", "FORCE_MERGE = {"):
            self.assertNotIn(name, (ROOT / "reports" / "identity_profile" / "union_find_aliases.py").read_text(encoding="utf-8"))

    def test_aliases_reach_identity_rules(self):
        identity.load_rules()
        aliases = identity.IDENTITY_RULES["aliases"]
        self.assertEqual(aliases["mpv"], "nhựa y tế việt nam")                                     # alias_don trong bảng
        self.assertIn("nhựa y tế vn", aliases)
        self.assertNotIn("mpv", json.loads((ROOT / "config" / "manufacturer_aliases.json").read_text(encoding="utf-8")))
        self.assertGreaterEqual(len(aliases), 1818 + 30)


class LegalEntityTypoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        identity.load_rules()

    def key(self, value):
        result = identity.manufacturer_key(value)
        return result["manufacturer_key"], result["manufacturer_status"]

    def test_typo_of_long_latin_legal_token_at_the_end_is_cut(self):
        for value, expected in (("Zeta Coporation", "zeta"), ("Kitazato Corperation", "kitazato"), ("Jeil Medical Corparation", "jeil medical"),
                                ("Serim Research Coporation", "serim research"), ("Poly Medicure Limidted", "poly medicure"),
                                ("Zeta Company Private Limitted", "zeta")):
            with self.subTest(value=value):
                self.assertEqual(self.key(value), (expected, "accepted"))

    def test_rule_does_not_touch_other_words(self):
        for value, expected in (("Primary Care", "primary care"), ("Companion Medical", "companion medical"), ("Siemens Healthcare", "siemens healthcare"),
                                ("Limit Switch", "limit switch")):
            with self.subTest(value=value):
                self.assertEqual(self.key(value), (expected, "accepted"))
        self.assertEqual(self.key("Coporation"), ("coporation", "accepted"))                     # token duy nhất: không cắt (không để key rỗng)

    def test_every_one_of_the_75_reviewed_keys_is_caught(self):
        path = ROOT / "reports" / "rules_audit_v1" / "M4_candidates_claude.csv"
        if not path.exists():
            self.skipTest("không có M4_candidates_claude.csv (reports/ không nằm trong git)")
        rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
        self.assertEqual(len(rows), 75)
        saved = dict(identity.IDENTITY_RULES["aliases"])
        identity.IDENTITY_RULES["aliases"] = {}
        identity.manufacturer_key.cache_clear()
        try:
            for r in rows:
                key = r["key_truoc_alias"]
                self.assertNotEqual(identity.manufacturer_key(key)["manufacturer_key"], key, key)      # key cũ (trước alias) không còn là key
                new = identity.manufacturer_key(key)["manufacturer_key"]
                self.assertTrue(key.startswith(new + " ") and key.split()[-1] not in new.split(), key)   # chỉ cắt từ cuối (có thể cắt tiếp "co" đứng trước)
        finally:
            identity.IDENTITY_RULES["aliases"] = saved
            identity.manufacturer_key.cache_clear()

    def test_se_sae_are_legal_forms(self):
        self.assertEqual(self.key("KLS Martin SE"), ("kls martin", "accepted"))
        self.assertEqual(self.key("Egyptian Company for Biotechnology SAE"), ("egyptian company for biotechnology", "accepted"))
        self.assertIn("se", identity.IDENTITY_RULES["latin_tokens"])
        self.assertIn("sae", identity.IDENTITY_RULES["latin_tokens"])

    def test_abbreviation_aliases_and_erba(self):
        self.assertEqual(self.key("Hopf, Ringleb & Co. GmbH & CIE (HORICO)"), ("hopf ringleb co gmbh cie", "accepted"))
        self.assertEqual(self.key("Erba Lachemma"), ("erba lachema", "accepted"))
        self.assertEqual(self.key("PLEXUS (XIAMEN)"), ("plexus", "accepted"))
        aliases = identity.IDENTITY_RULES["aliases"]
        self.assertTrue(all(t not in aliases for t in aliases.values()), "alias dây chuyền")


class ReferencePhraseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        identity.load_rules()

    def test_new_phrases_without_flag_catch_whenever_present(self):
        for value in ("Chi tiết theo bảng đáp ứng kỹ thuật", "Theo biểu đáp ứng yêu cầu kỹ thuật của E-HSDT"):
            with self.subTest(value=value):
                self.assertEqual(identity.manufacturer_key(value)["manufacturer_status"], "needs_review")
                self.assertEqual(identity.model_status(value)["model_status"], "placeholder")

    def test_mua_tai_flag_is_per_phrase(self):
        main_only = identity.IDENTITY_RULES["reference_main_only"]
        self.assertEqual(main_only, {"mua tại"})
        self.assertEqual(identity.manufacturer_key("Mua tại Việt Nam")["manufacturer_status"], "needs_review")
        self.assertEqual(identity.manufacturer_key("Harris/ Mua tại Việt Nam")["manufacturer_status"], "accepted")
        self.assertEqual(identity.manufacturer_key("Micare (Mua tại Việt Nam)")["manufacturer_status"], "accepted")
        self.assertEqual(identity.manufacturer_key("Tham chiếu bảng chào giá")["manufacturer_status"], "needs_review")     # cụm cũ không có cờ: giữ hành vi cũ
        self.assertEqual(identity.manufacturer_key("Acme tham chiếu")["manufacturer_status"], "needs_review")              # vẫn bắt dù đi kèm tên riêng

    def test_flag_config_is_validated(self):
        config = json.loads((ROOT / "config" / "identity_rules.json").read_text(encoding="utf-8"))
        self.assertEqual(config["reference_phrase_options"], {"mua tại": {"chi_khi_chiem_phan_chinh": True}})
        self.assertEqual(config["legal_entity_typo"], {"min_legal_chars": 6, "max_distance": 1})


class StaleReportTests(unittest.TestCase):
    def test_stale_rows_flags_dead_alias_and_split_decisions(self):
        rows = rd.load_decisions(table(
            line("alias_don", "viet tat", "hang a"), line("alias_don", "chet", "hang b"),
            line("alias_cap", "k1", "k2"), line("alias_cap", "k3", "k4", "khong_gop"), line("alias_cap", "k5", "k6"),
            line("ten_tran", "prime", "", "khong_lam_alias")))
        pre = {"viet tat": 5, "hang a": 3, "k1": 2, "k2": 2, "k3": 1, "k4": 1, "k5": 4, "prime": 1}
        post = {"hang a": 8, "k1": 2, "k2": 2, "k3": 1, "k4": 1, "k5": 4, "prime": 1}
        out = stale.stale_rows(rows, {}, pre, post)
        status = {(r[1], r[2]) for r in out}
        self.assertIn(("alias_don: chet | hang b", "alias_het_dong"), status)
        self.assertIn(("alias_cap: k1 | k2", "key_hai_phia_da_khac"), status)                   # quyết định gộp nhưng hai key đang khác nhau
        self.assertNotIn(("alias_cap: k3 | k4", "da_bi_gop"), status)
        self.assertFalse([r for r in out if "viet tat" in r[1]])                                  # alias còn dòng: không lỗi thời
        out2 = stale.stale_rows(rows, {"ali": "hang a", "mat": "x"}, pre, post)
        self.assertEqual({r[1] for r in out2 if r[2] == "alias_het_dong" and r[0] == "manufacturer_aliases.json"}, {"ali -> hang a", "mat -> x"})

    def test_write_report_is_not_part_of_blocking_path(self):
        source = (ROOT / "src" / "equipments_silver.py").read_text(encoding="utf-8")
        self.assertIn("review_decisions_stale.write_report(run_id, SILVER_DIR, REPORT_DIR / 'stale_decisions')", source)   # dùng thư mục của chính lượt chạy (test không ghi vào báo cáo thật)
        self.assertIn("except Exception as stale_error", source)                                   # lỗi báo cáo chỉ log, không dừng Silver


if __name__ == "__main__":
    unittest.main()
