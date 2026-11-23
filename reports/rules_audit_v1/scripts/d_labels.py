"""Nhãn đầu giá trị hãng (identity.strip_manufacturer_labels): số giá trị/dòng bị bỏ nhãn hoặc bị lấy phần trước 'chủ sở hữu'. Ghi D_labels.json."""
import json
from collections import Counter
from audit_common import *
from equipment_normalization import identity
con = connect()
identity.load_rules()
c = Counter(); v = Counter()
for m, n in con.execute("select manufacturer, count(*) from s where manufacturer is not null group by 1").fetchall():
    _, steps = identity.strip_manufacturer_labels(identity._clean_text(m))
    key = "+".join(steps) or "khong"
    c[key] += n; v[key] += 1
json.dump({"dong": dict(c), "gia_tri": dict(v)}, open(OUT / "D_labels.json", "w"), ensure_ascii=False, indent=1)
print(dict(c), dict(v))
