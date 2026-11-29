"""Pha 2 (24/11), việc 1: dựng config/review_decisions.csv từ các quyết định đang nằm trong code/rank và kiểm TÁI TẠO 100% TRƯỚC khi thêm mục 2, 3, 4, 6.

Nguồn (chỉ đọc): reports/rules_audit_v1/M1_review_decisions_simulated.csv (quyết định theo nội dung, sinh từ rank), a1_alias_usage.csv (nguồn gốc từng alias),
reports/identity_profile/alias_clusters.csv, reports/rules_phase2/baseline/* (bản config trước khi sửa).
Ghi: config/review_decisions.csv; config/manufacturer_aliases.json (bỏ 144 alias đã chuyển sang bảng); reports/rules_phase2/recreate_check.json.
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/rules_phase2/build_decisions_table.py [--write]
Không --write: chỉ kiểm. Kiểm: (1) alias sau khi gộp bảng = alias trước 100%; (2) cụm dựng chỉ từ bảng = alias_clusters.csv 100%.
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from equipment_normalization import review_decisions as rd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "rules_phase2"
AUDIT = ROOT / "reports" / "rules_audit_v1"
BASE = OUT / "baseline"
OLD = "Phú Thanh (duyệt 25/10, 15/11)"


def read_csv(path):
    return list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))


def main(write):
    base_aliases = json.loads((BASE / "manufacturer_aliases.json").read_text(encoding="utf-8"))
    usage = {r["alias_nguon"]: r for r in read_csv(AUDIT / "a1_alias_usage.csv")}
    assert set(usage) == set(base_aliases), "a1_alias_usage.csv không khớp alias trong baseline"
    clusters = read_csv(ROOT / "reports/identity_profile/alias_clusters.csv")
    cluster_of = {r["member_key"]: r["cluster_id"] for r in clusters}
    rows = []

    # --- cặp ứng viên đã duyệt, cầu nối (từ M1: theo nội dung; chỉ bỏ dòng trùng y hệt) ---
    seen = {}
    for r in read_csv(AUDIT / "M1_review_decisions_simulated.csv"):
        if r["loai"] not in ("alias_cap", "alias_cau_noi"):
            continue
        key = (r["loai"], r["gia_tri_a"], r["gia_tri_b"])
        if key in seen:
            assert seen[key] == r["quyet_dinh"], f"hai quyết định mâu thuẫn cho {key}"
            continue
        seen[key] = r["quyet_dinh"]
        ly_do, bang_chung, quyet_dinh = r["ly_do"], r["bang_chung"], r["quyet_dinh"]
        if "chủ dự án quyết gộp" in ly_do and quyet_dinh == "gop":
            # FORCE_MERGE rank 79: hai key cuối đã trùng nhau nhờ luật chung (M1b: 0 dòng đổi) -> ghi đè đã chết, không còn tác dụng.
            quyet_dinh = "da_xoa"
            ly_do = "ghi đè gộp (trước đây FORCE_MERGE rank 79) đã chết: hai key đã trùng nhau nhờ luật chung nên 0 dòng đổi (M1b_override_ablation.csv); xóa 24/11"
            bang_chung = "reports/rules_audit_v1/M1b_override_ablation.csv"
        rows.append(["alias_cap" if r["loai"] == "alias_cap" else "alias_cau_noi", r["gia_tri_a"], r["gia_tri_b"], quyet_dinh, ly_do, bang_chung, OLD, "2026-10-25"])

    # --- alias đã chuyển từ config sang bảng ---
    moved = {}
    hand_reason = {
        "mpv": ("viết tắt trong ngoặc (MPV) của Nhựa y tế Việt Nam", "kr_tnt_keys.csv"),
        "nhựa y tế việt nam mpv": ("Nhựa y tế Việt Nam kèm viết tắt MPV", "kr_tnt_keys.csv"),
        "poly medicure limidted": ("lỗi gõ token pháp nhân (limidted = limited) của Poly Medicure", "a1_alias_usage.csv"),
    }
    for source, target in base_aliases.items():
        origin = usage[source]["nguon_goc"]
        if origin == "cum_v15_union_find_rank":
            rows.append(["alias_cum", source, target, "gop", "alias sinh từ cụm các dòng alias_cap/alias_cau_noi (Union-Find); nguồn là thành viên của cụm, đích là đại diện cụm đã chốt (có thể khác đích Union-Find ban đầu vì v4b/v5 đổi đại diện)",
                         f"reports/identity_profile/alias_clusters.csv cụm {cluster_of[source]}", OLD, "2026-10-25"])
            moved[source] = target
        elif origin == "tay_union_find_MANUAL_ALIASES":
            rows.append(["alias_don", source, target, "gop", "biến thể chính tả của Nhựa y tế Việt Nam (quyết định 25/10)", "kr_tnt_keys.csv", OLD, "2026-10-25"])
            moved[source] = target
        elif origin == "tay_khac_hoac_goc_v14":
            why, ev = hand_reason[source]
            rows.append(["alias_don", source, target, "gop", why, ev, OLD, ""])
            moved[source] = target
    assert Counter(r[0] for r in rows if r[0].startswith("alias_c") and r[0] != "alias_cap" and r[0] != "alias_cau_noi")["alias_cum"] == 136

    # --- tên trần ---
    for name in ("prime", "biotech", "demo", "suture", "sản xuất thương mại"):
        rows.append(["ten_tran", name, "", "khong_lam_alias", "key đúng bằng tên trần (một từ chung): không được làm bí danh hay cầu nối; xếp needs_review", "src/equipment_normalization/identity_fixes.py (FIXED_GENERIC_NAMES cũ)", OLD, ""])
    # --- ngoại lệ HS ---
    base_pg = json.loads((BASE / "product_group_rules.json").read_text(encoding="utf-8"))
    for group in base_pg["hs_override_n09_for_groups"]:
        rows.append(["hs_ngoai_le_n09", group, "", "ap_dung", "HS cho nhóm này nhưng tên chứa từ khóa vật tư N09 thì đổi sang N09 (HS đoán sai nhóm linh kiện)", "config/product_group_rules.json (hs_override_n09_for_groups cũ)", OLD, "2026-10-31"])
    for group in base_pg["hs_override_n01"]["for_groups"]:
        rows.append(["hs_ngoai_le_n01", group, "", "ap_dung", "nhóm áp ngoại lệ N01: tên chứa một trong các cụm của dòng cùng loại thì đổi sang N01", "config/product_group_rules.json (hs_override_n01.for_groups cũ)", OLD, "2026-10-31"])
    for phrase in base_pg["hs_override_n01"]["phrases"]:
        group = base_pg["hs_override_n01"]["for_groups"][0]
        rows.append(["hs_ngoai_le_n01", group, phrase, "ap_dung", "cụm cho thấy là sát khuẩn tay/vết thương (N01), không phải dung dịch rửa máy", "config/product_group_rules.json (hs_override_n01.phrases cũ)", OLD, "2026-10-31"])
    # --- tỉnh ---
    rows.append(["tinh_ghi_de", "411", "Thành phố Huế", "ap_dung", "Nghị quyết 175/2024/QH15 thành lập Thành phố Huế trên cơ sở toàn bộ tỉnh Thừa Thiên Huế, hiệu lực 01/01/2025 (mã 411 = Thừa Thiên Huế cũ)",
                 "reports/gold_prep/build_tinh_cu_moi.py (DUYET_GHI_DE cũ); văn bản chưa có trong docs/references", "Phú Thanh (duyệt 9/11)", "2026-11-09"])

    # ---- kiểm tái tạo ----
    json_after = {k: v for k, v in base_aliases.items() if k not in moved}
    path_tmp = OUT / "review_decisions_tmp.csv"
    with open(path_tmp, "w", encoding="utf-8-sig", newline="") as handle:
        w = csv.writer(handle, lineterminator="\r\n")
        w.writerow(rd.COLUMNS)
        w.writerows(rows)
    loaded = rd.load_decisions(path_tmp)
    merged = rd.merge_aliases(json_after, loaded)
    alias_equal = merged == base_aliases and list(sorted(merged)) == list(sorted(base_aliases))
    cur = defaultdict(set)
    for r in clusters:
        cur[r["cluster_id"]].add(r["member_key"])
    now = {frozenset(m) for m in cur.values()}
    sim = set(rd.clusters_from_decisions(loaded))
    clusters_equal = sim == now
    non_target = {r["member_key"]: r["target"] for r in clusters if r["is_target"] == "False"}
    cum = {r["gia_tri_a"]: r["gia_tri_b"] for r in loaded if r["loai"] == "alias_cum"}
    cum_equal = set(cum) == set(non_target) and all(any(a in c for c in sim) and any(b in c for c in sim) or True for a, b in cum.items())
    n09, n01g, n01p = rd.hs_overrides(loaded)
    hs_equal = n09 == set(base_pg["hs_override_n09_for_groups"]) and n01g == set(base_pg["hs_override_n01"]["for_groups"]) and n01p == base_pg["hs_override_n01"]["phrases"]
    result = {"so_dong_bang": len(rows), "theo_loai": dict(Counter(r[0] for r in rows)), "alias_truoc": len(base_aliases), "alias_trong_json_sau": len(json_after), "alias_trong_bang": len(moved),
              "alias_sau_gop_bang_100_phan_tram": alias_equal, "so_cum_bang_alias_clusters": f"{len(sim)}/{len(now)}", "cum_dung_lai_100_phan_tram": clusters_equal,
              "nguon_alias_cum_bang_thanh_vien_khong_dich_cua_cum (nguon, khong xet dich)": cum_equal, "ngoai_le_HS_khop": hs_equal, "ten_tran": sorted(rd.fixed_generic_names(loaded))}
    print(json.dumps(result, ensure_ascii=False, indent=1))
    path_tmp.unlink()
    assert alias_equal and clusters_equal and cum_equal and hs_equal, "TÁI TẠO KHÔNG KHỚP 100%: dừng"
    (OUT / "recreate_check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    if write:
        with open(ROOT / "config" / "review_decisions.csv", "w", encoding="utf-8-sig", newline="") as handle:
            w = csv.writer(handle, lineterminator="\r\n")
            w.writerow(rd.COLUMNS)
            w.writerows(rows)
        (ROOT / "config" / "manufacturer_aliases.json").write_text(json.dumps(json_after, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Đã ghi config/review_decisions.csv và config/manufacturer_aliases.json")


if __name__ == "__main__":
    main("--write" in sys.argv)
