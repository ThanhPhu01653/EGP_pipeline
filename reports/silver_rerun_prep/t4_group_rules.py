"""Mục 4: nhóm hàng — luật từ khóa bổ sung cho 'Chưa phân loại' (mô phỏng chỉ đọc; không sửa config/product_group_rules.json).
Mô phỏng: nạp luật hiện hành bằng product_groups.load_rules(), vá THÊM từ khóa trong bộ nhớ (NEW_KEYWORDS, NEW_STARTS), rồi
  (1) phân loại lại các dòng đang 'unclassified' (chỉ bước từ khóa; chưa tính bước đa số theo key);
  (2) kiểm tác dụng phụ: dòng đang được gán bằng từ khóa/HS có đổi nhóm không khi thêm từ khóa mới;
  (3) đối chiếu từ khóa N0x với mục Phụ lục 01 (bhyt_phu_luc_01.csv): từ khóa có xuất hiện trong tên mục của nhóm đó không.
Chạy: PYTHONPATH=src:reports/silver_rerun_prep .venv-docker/bin/python reports/silver_rerun_prep/t4_group_rules.py"""
import csv, random, collections, re
from common import *
from equipment_normalization import product_groups as PG

H = "Hóa chất, sinh phẩm xét nghiệm / Hóa chất, sinh phẩm xét nghiệm"
LAB = "Vật tư, vật phẩm khác / Vật tư phòng xét nghiệm"
DD = "Vật tư, vật phẩm khác / Dung dịch rửa máy, khử khuẩn dụng cụ"
KHI = "Vật tư, vật phẩm khác / Khí y tế"
PHIM = "Vật tư, vật phẩm khác / Phim, giấy in"
VAI = "Vật tư, vật phẩm khác / Đồ vải, trang phục"
DCPT = "Vật tư, vật phẩm khác / Dụng cụ phẫu thuật, thủ thuật"
KHAC = "Vật tư, vật phẩm khác / Khác"
MAY = "Máy, thiết bị y tế / Máy, thiết bị y tế"
N = lambda i: f"Vật tư y tế / N0{i}"

NEW_KEYWORDS = {
    H: ["định lượng", "đo hoạt độ", "glucose", "cholesterol", "triglycerid", "triglycerides", "triglyceride", "creatinin", "creatinine",
        "uric acid", "acid uric", "urea", "ure", "albumin", "total protein", "protein toàn phần", "bilirubin", "amylase", "ggt", "hba1c", "crp", "tsh", "cea", "anti d",
        "giemsa", "giêm sa", "hematoxylin", "eosin", "thuốc nhuộm", "bộ nhuộm", "xanh methylen", "lugol", "wash solution", "diluent", "dung dịch phá vỡ hồng cầu",
        "acid citric", "acid acetic", "xylen", "xylene", "methanol", "ethanol", "toluen", "formol", "formaldehyde", "glycerin", "glycerol", "calcium hydroxide", "máu cừu",
        "test hbsag", "test hiv", "test hcv", "test nước tiểu", "calcium", "calci toàn phần", "hdl cholesterol", "ldl c", "hdl c", "eugenol", "cortisomol"],
    LAB: ["cuvette", "cuvet", "giếng phản ứng", "sample cup", "cốc đựng hỗn hợp phản ứng", "ống eppendorf", "ống ly tâm", "đĩa petri", "que cấy", "giấy lọc", "cột sắc ký",
          "ống máu lắng", "ống đo tốc độ máu lắng", "ống lấy mẫu", "ống chống đông", "que lấy bệnh phẩm", "đĩa chất thải", "cổng nhận mẫu", "bộ phận phản ứng",
          "xy lanh hút bệnh phẩm", "kim hút bệnh phẩm", "giấy lau kính hiển vi", "dầu soi kính", "dầu parafin", "sáp parafin", "parafin"],
    DD: ["viên khử khuẩn", "viên nén khử khuẩn", "dung dịch khử khuẩn", "nước javen", "javen", "javel", "dung dịch javen", "chloramin b", "oxy già", "nước rửa máy", "dung dịch rửa máy"],
    KHI: ["khí co2", "oxy lỏng", "khí oxy", "co2 y tế"],
    PHIM: ["giấy siêu âm", "giấy monitor", "giấy đo điện tim", "giấy điện tim", "giấy in nhiệt"],
    VAI: ["tạp dề", "tấm trải", "vòng đeo tay bệnh nhân"],
    N(2): ["sáp cầm máu xương", "xốp cầm máu", "bột bó"],
    N(3): ["bơm cho ăn", "kim bướm", "khóa 3 chạc", "khóa ba chạc", "cọc truyền", "giá treo dịch truyền", "dây cho ăn", "mask khí dung", "mask thở oxy", "mask gây mê", "mask thanh quản",
           "ambu", "bóp bóng", "bóng bóp", "túi máu", "túi đựng máu"],
    N(4): ["canuyn mở khí quản", "canuyn mayo", "airway", "bộ hút đờm kín", "bộ hút đàm kín", "bộ đặt nội khí quản"],
    N(5): ["chỉ lanh", "chỉ siêu bền", "chỉ co nướu", "dao lạng mộng", "cán dao"],
    N(7): ["composite", "trâm gai", "trâm tay", "lentulo", "vật liệu trám", "keo dán nha khoa", "etching", "chất hàn tạm", "chất lấy dấu", "sò đánh bóng", "chổi đánh bóng",
           "mặt gương nha khoa", "gương nha khoa", "giấy cắn", "fuji ix", "tay khoan nhanh", "thám trâm", "kim nha khoa", "dầu xịt tay khoan", "thòng lọng cắt polyp", "rọ lấy sỏi",
           "rọ bắt sỏi", "đầu thắt tĩnh mạch thực quản", "bao camera", "túi camera", "bao dây đốt", "bộ nong thận", "vòng tránh thai", "kim cấy chỉ"],
    N(6): ["lưới điều trị thoát vị", "ổ cối"],
    DCPT: ["kẹp rốn", "kéo cắt chỉ", "kéo thẳng", "kẹp mạch máu", "panh thẳng", "kẹp mang kim", "kẹp lấy dị vật", "ngáng miệng", "khay quả đậu", "khay inox", "trụ cắm panh", "cán gương"],
    KHAC: ["bình bột chữa cháy", "biển tên phòng", "bàn làm việc", "ghế gấp", "phụ kiện và nhân công lắp đặt"],
}
NEW_STARTS = {MAY: ["đèn", "bàn khám", "bàn mổ", "bàn đẻ", "bàn tiểu phẫu", "cân sức khỏe", "cân trẻ sơ sinh", "cáng", "kính hiển vi", "sinh hiển vi", "huyết áp điện tử", "huyết áp đồng hồ"]}

PG.load_rules()
R = PG.PRODUCT_GROUP_RULES
OLD_PHRASES = {k: list(v) for k, v in R["phrases"].items()}
OLD_STARTS = {k: list(v) for k, v in R["starts"].items()}
OLD_MAX = R["max_tokens"]
gid_of_l = {(s["l1"], s["l2"]): gid for gid, s in R["groups"].items()}


def patch(new):
    R["phrases"] = {k: list(v) for k, v in OLD_PHRASES.items()}
    R["starts"] = {k: list(v) for k, v in OLD_STARTS.items()}
    if new:
        for gid, lst in NEW_KEYWORDS.items():
            assert gid in R["groups"], gid
            for ph in lst:
                t = PG.tokenize(ph)
                if gid not in R["phrases"].setdefault(t, []): R["phrases"][t].append(gid)
        for gid, lst in NEW_STARTS.items():
            R["starts"].setdefault(gid, []).extend(PG.tokenize(p) for p in lst)
        R["max_tokens"] = max(len(t) for t in R["phrases"])
    else:
        R["max_tokens"] = OLD_MAX
    PG.classify_name.cache_clear()


if __name__ == "__main__":
    con = connect()
    rows = con.execute("""select equipment_name, hs_code_raw, product_group_l1, product_group_l2, product_group_source, count(*) c, count(*) filter (where identity_tier='identified') ci
                          from silver group by all""").fetchall()
    total = sum(r[5] for r in rows); total_id = sum(r[6] for r in rows)
    un = [r for r in rows if r[4] == "unclassified"]
    un_rows = sum(r[5] for r in un)
    out = []; P = out.append
    P("# Mục 4 — Nhóm hàng: từ khóa bổ sung (mô phỏng chỉ đọc)\n")
    P(f"Silver {total:,} dòng; `unclassified` {un_rows:,} ({100*un_rows/total:.2f}%), identified trong đó {sum(r[6] for r in un):,}; tên phân biệt {len(set(r[0] for r in un)):,}. Danh sách 300 tên phổ biến nhất: `t4_unclassified_top300.md` (phủ chỉ 10,3% số dòng `unclassified`: đuôi dài).\n")
    # kiểm tra từ khóa mới với Phụ lục 01
    pl = list(csv.DictReader(open(ROOT / "config/reference/bhyt_phu_luc_01.csv", encoding="utf-8-sig")))
    P("## (0) Từ khóa nhóm N0x đối chiếu Phụ lục 01 (tên mục)\n")
    for gid in [N(i) for i in range(1, 10)]:
        if gid not in NEW_KEYWORDS: continue
        l2 = R["groups"][gid]["l2"]
        for ph in NEW_KEYWORDS[gid]:
            t = PG.tokenize(ph)
            hits = collections.Counter(it["nhom"] for it in pl if t and any(PG.tokenize(it["ten_muc"])[i:i + len(t)] == t for i in range(len(PG.tokenize(it["ten_muc"])) - len(t) + 1)))
            status = "khớp" if hits.get(l2) else ("KHÔNG có trong Phụ lục 01" if not hits else f"Phụ lục 01 xếp {dict(hits)}")
            P(f"- `{l2}` ← `{ph}`: {status}")
    # (1) phân loại lại
    patch(False); base_cls = {}
    patch(True)
    newly = collections.Counter(); newly_ident = collections.Counter(); names_new = collections.defaultdict(collections.Counter)
    still = 0; still_id = 0
    for name, hs, l1, l2, src, c, ci in un:
        g, ph = PG.keyword_match(name) if name else (None, None)
        if g:
            newly[g] += c; newly_ident[g] += ci; names_new[g][(name, ph)] += c
        else:
            still += c; still_id += ci
    gained = sum(newly.values()); gained_id = sum(newly_ident.values())
    P(f"\n## (1) Phân loại thêm\n")
    P(f"- Từ khóa mới: {sum(len(v) for v in NEW_KEYWORDS.values())} cụm + {sum(len(v) for v in NEW_STARTS.values())} cụm 'bắt đầu bằng' (máy).")
    P(f"- **Dòng được phân loại thêm: {gained:,} / {un_rows:,} dòng `unclassified` ({100*gained/un_rows:.1f}%); = {100*gained/total:.2f}% Silver; identified: {gained_id:,}.** `unclassified` còn {still:,} dòng ({100*still/total:.2f}% Silver, trước {100*un_rows/total:.2f}%). Chưa tính bước đa số theo key (có thể giảm thêm).")
    P("- Theo nhóm đích (dòng): " + "; ".join(f"{g.split(' / ')[-1]}: {c:,}" for g, c in newly.most_common()))
    # (2) tác dụng phụ
    changed = collections.Counter(); changed_rows = 0; examples = []
    for name, hs, l1, l2, src, c, ci in rows:
        if src not in ("keyword", "hs"): continue
        hs4, hs6 = PG.parse_hs(hs)
        g, source, detail = PG.classify_name(name or "", hs4, hs6) if name else (None, "unclassified", None)
        cur = gid_of_l.get((l1, l2))
        if g and g != cur:
            changed[(cur, g)] += c; changed_rows += c
            if len(examples) < 4000: examples.append((c, name, cur, g, src))
    P(f"\n## (2) Tác dụng phụ trên dòng ĐÃ có nhóm (nguồn hs/keyword)\n- Đề xuất đặt các từ khóa mới vào mục RIÊNG `keywords_fallback` (chỉ dùng khi luật hiện hành không khớp gì) => 0 dòng đã có nhóm bị đổi theo cấu tạo. Nếu thay vào `keywords` chính (cụm dài hơn thắng) thì dòng đổi nhóm: {changed_rows:,} ({100*changed_rows/total:.3f}% Silver). 15 cặp lớn nhất (cũ → mới: dòng): " + "; ".join(f"{(a or '?').split(' / ')[-1]}→{b.split(' / ')[-1]}: {c:,}" for (a, b), c in changed.most_common(15)))
    P("- 20 ví dụ nhiều dòng nhất (cần xem có đúng hơn không):")
    for c, name, a, b, src in sorted(examples, reverse=True)[:20]: P(f"  - {c} | `{name}` | {(a or '?').split(' / ')[-1]} → {b.split(' / ')[-1]} (nguồn cũ: {src})")
    dl = sum(c for name, hs, l1, l2, src, c, ci in un if name and "pha loãng" in PG.normalize_text(name) or (name and "pha lõang" in PG.normalize_text(name)))
    P(f"- Còn bị chặn có chủ ý: tên chứa 'pha loãng' mà không có 'xét nghiệm' (luật `keyword_requires_any`): {dl:,} dòng `unclassified`, chưa xếp vào hóa chất; cần chủ dự án quyết (xem câu hỏi).")
    # (3) mẫu độ chính xác
    random.seed(SEED)
    pool = [(name, g, ph, c) for g, d in names_new.items() for (name, ph), c in d.items()]
    pool.sort(key=lambda x: (x[1], x[0]))
    # lấy mẫu theo dòng (mỗi tên xuất hiện theo số dòng) để phản ánh tỷ trọng
    weights = [x[3] for x in pool]
    smp = []
    seen = set()
    while len(smp) < 50 and len(seen) < len(pool):
        x = random.choices(pool, weights=weights, k=1)[0]
        if x[0] in seen: continue
        seen.add(x[0]); smp.append(x)
    P(f"\n## (3) 50 mẫu ngẫu nhiên (seed {SEED}, chọn theo trọng số số dòng, mỗi tên một lần): tên → nhóm đề xuất (từ khóa khớp)\n")
    for i, (name, g, ph, c) in enumerate(smp, 1): P(f"{i}. [{c}] `{name[:80]}` → **{g.split(' / ')[-1]}** (`{ph}`)")
    top30 = sorted(pool, key=lambda x: -x[3])[:30]
    P("\n## (4) 30 tên nhiều dòng nhất trong phần được phân loại thêm\n")
    for i, (name, g, ph, c) in enumerate(top30, 1): P(f"{i}. [{c}] `{name[:80]}` → **{g.split(' / ')[-1]}** (`{ph}`)")
    (OUT / "t4_group_rules.md").write_text("\n".join(out), encoding="utf-8")
    import json
    (OUT / "t4_group_rules_proposal.json").write_text(json.dumps({"_ghi_chu": "ĐỀ XUẤT từ khóa bổ sung, CHƯA áp vào config/product_group_rules.json; chờ chủ dự án duyệt", "keywords_them": NEW_KEYWORDS, "keyword_start_only_them": NEW_STARTS}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "dòng báo cáo")
