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
REQUEST_DELAY = 2
TIMEOUT = (10, 60)
LOG_DIR = PROJECT_DIR / "logs"
logger = logging.getLogger(__name__)


class GatewayTimeoutError(requests.exceptions.HTTPError):
    """Gateway timeout response that can trigger a smaller date range."""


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
    retry = Retry(total=3, connect=0, read=0, status=3, backoff_factor=2,
                  status_forcelist=[429, 500, 502, 503],
                  allowed_methods=["GET", "POST"], respect_retry_after_header=True)
    session = requests.Session()
    session.mount("https://", EGPAdapter(max_retries=retry))
    session.headers.update({"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    return session


def load_checkpoint(path):
    temp = path.with_suffix(path.suffix + ".tmp")
    candidates = [candidate for candidate in (temp, path) if candidate.exists()]
    if not candidates:
        return {"completed": {}}
    for candidate in candidates:
        try:
            with candidate.open(encoding="utf-8-sig") as file:
                checkpoint = json.load(file)
        except json.JSONDecodeError:
            if candidate == temp and path.exists():
                continue
            raise ValueError(f"Checkpoint rỗng/hỏng: {candidate}; không tự xóa tiến độ")
        if not isinstance(checkpoint, dict) or not isinstance(checkpoint.get("completed"), dict):
            raise ValueError(f"Checkpoint sai cấu trúc: {candidate}")
        return checkpoint
    raise ValueError(f"Không đọc được checkpoint: {path}")


def save_checkpoint(path, checkpoint):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as file:
        json.dump(checkpoint, file, ensure_ascii=False, indent=2)
    for delay in (0, 0.2, 0.5, 1):
        if delay:
            time.sleep(delay)
        try:
            temp.replace(path)
            return
        except PermissionError:
            continue
    logger.warning(f"Checkpoint chính đang bị khóa; tiến độ mới được giữ tại {temp}")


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
            raise ValueError(
                f"Metadata thay đổi ở page {number}: "
                f"đầu={expected}, hiện tại={(get_total(data), data['totalPages'])}"
            )
        rows = get_row(data)
        expected_rows = min(PAGE_SIZE, expected[0] - written)
        if len(rows) != expected_rows:
            raise ValueError(
                f"Page {number} có {len(rows)} dòng, dự kiến {expected_rows}"
            )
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


def count_jsonl_rows(path):
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as file:
        return sum(1 for _ in file)


def truncate_jsonl(path, row_count):
    if not path.exists():
        if row_count == 0:
            return
        raise ValueError("Không tìm thấy file JSONL cần rollback")
    with path.open("r", encoding="utf-8") as file:
        lines = file.readlines()
    if len(lines) < row_count:
        raise ValueError("File JSONL ngắn hơn số dòng cần giữ; không thể rollback an toàn")
    with path.open("w", encoding="utf-8") as file:
        file.writelines(lines[:row_count])


def crawl_split_range(session, payload, path, start_date, end_date, timeout_error):
    starting_rows = count_jsonl_rows(path)
    start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    if start == end:
        raise timeout_error
    midpoint = start + (end - start) // 2
    left_end = midpoint.isoformat()
    right_start = (midpoint + timedelta(days=1)).isoformat()
    logger.warning(
        f"Timeout hai lần ở {start_date} -> {end_date}; "
        f"chia thành {start_date} -> {left_end} và {right_start} -> {end_date}"
    )
    try:
        left_rows = crawl_interval(session, payload, path, start_date, left_end)
        right_rows = crawl_interval(session, payload, path, right_start, end_date)
        return left_rows + right_rows
    except Exception:
        truncate_jsonl(path, starting_rows)
        raise


def crawl_interval(session, payload, path, start_date, end_date, first_page=None):
    starting_rows = count_jsonl_rows(path)
    try:
        if first_page is None:
            first_page = request_page(session, payload, 0, start_date, end_date)
        return crawl_pages(
            session, payload, path, first_page, start_date, end_date
        )
    except (GatewayTimeoutError, requests.exceptions.Timeout) as exc:
        truncate_jsonl(path, starting_rows)
        return crawl_split_range(
            session, payload, path, start_date, end_date, exc
        )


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


CONTRACTS_URL = "https://muasamcong.mof.gov.vn/o/egp-portal-database/services/result-perform-contract/search-view-po"
PAGE_SIZE = 100
ID_FIELD = "id"
CRAWL_START = "2024-01-01"  # Chỉnh phạm vi cần lấy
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
    body = edit_payload(payload, page_number, start_date, end_date)
    gateway_retries = 1
    for attempt in range(gateway_retries + 1):
        time.sleep(REQUEST_DELAY)
        try:
            response_context = session.post(
                CONTRACTS_URL, json=body, timeout=TIMEOUT
            )
        except requests.exceptions.Timeout:
            if attempt < gateway_retries:
                logger.warning(
                    f"Request timeout ở page {page_number}; "
                    f"lần thử {attempt + 1}/{gateway_retries + 1}"
                )
                time.sleep(2 ** attempt)
                continue
            raise
        with response_context as response:
            response_text = response.text
            is_gateway_timeout = (
                response.status_code == 504
                or (response.status_code == 400
                    and "504 gateway time-out" in response_text.lower())
            )
            if is_gateway_timeout and attempt < gateway_retries:
                logger.warning(
                    f"Gateway timeout ở page {page_number}; "
                    f"lần thử {attempt + 1}/{gateway_retries + 1}"
                )
                time.sleep(2 ** attempt)
                continue
            if is_gateway_timeout:
                raise GatewayTimeoutError(
                    f"Gateway timeout sau {gateway_retries + 1} lần thử ở page {page_number}; "
                    f"response body: {response_text[:500]}",
                    response=response
                )
            else:
                try:
                    response.raise_for_status()
                except requests.exceptions.HTTPError as exc:
                    raise requests.exceptions.HTTPError(
                        f"{exc}; response body: {response_text[:500]}",
                        response=response
                    ) from exc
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
    current = start
    while current <= end:
        month_end = calendar.monthrange(current.year, current.month)[1]
        stop_day = next(day for day in (8, 15, 23, month_end) if current.day <= day)
        stop = min(date(current.year, current.month, stop_day), end)
        yield current.isoformat(), stop.isoformat()
        current = stop + timedelta(days=1)


def date_partition_half_months(start_date, end_date):
    start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    if start > end:
        raise ValueError("Ngày bắt đầu lớn hơn ngày kết thúc")
    current = start
    while current <= end:
        month_end = calendar.monthrange(current.year, current.month)[1]
        half_month_end = 15 if current.day <= 15 else month_end
        stop = min(date(current.year, current.month, half_month_end), end)
        yield current.isoformat(), stop.isoformat()
        current = stop + timedelta(days=1)


def contract_chunk_path(start_date, end_date):
    key = f"{start_date}_{end_date}"
    return (
        BRONZE_DIR / f"year_{start_date[:4]}"
        / f"month_{int(start_date[5:7])}"
        / f"contracts_{key}.jsonl"
    )


def crawl_chunk(session, payload, start_date, end_date):
    if type(LOOKBACK_CHUNK) is not int or LOOKBACK_CHUNK < 0:
        raise ValueError("LOOKBACK_CHUNK phải là số nguyên không âm")
    cutoff = date.fromisoformat(end_date)
    if cutoff >= today_vn():
        raise ValueError("CRAWL_END phải tối đa là hôm qua")
    checkpoint = load_checkpoint(CHECKPOINT_PATH)
    chunks = []
    for half_start, half_end in date_partition_half_months(start_date, end_date):
        half_key = f"{half_start}_{half_end}"
        half_path = contract_chunk_path(half_start, half_end)
        half_saved = checkpoint["completed"].get(half_key)
        half_is_complete = (
            half_saved
            and half_path.is_file()
            and half_saved.get("closed") is True
            and half_saved.get("coverage", {}).get("end") == half_end
            and half_saved.get("path") == str(half_path)
        )
        if half_is_complete:
            chunks.append((half_start, half_end))
        else:
            chunks.extend(date_partition(half_start, half_end))
    logger.info(f"From {chunks[0][0]} to {end_date} | Total chunks: {len(chunks)}")
    total_available = 0
    for index, (ldate, rdate) in enumerate(chunks):
        query_end = min(date.fromisoformat(rdate), cutoff).isoformat()
        key = f"{ldate}_{rdate}"
        path = contract_chunk_path(ldate, rdate)
        initial_timeout = None
        try:
            first_page = request_page(session, payload, 0, ldate, query_end)
            expected = get_total(first_page)
        except (GatewayTimeoutError, requests.exceptions.Timeout) as exc:
            first_page = None
            expected = None
            initial_timeout = exc
        saved = checkpoint["completed"].get(key)
        force_refresh = index >= len(chunks) - LOOKBACK_CHUNK
        logger.info(
            f"Chunk {key} | Coverage: {ldate} -> {query_end} | Rows: "
            f"{expected if expected is not None else 'unknown; splitting after timeout'}"
        )
        if saved and expected is not None and saved.get("rows") != expected:
            logger.warning(f"Chunk {key}: số dòng thay đổi {saved.get('rows')} -> {expected}; crawl lại")
        if (saved and expected is not None and path.is_file() and not force_refresh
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
        if first_page is None:
            written = crawl_split_range(
                session, payload, temp, ldate, query_end, initial_timeout
            )
        else:
            written = crawl_interval(
                session, payload, temp, ldate, query_end, first_page
            )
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
