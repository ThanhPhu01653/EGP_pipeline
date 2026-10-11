"""Đặt trong src/. Chia theo publicDate, giữ mọi phiên bản theo id.
Payload giữ khóa greaterThan/lessThan của crawler cũ. Cần kiểm tra với UI
rằng cận thời gian được hiểu là so sánh nghiêm ngặt, độ chính xác mili giây.
Không áp giới hạn 10.000 của API equipment cho API hợp đồng.
"""
import calendar
import copy
import json
import logging
import math
import ssl
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

PROJECT_DIR = Path(__file__).resolve().parent.parent
REQUEST_DELAY = 1
TIMEOUT = (10, 60)
LOG_DIR = PROJECT_DIR / "logs"
logger = logging.getLogger(__name__)


def setup_logging():
    """Một file log cho mỗi lần chạy; đồng thời hiển thị trên terminal."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    run_time = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    log_path = LOG_DIR / f"{Path(__file__).stem}_{run_time}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler()
        ],
        force=True
    )
    return log_path


def today_vn():
    return datetime.now(timezone(timedelta(hours=7))).date()


class EGPAdapter(HTTPAdapter):
    def init_poolmanager(self, connections, maxsize, block=False, **kwargs):
        context = ssl.create_default_context()
        context.set_ciphers("DEFAULT:@SECLEVEL=1")
        kwargs["ssl_context"] = context
        return super().init_poolmanager(connections, maxsize, block=block, **kwargs)


def create_session():
    retry = Retry(total=3, backoff_factor=2,
                  status_forcelist=[429, 500, 502, 503, 504],
                  allowed_methods=["GET", "POST"], respect_retry_after_header=True)
    session = requests.Session()
    session.mount("https://", EGPAdapter(max_retries=retry))
    session.headers.update({"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    return session


def load_checkpoint(path):
    if not path.exists():
        return {"completed": {}}
    try:
        with path.open(encoding="utf-8-sig") as file:
            checkpoint = json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Checkpoint rỗng/hỏng: {path}; không tự xóa tiến độ") from exc
    if not isinstance(checkpoint, dict) or not isinstance(checkpoint.get("completed"), dict):
        raise ValueError(f"Checkpoint sai cấu trúc: {path}")
    return checkpoint


def save_checkpoint(path, checkpoint):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as file:
        json.dump(checkpoint, file, ensure_ascii=False, indent=2)
    temp.replace(path)


def get_row(data):
    return data["content"]


def get_total(data):
    return data["totalElements"]


def data_validation(data):
    if not isinstance(data, dict) or not isinstance(data.get("content"), list):
        raise ValueError("Response thiếu content dạng list")
    for field in ("totalElements", "totalPages"):
        if type(data.get(field)) is not int or data[field] < 0:
            raise ValueError(f"{field} không hợp lệ")
    if data["totalElements"] and not data["totalPages"]:
        raise ValueError("Có dữ liệu nhưng totalPages = 0")
    return data


def append_jsonl(path, rows):
    with path.open("a", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def crawl_pages(session, payload, path, first_page, start_date=None, end_date=None):
    """Dùng totalPages của server; không dùng currentPage để tăng trang."""
    expected = (get_total(first_page), first_page["totalPages"])
    if "pageSize" in first_page and first_page["pageSize"] != PAGE_SIZE:
        raise ValueError(f"Server pageSize={first_page['pageSize']}; chỉnh PAGE_SIZE trước khi chạy lại")
    if expected[0] and expected[1] != math.ceil(expected[0] / PAGE_SIZE):
        raise ValueError("Metadata phân trang không khớp PAGE_SIZE; cần kiểm tra response")
    seen = set()
    written = 0
    for number in range(max(1, expected[1])):
        data = first_page if number == 0 else request_page(
            session, payload, number, start_date, end_date)
        if (get_total(data), data["totalPages"]) != expected:
            raise ValueError("Tổng dữ liệu thay đổi giữa các trang; chạy lại khoảng này")
        rows = get_row(data)
        if len(rows) != min(PAGE_SIZE, expected[0] - written):
            raise ValueError(f"Số dòng page {number} không đúng dự kiến")
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("Bản ghi không phải dict")
            identity = row.get(ID_FIELD)
            if not isinstance(identity, str) or not identity.strip():
                raise ValueError(f"Bản ghi thiếu {ID_FIELD}")
            if identity in seen:
                raise ValueError(f"Trùng {ID_FIELD}: {identity}; không xác nhận hoàn thành")
            seen.add(identity)
        append_jsonl(path, rows)
        written += len(rows)
        logger.info(f"Done page {number}: {written}/{expected[0]}")
    if written != expected[0]:
        raise ValueError(f"Số dòng không khớp: {written}/{expected[0]}")
    return written


def main():
    log_path = setup_logging()
    logger.info(f"Bắt đầu {Path(__file__).name} | Log: {log_path}")
    try:
        with create_session() as session:
            total = run(session)
        logger.info(f"Crawl hoàn thành. Tổng số dòng đã có: {total}")
    except (requests.exceptions.RequestException, OSError, ValueError, TypeError):
        # Chỉ ghi traceback ở đây để tránh lặp lại cùng lỗi.
        logger.error("Crawl thất bại; kiểm tra traceback và checkpoint trước khi chạy lại", exc_info=True)
        raise SystemExit(1)


CONTRACTS_URL = "https://muasamcong.mpi.gov.vn/o/egp-portal-database/services/result-perform-contract/search-view-po"
PAGE_SIZE = 1000
ID_FIELD = "id"
CRAWL_START = "2023-01-01"  # Chỉnh phạm vi cần lấy
CRAWL_END = (today_vn() - timedelta(days=1)).isoformat()
LOOKBACK_CHUNK = 2  # Tổng số chunk cuối bắt buộc lấy lại, gồm chunk cuối
BRONZE_DIR = PROJECT_DIR / "data" / "bronze" / "contracts"
CHECKPOINT_PATH = PROJECT_DIR / "config" / "contracts_checkpoint.json"

def make_payload():
    return {
        "contractorName": {"contains": None},
        "contractNo": {"contains": None},
        "contractCode": {"contains": None},
        "bidName": {"contains": None},
        "taxCode": {"contains": None},
        "investorName": {"contains": None},
        "publicDate": {"greaterThan": None, "lessThan": None},
        "contractSignDate": {"greaterThan": None, "lessThan": None},
        "pageSize": PAGE_SIZE,
        "pageNumber": 0,
    }


def edit_payload(payload, page_number, start_date, end_date):
    new_payload = copy.deepcopy(payload)
    new_payload["pageNumber"] = page_number
    # Với greaterThan/lessThan nghiêm ngặt: bao phủ đủ ngày ở độ chính xác ms.
    start = datetime.combine(date.fromisoformat(start_date), datetime.min.time())
    stop = datetime.combine(date.fromisoformat(end_date) + timedelta(days=1), datetime.min.time())
    new_payload["publicDate"] = {
        "greaterThan": (start - timedelta(milliseconds=1)).isoformat(timespec="milliseconds"),
        "lessThan": stop.isoformat(timespec="milliseconds")
    }
    return new_payload


def request_page(session, payload, page_number, start_date, end_date):
    time.sleep(REQUEST_DELAY)
    body = edit_payload(payload, page_number, start_date, end_date)
    with session.post(CONTRACTS_URL, json=body, timeout=TIMEOUT) as response:
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "")
        if "json" not in content_type.lower():
            raise ValueError(f"Response không phải JSON: {content_type}")
        data = response.json()
    if not isinstance(data, dict):
        raise ValueError("Response không phải dict")
    return data_validation(data.get("page"))


def date_partition(start_date, end_date):
    start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    if start > end:
        raise ValueError("Ngày bắt đầu lớn hơn ngày kết thúc")
    current = start.replace(day=min((start.day - 1) // 8, 3) * 8 + 1)
    while current <= end:
        last_day = calendar.monthrange(current.year, current.month)[1]
        stop = current.replace(day=last_day if current.day == 25 else current.day + 7)
        yield current.isoformat(), stop.isoformat()
        current = stop + timedelta(days=1)


def crawl_chunk(session, payload, start_date, end_date):
    if type(LOOKBACK_CHUNK) is not int or LOOKBACK_CHUNK < 0:
        raise ValueError("LOOKBACK_CHUNK phải là số nguyên không âm")
    cutoff = date.fromisoformat(end_date)
    if cutoff >= today_vn():
        raise ValueError("CRAWL_END phải tối đa là hôm qua")
    chunks = list(date_partition(start_date, end_date))
    checkpoint = load_checkpoint(CHECKPOINT_PATH)
    logger.info(f"From {chunks[0][0]} to {end_date} | Total chunks: {len(chunks)}")
    total_available = 0
    for index, (ldate, rdate) in enumerate(chunks):
        query_end = min(date.fromisoformat(rdate), cutoff).isoformat()
        key = f"{ldate}_{rdate}"
        path = BRONZE_DIR / f"year_{ldate[:4]}" / f"month_{int(ldate[5:7])}" / f"contracts_{key}.jsonl"
        first_page = request_page(session, payload, 0, ldate, query_end)
        expected = get_total(first_page)
        saved = checkpoint["completed"].get(key)
        force_refresh = index >= len(chunks) - LOOKBACK_CHUNK
        logger.info(f"Chunk {key} | Coverage: {ldate} -> {query_end} | Rows: {expected}")
        if saved and saved.get("rows") != expected:
            logger.warning(f"Chunk {key}: số dòng thay đổi {saved.get('rows')} -> {expected}; crawl lại")
        if (saved and path.is_file() and not force_refresh
                and saved.get("closed") is True
                and saved.get("coverage", {}).get("end") == query_end
                and saved.get("rows") == expected
                and saved.get("path") == str(path)):
            logger.info(f"Skipping: {key}")
            total_available += expected
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_text("", encoding="utf-8")
        logger.info(f"Crawling: {ldate} -> {query_end}, lookback={force_refresh}")
        written = crawl_pages(session, payload, temp, first_page, ldate, query_end)
        temp.replace(path)
        checkpoint["completed"][key] = {
            "path": str(path), "rows": written,
            "coverage": {"start": ldate, "end": query_end},
            "closed": query_end == rdate,
            "fetched_at": datetime.now(timezone.utc).isoformat()
        }
        save_checkpoint(CHECKPOINT_PATH, checkpoint)
        logger.info(f"Hoàn thành chunk {key}: {written} dòng -> {path}")
        total_available += written
    return total_available


def run(session):
    return crawl_chunk(session, make_payload(), CRAWL_START, CRAWL_END)


if __name__ == "__main__":
    main()
