import sqlite3
import json

# Chỉ đọc, không sửa dữ liệu.
conn = sqlite3.connect(
    "file:full2/analysis.sqlite?mode=ro",
    uri=True
)
conn.row_factory = sqlite3.Row

rows = conn.execute("""
    SELECT
        line_no, tender, decision_date,
        product, model, unit, qty,
        bid_price, reference_price,
        price_source, value_proxy
    FROM clean
    WHERE buyer_id = 'vn0302673548'
      AND supplier_id = 'vn0302408317'
    ORDER BY value_proxy DESC
""")

for row in rows:
    print(json.dumps(dict(row), ensure_ascii=False, indent=2))

conn.close()