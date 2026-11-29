"""Bỏ NHÃN DANH SÁCH ở đầu tên hàng ("Phần 317:", "12.", "2.13 -", "(30)", "- ", "• 02 ") để lấy đúng tên sản phẩm.

Một hàm dùng chung: tên hiển thị (display_names.clean_product_name) và bộ máy loại hàng (loai_hang.Catalog.classify) cùng gọi `strip_list_label`,
nên danh từ đầu của tên (loai_hang.head_noun) không bao giờ là số thứ tự hay nhãn phần/lô.
Chỉ bỏ khi nhãn có dấu phân cách rõ (":", ".", ")", "-") và sau nhãn còn chữ; "5 ml ống", "3M Tegaderm", "12 - 14 Fr" giữ nguyên.
"""
import re

_BULLET = r"[\-–—•*+·▪●○]"
_SECTION = r"(?:phần|phan|mục|muc|lô|lo|stt|nhóm|nhom|gói thầu|goi thau|hạng mục|hang muc|dòng|dong|tt)"
_NEXT = r"(?=[^\W\d_])"                                      # sau nhãn phải còn chữ cái (không phải số: giữ "12 - 14 Fr")

_RULES = [
    re.compile(rf"^\s*{_SECTION}\s*\d{{1,4}}(?:[.\-/]\d{{1,4}})*\s*[:.\-–—)]\s*", re.I),   # "Phần 317:", "Lô 12 -", "STT 5."
    re.compile(r"^\s*\(\s*\d{1,4}\s*\)\s*"),                                              # "(30)"
    re.compile(rf"^\s*\d{{1,4}}(?:\.\d{{1,4}})*\s*[.)]\s+{_NEXT}"),                      # "12. ", "2.13. ", "3) "
    re.compile(rf"^\s*\d{{1,4}}(?:\.\d{{1,4}})*\s+{_BULLET}\s+{_NEXT}"),                 # "2.13 - "
    re.compile(rf"^\s*{_BULLET}+\s+"),                                                    # gạch đầu dòng, dấu chấm tròn
]

def strip_list_label(text):
    """Bỏ nhãn danh sách ở ĐẦU tên (lặp tối đa 4 lần cho trường hợp xếp chồng: '- (3) Tên', 'Phần 2: 1. Tên'); phần còn lại giữ nguyên."""
    if not text:
        return text
    t = text
    for _ in range(4):
        before = t
        for rx in _RULES:
            m = rx.match(t)
            if m and m.end() < len(t):
                t = t[m.end():]
                break
        if t == before:
            break
    return t
