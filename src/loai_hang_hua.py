"""Luật chung 2 của loại hàng v7 (06/12): TÊN LOẠI HÀNG HỨA THUỘC TÍNH NÀO THÌ LUẬT PHẢI ĐÒI THUỘC TÍNH ĐÓ (ràng buộc của config, kiểm bằng test).

Bài toán: tên loại hàng là lời hứa với người xem ("Đè lưỡi gỗ"); điều kiện khớp ở config có thể chỉ đòi "đè lưỡi" nên inox, kim loại lọt vào. Bản kiểm v4
(audit_hua_thuoc_tinh.py) chỉ LIỆT KÊ và bỏ sót "gỗ". Hàm dưới đây biến phép kiểm thành ràng buộc: test fail khi còn token như vậy.

Với mỗi họ và mỗi giá trị trục, lấy các từ của TÊN HIỂN THỊ loại hàng (đúng như Catalog.name_of dựng: mẫu tên `mau_ten` bỏ chỗ {trục}, hoặc ten_ho; cộng ten_gia_tri
của giá trị không bị ẩn). Bỏ các từ:
  1. nằm trong từ bắt buộc của họ (tu_bat_buoc);
  2. nằm trong mẫu nhận diện của giá trị trục mà loại hàng đòi (với tên họ: của mọi giá trị của mọi trục của họ);
  3. nằm trong danh từ đầu được phép của họ (cho_phep = 1, kể cả nhóm dùng chung): luật đòi tên BẮT ĐẦU bằng danh từ đó nên đó cũng là điều kiện đòi;
  4. nằm trong danh sách từ chung (config/loai_hang_tu_chung.csv, sinh theo tần suất bởi reports/loai_hang_v1/gen_tu_chung.py; so khớp CÓ DẤU).
Từ còn lại là thuộc tính được hứa mà luật không đòi. Mỗi ca sửa theo một trong hai cách (xem reports/loai_hang_v1/REPORT_v7.md):
  (a) đổi tên loại hàng cho đúng với luật; (b) thêm thuộc tính vào điều kiện theo cơ chế trục hiện có (tên không ghi thuộc tính thì không gán).
Hạn chế: so khớp theo TỪ nguyên vẹn sau norm() (không theo gốc từ): 'citrate' không thỏa mẫu 'citrat'; mẫu viết bằng 're:' được lấy từ theo ký tự chữ-số của biểu thức."""
import csv
import re
import unicodedata
from pathlib import Path

from loai_hang import norm
import loai_hang as L


def _rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def words(text):
    """Các từ (NFC, chữ thường, có dấu) của một chuỗi. Số dính đơn vị đo ('10 ml' -> '10ml') ghép lại như norm() để khớp mẫu '10ml'."""
    t = unicodedata.normalize("NFC", text or "").lower()
    t = re.sub(r"(?<=\d)\s+(?=" + L._UNITS + ")", "", t)
    return re.findall(r"[^\W_]+", t)


def norm_tokens(text):
    """Các từ không dấu (norm) của một chuỗi; cú pháp mẫu ('|', ';', 're:', 'acc:') chỉ là dấu cách."""
    return set(re.findall(r"[a-z0-9]+", norm(re.sub(r"\b(?:re|acc):", " ", text or ""))))


def template_words(template):
    """Từ cố định của mẫu tên (bỏ chỗ {trục})."""
    return words(re.sub(r"\{[^}]*\}", " ", template or ""))


def check_config(cfg_dir):
    """Trả list vi phạm: dict(ma_ho, vi_tri ('(họ)' hoặc 'trục.giá_trị'), ten, token, mau_lien_quan). Rỗng = mọi từ tên hứa đều được luật đòi."""
    cfg = Path(cfg_dir)
    rules = {r["ma_ho"]: r for r in _rows(cfg / "loai_hang_rules.csv")}
    truc = _rows(cfg / "loai_hang_truc.csv")
    heads, groups = {}, {}
    for r in _rows(cfg / "loai_hang_dau_danh_tu.csv"):
        if (r.get("cho_phep") or "").strip() == "1":
            heads.setdefault(r["ma_ho"], set()).update(norm_tokens(r["dau_danh_tu"]))
    for r in _rows(cfg / "loai_hang_nhom_dau_danh_tu.csv"):
        groups.setdefault(r["nhom"], set()).update(norm_tokens(r["dau_danh_tu"]))
    common = {unicodedata.normalize("NFC", r["tu"]).lower() for r in _rows(cfg / "loai_hang_tu_chung.csv")}
    out = []
    for ma_ho, fam in rules.items():
        required = norm_tokens(fam["tu_bat_buoc"]) | heads.get(ma_ho, set())
        for g in (fam.get("nhom_dau_danh_tu") or "").split(";"):
            required |= groups.get(g.strip(), set())
        axes = [r for r in truc if r["ma_ho"] == ma_ho]
        all_patterns = set().union(*[norm_tokens(r["mau_nhan_dien"]) for r in axes]) if axes else set()
        family_words = template_words(fam.get("mau_ten")) if (fam.get("mau_ten") or "").strip() else words(fam["ten_ho"])
        for w in family_words:
            if w not in common and norm(w) not in required | all_patterns:
                out.append({"ma_ho": ma_ho, "vi_tri": "(họ)", "ten": fam.get("mau_ten") or fam["ten_ho"], "token": w, "mau_lien_quan": fam["tu_bat_buoc"]})
        hidden = {(r["ma_truc"], r["ma_gia_tri"]) for r in axes if (r.get("an_khi_mac_dinh") or "0").strip() == "1"}
        values = {}
        for r in axes:
            v = values.setdefault((r["ma_truc"], r["ma_gia_tri"]), {"ten": r["ten_gia_tri"], "mau": set(), "mau_goc": []})
            v["mau"] |= norm_tokens(r["mau_nhan_dien"])
            v["mau_goc"].append(r["mau_nhan_dien"])
        for (truc_code, value_code), v in values.items():
            if (truc_code, value_code) in hidden:
                continue
            for w in words(v["ten"]):
                if w not in common and norm(w) not in required | v["mau"]:
                    out.append({"ma_ho": ma_ho, "vi_tri": f"{truc_code}.{value_code}", "ten": v["ten"], "token": w, "mau_lien_quan": " || ".join(v["mau_goc"])})
    return out
