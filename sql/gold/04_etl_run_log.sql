-- Nhật ký các lượt chạy pipeline (src/run_pipeline.py), thiết kế docs/gold_design.md mục "Vận hành định kỳ", bước 4.
-- Đặt trong schema `etl` RIÊNG, không nằm trong `gold`: schema gold bị thay mỗi lượt (đổi tên gold_staging), mà nhật ký phải giữ cả lượt lỗi.
-- run_pipeline.py chạy file này (idempotent) rồi INSERT một dòng lúc bắt đầu (status = running) và UPDATE lúc kết thúc;
-- dòng còn `running` mà không có tiến trình nào chạy = lượt bị ngắt đột ngột.
-- Mỗi câu lệnh kết thúc bằng ";" ở cuối dòng; không đặt ";" trong chuỗi hay chú thích cuối dòng.
-- status: running | success | failed. failed_step: crawl | silver | gold (NULL khi success).
-- crawl_rows: tổng dòng trong checkpoint sau bước crawl. silver_rows: total_parquet_rows của lượt Silver. gold_fact_rows: số dòng fact sau khi đổi tên sang gold.
-- latest_data_date: ngày dữ liệu mới nhất đã kéo về (cuối khoảng phủ của chunk muộn nhất trong checkpoint).
-- Số dòng của bước không chạy (--skip-crawl, --only) hoặc chạy lỗi là NULL.
CREATE SCHEMA IF NOT EXISTS etl;

CREATE TABLE IF NOT EXISTS etl.etl_run_log (
  run_id text PRIMARY KEY,
  started_at timestamptz NOT NULL,
  finished_at timestamptz,
  status text NOT NULL CHECK (status IN ('running', 'success', 'failed')),
  failed_step text,
  crawl_rows bigint,
  silver_rows bigint,
  gold_fact_rows bigint,
  latest_data_date date
);
