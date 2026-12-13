-- Gold: lược đồ sao trong schema gold_staging (thiết kế: docs/gold_design.md).
-- src/gold_load.py chạy phần TRƯỚC dòng "@after_load" để dựng bảng, nạp dữ liệu, rồi chạy phần SAU (chỉ mục).
-- Chỉ khi đối chiếu đạt, gold_load.py mới đổi tên gold_staging thành gold (xóa gold cũ) trong một giao dịch.
-- Mỗi câu lệnh kết thúc bằng ";" ở cuối dòng; không đặt ";" trong chuỗi hay chú thích cuối dòng.
-- Mọi bảng chiều có dòng khóa -1 "Không xác định" (do gold_load.py chèn) để fact không có khóa ngoại trống.

DROP SCHEMA IF EXISTS gold_staging CASCADE;
CREATE SCHEMA gold_staging;

-- Chiều thời gian: ngày đăng kết quả (published_date); date_key dạng yyyymmdd, lịch liên tục từ ngày nhỏ nhất đến lớn nhất.
CREATE TABLE gold_staging.dim_thoi_gian (
    date_key   integer PRIMARY KEY,
    ngay       date,
    thang      smallint,
    quy        smallint,
    nam        smallint,
    nam_thang  text
);

-- Đơn vị mua: khóa tự nhiên maCdt (buyer_code); tên = cách ghi gốc phổ biến nhất.
CREATE TABLE gold_staging.dim_don_vi_mua (
    buyer_key   integer PRIMARY KEY,
    ma_cdt      text UNIQUE,
    ten_don_vi  text NOT NULL
);

-- Hãng: khóa tự nhiên manufacturer_key (chỉ trạng thái accepted).
CREATE TABLE gold_staging.dim_hang (
    manufacturer_id   integer PRIMARY KEY,
    manufacturer_key  text UNIQUE,
    ten_hien_thi      text NOT NULL,
    so_cach_ghi_goc   integer,
    co_alias          boolean,
    ten_goc_pho_bien  text,
    la_nhieu_hang     boolean NOT NULL DEFAULT false,
    hang_tim_kiem     text
);
COMMENT ON COLUMN gold_staging.dim_hang.ten_hien_thi IS 'Tên hãng để hiển thị: bản ghi đè tay trong config/manufacturer_display_overrides.csv, nếu không có thì luật làm sạch tự động (src/display_names.py). Không đổi manufacturer_key';
COMMENT ON COLUMN gold_staging.dim_hang.ten_goc_pho_bien IS 'Cách ghi hãng gốc xuất hiện nhiều nhất (tên hiển thị cũ, giữ để đối chiếu)';
COMMENT ON COLUMN gold_staging.dim_hang.la_nhieu_hang IS 'Đúng khi từ 50% số dòng của manufacturer_key trở lên là ô nhiều hãng (danh sách đánh số 1. A 2. B; cờ Silver manufacturer_nhieu_hang). Tên hiển thị khi đó là Nhiều hãng: A, B. Biểu đồ giá theo hãng nên lọc la_nhieu_hang = sai';
COMMENT ON COLUMN gold_staging.dim_hang.hang_tim_kiem IS 'Cột cho ô tìm Hãng (task 06/12): chữ thường, gồm tên hiển thị, tên hiển thị cũ và các cách ghi gốc, thêm bản bỏ dấu, nối bằng " | "';

-- Nhóm hàng 2 cấp; ma_nhom_phu_luc = N01..N09 (khóa nhóm Phụ lục 01) khi cấp 2 là nhóm Phụ lục 01: nhom_cap_2 là tên hiển thị 'Nhóm 7: <tên>' (config/nhom_phu_luc_ten.csv), ten_nhom_day_du là tiêu đề đầy đủ trong 14/VBHN-BYT.
CREATE TABLE gold_staging.dim_nhom_hang (
    group_key        integer PRIMARY KEY,
    nhom_cap_1       text NOT NULL,
    nhom_cap_2       text NOT NULL,
    ma_nhom_phu_luc  text,
    ten_nhom_day_du  text,
    UNIQUE (nhom_cap_1, nhom_cap_2)
);

-- Xuất xứ: khóa tự nhiên origin_standard; dòng -1 cho xuất xứ chưa xác định được.
CREATE TABLE gold_staging.dim_xuat_xu (
    origin_key       integer PRIMARY KEY,
    origin_standard  text UNIQUE,
    ten_nuoc         text NOT NULL,
    trang_thai       text NOT NULL,
    nhom_nuoc_sx     text
);
COMMENT ON COLUMN gold_staging.dim_xuat_xu.nhom_nuoc_sx IS 'Nhóm nước sản xuất (tham khảo): Việt Nam, Trung Quốc, G7, EU ngoài G7, Khác; dòng không có nước = Chưa xác định (không phải vùng). Không phải phân nhóm theo Thông tư 57/2025. Nguồn: config/origin_regions.csv';

-- Nhà thầu trúng: khóa tự nhiên winningCode; tên = cách ghi gốc phổ biến nhất.
CREATE TABLE gold_staging.dim_nha_thau (
    contractor_key  integer PRIMARY KEY,
    ma_nha_thau     text UNIQUE,
    ten_nha_thau    text NOT NULL
);

-- Tỉnh theo 34 tỉnh sau sáp nhập 2025 + 2 dòng đặc biệt (Toàn quốc, Ngoài lãnh thổ Việt Nam) + dòng -1.
CREATE TABLE gold_staging.dim_tinh (
    province_key  integer PRIMARY KEY,
    ma_tinh       text UNIQUE,
    ten_tinh      text NOT NULL,
    loai          text
);

-- Loại hàng (tên chung, không hãng, để tra giá như bệnh viện xin báo giá): họ hàng + trục thuộc tính (config/loai_hang_*.csv, src/loai_hang.py).
-- loai_hang_key = -1 cho sản phẩm không gán. it_du_lieu = dưới 10 dòng sạch trong 24 tháng tính từ ngày mốc dữ liệu (cập nhật ở sql/gold/03_loai_hang.sql).
CREATE TABLE gold_staging.dim_loai_hang (
    loai_hang_key   integer PRIMARY KEY,
    ma_loai_hang    text UNIQUE,
    ten_loai_hang   text NOT NULL,
    nhom_hang       text,
    it_du_lieu      boolean NOT NULL DEFAULT true
);

-- Sản phẩm: chỉ dòng identified; khóa tự nhiên comparison_key. base_key rỗng (NULL) khi không quy đổi được đơn vị gốc (D7).
CREATE TABLE gold_staging.dim_san_pham (
    product_key       integer PRIMARY KEY,
    comparison_key    text UNIQUE,
    manufacturer_key  text,
    ten_hang          text,
    model_loose       text,
    unit_compare      text,
    base_unit         text,
    base_key          text,
    ten_thiet_bi      text,
    model_goc         text,
    is_generic_model  boolean,
    ten_hien_thi      text,
    loai_hang_key     integer NOT NULL REFERENCES gold_staging.dim_loai_hang (loai_hang_key),
    ma_loai_hang      text,
    ti_le_model_nhieu_ma double precision,
    model_hien_thi    text,
    model_tim_kiem    text,
    ten_tim_kiem_gold text
);
COMMENT ON COLUMN gold_staging.dim_san_pham.ten_hien_thi IS 'Tên hàng hóa để hiển thị: tên làm sạch (nối dòng ngắn, bỏ gạch đầu dòng, số thứ tự, mã catalogue trùng model, nhãn đầu tên theo config/display_labels.csv, nháy lẻ), đếm không phân biệt hoa thường, lấy biến thể gốc phổ biến nhất, cắt ở ranh giới từ khi dài hơn 100 ký tự. KHÔNG dùng để phân loại (loại hàng khớp trên tên của luật cũ)';
COMMENT ON COLUMN gold_staging.dim_san_pham.model_hien_thi IS 'Model để hiển thị (task 06/12): bỏ nhãn và ký tự đầu dòng, nối dòng; ô nhiều mã (cờ model_nhieu_ma) hiện mã đầu + (+n mã); mô tả hoặc dài hơn 40 ký tự thì cắt ở ranh giới từ. model_goc giữ nguyên để hiện ở tooltip';
COMMENT ON COLUMN gold_staging.dim_san_pham.model_tim_kiem IS 'Cột cho ô tìm Model: chữ thường, gồm model hiển thị, chuỗi gốc và mọi mã đã tách (identity_fixes.split_model_codes), thêm bản bỏ dấu, nối bằng " | "';
COMMENT ON COLUMN gold_staging.dim_san_pham.ten_tim_kiem_gold IS 'Cột cho ô tìm Tên: chữ thường, gồm tên hiển thị mới, tên hiển thị cũ và các cách ghi tên gốc, thêm bản bỏ dấu, nối bằng " | ". Đặt tên khác ten_tim_kiem (cột bản sao của Power BI)';
COMMENT ON COLUMN gold_staging.dim_san_pham.loai_hang_key IS 'Loại hàng (tối đa một); -1 = không gán. ma_loai_hang là mã chữ tương ứng, NULL khi -1';
COMMENT ON COLUMN gold_staging.dim_san_pham.ti_le_model_nhieu_ma IS 'Tỷ lệ dòng Silver của sản phẩm có model_nhieu_ma (model chứa nhiều mã); dùng cho du_dieu_kien_so_gia';

-- Fact: một dòng = một dòng Silver (source_id).
-- price_flag: NULL khi vừa nạp; Tầng 3 (sql/gold/02_tang3.sql) gắn một trong none, price_outlier, suspected_total, no_group, not_evaluated.
CREATE TABLE gold_staging.fact_trung_thau (
    fact_id           bigint GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    source_id         text NOT NULL UNIQUE,
    date_key          integer NOT NULL REFERENCES gold_staging.dim_thoi_gian (date_key),
    buyer_key         integer NOT NULL REFERENCES gold_staging.dim_don_vi_mua (buyer_key),
    product_key       integer NOT NULL REFERENCES gold_staging.dim_san_pham (product_key),
    manufacturer_id   integer NOT NULL REFERENCES gold_staging.dim_hang (manufacturer_id),
    group_key         integer NOT NULL REFERENCES gold_staging.dim_nhom_hang (group_key),
    origin_key        integer NOT NULL REFERENCES gold_staging.dim_xuat_xu (origin_key),
    contractor_key    integer NOT NULL REFERENCES gold_staging.dim_nha_thau (contractor_key),
    province_key      integer NOT NULL REFERENCES gold_staging.dim_tinh (province_key),
    nhieu_tinh        boolean NOT NULL,
    ma_tbmt           text,
    decision_date     date,
    so_luong          numeric(38,15),
    don_gia           numeric(38,15),
    gia_tri_uoc_tinh  numeric(38,15),
    base_unit         text,
    base_factor       bigint,
    gia_don_vi_goc    numeric(38,15),
    so_luong_goc      numeric(38,15),
    identity_tier     text NOT NULL CHECK (identity_tier IN ('identified', 'pending', 'unidentified')),
    price_flag        text CHECK (price_flag IN ('none', 'price_outlier', 'suspected_total', 'no_group', 'not_evaluated'))
);

-- @after_load
-- Chỉ mục trên các cột khóa ngoại của fact (tạo sau khi nạp để nạp nhanh hơn).
CREATE INDEX ix_fact_date_key ON gold_staging.fact_trung_thau (date_key);
CREATE INDEX ix_fact_buyer_key ON gold_staging.fact_trung_thau (buyer_key);
CREATE INDEX ix_fact_product_key ON gold_staging.fact_trung_thau (product_key);
CREATE INDEX ix_fact_manufacturer_id ON gold_staging.fact_trung_thau (manufacturer_id);
CREATE INDEX ix_fact_group_key ON gold_staging.fact_trung_thau (group_key);
CREATE INDEX ix_fact_origin_key ON gold_staging.fact_trung_thau (origin_key);
CREATE INDEX ix_fact_contractor_key ON gold_staging.fact_trung_thau (contractor_key);
CREATE INDEX ix_fact_province_key ON gold_staging.fact_trung_thau (province_key);
ANALYZE gold_staging.fact_trung_thau;
