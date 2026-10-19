import requests
import json
import ssl
import time
import math
import calendar
import logging
import copy

from datetime import date, timedelta, datetime, timezone
from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

url = "https://muasamcong.mof.gov.vn/o/egp-portal-winning-bid-data/services/smart/search_prc"
#url = "https://httpbin.org/status/404"

#constants
PAGE_SIZE = 2500 #Phải là ước của 10000
# CRAWL_START = "2026-10-02"

CRAWL_START = "2023-01-01"
CRAWL_END = (date.today() - timedelta(days=1)).isoformat()  # Use yesterday's date as the default end date
LOOKBACK_CHUNK = 2
PROJECT_DIR = Path(__file__).resolve().parent.parent
BRONZE_DIR = PROJECT_DIR / "data" / "bronze" / "equipments"
BRONZE_DIR.mkdir(parents= True, exist_ok= True)
PAYLOAD_PATH = PROJECT_DIR / "config" / "payload_template.json"
CHECKPOINT_PATH = PROJECT_DIR / "config" / "equipments_checkpoint.json"
LOG_DIR = PROJECT_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
MAX_RESULTS = 10000
CHUNK_RANGE = 8

run_time = datetime.now(timezone(timedelta(hours=7))).strftime("%Y%m%d_%H%M%S")
log_path = LOG_DIR / f"{Path(__file__).stem}_{run_time}.log"
logger = logging.getLogger(__name__)

#adapter riêng do muasamcong dùng dhkey nhỏ
class EGPAdapter(HTTPAdapter):
    def init_poolmanager(
        self,
        connections,
        maxsize,
        block=False,
        **kwargs
    ):
        context = ssl.create_default_context()

        # EGP dùng DH parameter quá nhỏ so với security level mặc định của OpenSSL mới
        context.set_ciphers("DEFAULT:@SECLEVEL=1")

        kwargs["ssl_context"] = context

        return super().init_poolmanager(
            connections,
            maxsize,
            block=block,
            **kwargs
        )

#phục vụ edit file payload
def edit_payload (payload, page_number, start_date, end_date):
    new_payload = copy.deepcopy(payload)
    new_payload[0]["pageNumber"] = page_number
    for filter_item in new_payload[0]["query"][0]["filters"]:
        if filter_item["fieldName"] == "ngay_dang_tai_kqlcnt":
            filter_item["from"] = start_date + "T00:00:00.000Z"
            filter_item["to"] = end_date + "T23:59:59.059Z"
    return new_payload

#tạo session
def create_session():
    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[
            429,
            500,
            502,
            503,
            504
        ],
        allowed_methods=[
            "GET",
            "POST"
        ]
    )
    adapter = EGPAdapter(
        max_retries=retry
    )
    session = requests.Session()
    session.mount(
        "https://",
        adapter
    )
    session.headers.update({
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json"
    })
    return session

#khởi tạo payload ban đầu
def make_payload():
    payload_path = PAYLOAD_PATH
    with payload_path.open(encoding="utf-8") as payload_file:
            payload = json.load(payload_file)
    payload[0]["pageSize"] = PAGE_SIZE
    return payload

#lấy dữ liệu từ muasamcong (arg gồm session, payload(bằng edit_payload), trang, ngày/tháng)
def request_page(session, payload, page_number, start_date, end_date):
    time.sleep(2)  # Optional: sleep to avoid overwhelming the server
    payload = edit_payload(payload, page_number, start_date, end_date)
    response = session.post(url, json=payload, timeout=(10, 30))
    if not response.ok:
        print("Method gửi thực tế:", response.request.method)
        print("URL nhận request:", response.url)
        print("HTTP status:", response.status_code)
        print("Allow:", response.headers.get("Allow"))
        print("Response body:", response.text[:2000])

        for previous in response.history:
            print(
                "Redirect:",
                previous.status_code,
                previous.request.method,
                previous.url,
                "->",
                previous.headers.get("Location"),
            )
    response.raise_for_status()
    content_type = response.headers.get("Content-Type","")
    if "json" not in content_type.lower():
        raise ValueError(f"Unexpected content type: {content_type}")
    data = response.json()
    data_validation(data)
    return data

#respond validation
def data_validation(data):
    if not isinstance(data, dict):
        raise ValueError("Response data is not a dict")

    if "page" not in data:
        raise ValueError("Missing 'page'")

    if not isinstance(data["page"], dict):
        raise ValueError("'page' is not a dict")

    if "content" not in data["page"]: 
        raise ValueError("Missing 'content'")

    if not isinstance(data["page"]["content"], list):
        raise ValueError("'content' is not a list")

    if ("agg" not in data or not isinstance(data["agg"], list) or len(data["agg"]) == 0):
        raise ValueError("Invalid 'agg'")
    
    buckets = data["agg"][0].get("buckets")
    if (not isinstance(buckets, list) or len(buckets) == 0):
        raise ValueError("Invalid 'buckets'")

#output các hàng content cần lấy từ file json trả về
def get_row(data):
    rows = data["page"]["content"]
    return rows

#tìm số lượng dữ liệu trả về (do muasamcong giới hạn trả về 10.000 kết quả)
def get_total(data):
    total = data["agg"][0]["buckets"][0]["docCount"]
    return total         

#crawl page recursive
def crawl_recursive(session, payload, start_date, end_date, path):
    data = request_page(session, payload, 0, start_date, end_date)
    total_row = get_total(data)
    written_row = 0
    if total_row == 0:
        append_jsonl(path, [])
        return 0
    elif 0 < total_row <= MAX_RESULTS:
        number_of_pages = math.ceil(total_row/PAGE_SIZE)
        logger.info(f"Crawl normal from {start_date} to {end_date}")
        logger.info(f"Normal case, total row <= 10k")
        logger.info(f"Total elem: {total_row} | Total pages: {number_of_pages}")
        for page in range (0, number_of_pages):
            data = request_page(session, payload, page, start_date, end_date)
            row = get_row(data)
            written_row = written_row + len(row)
            append_jsonl(path, row)
            logger.info(f"Done page {page}")
        logger.info(f"done normal case")
        return written_row
    elif total_row > MAX_RESULTS:
        #trong th 1 ngày hơn 10k record
        if  start_date == end_date:
                    raise ValueError(
                        f"Single day {start_date} "
                        f"contains {total_row} rows; "
                        "need another partition field.")
        mid_date = date.fromisoformat(start_date) + (date.fromisoformat(end_date) - date.fromisoformat(start_date)) // 2
        logger.info(f"Special case, row > 10k, split with mid date: {mid_date}")
        lsplit_date = mid_date.isoformat()
        rsplit_date = (mid_date + timedelta(days=1)).isoformat()
        #crawl left
        written_row = written_row + crawl_recursive(session, payload, start_date, lsplit_date, path)
        #crawl right
        written_row = written_row + crawl_recursive(session, payload, rsplit_date, end_date, path)
        logger.info(f"done extend >10k")
        return written_row
    else:
        raise ValueError("Something wrong with the recursive crawl")

def append_jsonl(path, page_rows):
    try:
        if not path.parent.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('a', encoding = "utf-8") as file:
            for row in page_rows:
                file.write(json.dumps(row, ensure_ascii= False) + "\n")
    except OSError as e:
        logger.error(f"Error writing to file: {e}", exc_info=True)
        raise
    except (TypeError, ValueError) as e:
        logger.error(f"Error serializing JSON: {e}", exc_info=True)
        raise

#partition date range into chunks of CHUNK_RANGE days, ensuring that each chunk does not cross month boundaries
def date_partition(start_date, end_date):
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    current_start = start
    if start > end:
        raise ValueError("Start date must be before or equal to end date")
    while current_start <= end:
        month_last_day = date(current_start.year, current_start.month, calendar.monthrange(current_start.year, current_start.month)[1])
        current_end = min(current_start + timedelta(days=CHUNK_RANGE - 1), end, month_last_day)
        yield current_start.isoformat(), current_end.isoformat()
        current_start = current_end + timedelta(days=1)

#crawl by chunk, divided using date_partition, and write to file
def crawl_chunk(session, payload, start_date, end_date):
    total_rows = get_total(request_page(session, payload, 0, start_date, CRAWL_END))
    total_written_rows = 0
    checkpoint = load_checkpoint(CHECKPOINT_PATH)
    cutoff = date.fromisoformat(CRAWL_END)
    logger.info(f"Total rows: {total_rows}")
    logger.info(f"From {start_date} to {CRAWL_END}")
    logger.info(f"Total days: {(date.fromisoformat(CRAWL_END) - date.fromisoformat(start_date)).days + 1}")
    chunks = list(date_partition(start_date, end_date))
    logger.info(f"Total chunks: {len(chunks)}")
    for index, (ldate, rdate) in enumerate(chunks):
        force_refresh = index >= len(chunks) - LOOKBACK_CHUNK
        query_end = min(date.fromisoformat(rdate), cutoff).isoformat()
        chunk_total_rows = get_total(request_page(session, payload, 0, ldate, query_end))
        logger.info(f"Chunk from {ldate} to {rdate} has {chunk_total_rows} rows")
        key = f"{ldate}_{rdate}"
        saved = checkpoint["completed"].get(key)
        writing_path = BRONZE_DIR/f"year_{date.fromisoformat(ldate).year}"/f"month_{date.fromisoformat(ldate).month}"/f"equipments_{ldate}_{rdate}.jsonl"
        if force_refresh:
            logger.info(f"Recrawling chunk for lookback: {ldate} -> {query_end}")
        if saved is not None and writing_path.exists() and saved.get("closed") == True and not force_refresh:
            if saved["rows"] == chunk_total_rows and saved.get("path") == str(writing_path):
                logger.info(f"Skipping already completed chunk: {ldate} to {rdate}")
                total_written_rows += saved["rows"]
                continue
            elif saved.get("path") != str(writing_path):
                raise ValueError(f"Checkpoint path ({saved.get('path')}) does not match expected path ({writing_path}) for chunk {ldate} to {rdate}.")
            elif saved["rows"] != chunk_total_rows:
                logger.warning(f"Checkpoint rows ({saved['rows']}) do not match actual rows ({chunk_total_rows}) for chunk {ldate} to {rdate}. Re-crawling.")
        logger.info(f"Crawling from {ldate} to {query_end}")
        temp_path = writing_path.with_suffix(writing_path.suffix + ".tmp")
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.unlink(missing_ok=True)  # Remove temp file if it exists
        written_rows = crawl_recursive(session, payload, ldate, query_end, temp_path)
        if written_rows != chunk_total_rows:
            raise ValueError(f"Written rows ({written_rows}) do not match expected rows ({chunk_total_rows}) for chunk {ldate} to {rdate}.")
        else:
            temp_path.replace(writing_path)
            checkpoint["completed"][key] = {"path": str(writing_path), "rows": written_rows, "coverage": {"start": ldate, "end": query_end}, "closed": query_end == rdate}
            save_checkpoint(CHECKPOINT_PATH, checkpoint)
        total_written_rows += written_rows
        logger.info(f"Written rows for this chunk: {written_rows}")
        logger.info(f"Total written rows so far: {total_written_rows}/{total_rows}\n")
        time.sleep(1)  # Optional: sleep to avoid overwhelming the server
    return total_written_rows

def load_checkpoint(checkpoint_path):
    if checkpoint_path.exists():
        with checkpoint_path.open('r', encoding='utf-8') as f:
            return json.load(f)
    else:
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        with checkpoint_path.open('w', encoding='utf-8') as f:
            json.dump({"completed": {}}, f, ensure_ascii=False, indent=4)
        return {"completed": {}}

def save_checkpoint(checkpoint_path, checkpoint):
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = checkpoint_path.with_suffix(checkpoint_path.suffix + ".tmp")
    with temp_path.open("w", encoding="utf-8") as file:
        json.dump(checkpoint, file, ensure_ascii=False, indent=4)
    temp_path.replace(checkpoint_path)

#rounding end date to the nearest 8th, 16th, 24th, or last day of the month
def round_date(start_date, end_date):
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    check = False
    for i in range(CHUNK_RANGE, calendar.monthrange(start.year, start.month)[1], CHUNK_RANGE):
        if start.day <= i:
            start = date(start.year, start.month, i - CHUNK_RANGE + 1)
            check = True
            break
    if not check:
        last_chunk_start = calendar.monthrange(start.year, start.month)[1] // CHUNK_RANGE * CHUNK_RANGE + 1
        start = date(start.year, start.month, last_chunk_start)
    check = False
    for i in range(CHUNK_RANGE, calendar.monthrange(end.year, end.month)[1], CHUNK_RANGE):
        if end.day <= i:
            end = date(end.year, end.month, i)
            check = True
            break
    if not check:
        end = date(end.year, end.month, calendar.monthrange(end.year, end.month)[1])
    logger.info(f"Rounded start date: {start.isoformat()}, Rounded end date: {end.isoformat()}")
    return start.isoformat(), end.isoformat()

def debug_response(response, *args, **kwargs):
    print("\n--- HTTP DEBUG ---", flush=True)
    print("Method:", response.request.method, flush=True)
    print("URL:", response.url, flush=True)
    print("Status:", response.status_code, flush=True)
    print("Location:", response.headers.get("Location"), flush=True)
    print("Allow:", response.headers.get("Allow"), flush=True)
    print("Content-Type:", response.headers.get("Content-Type"), flush=True)

#Main code
def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler()
        ]
    )
    try:
        payload = make_payload()
        start_date, end_date = round_date(CRAWL_START, CRAWL_END)
        with create_session() as session:
            session.hooks.setdefault("response", []).append(debug_response)
            total = crawl_chunk(
                session, payload, start_date, end_date
            )

        logger.info(f"Crawl hoàn thành. Tổng số dòng đã có: {total}")
    except (
        requests.exceptions.RequestException,
        OSError,
        ValueError,
        TypeError
    ):
        logger.error("Crawl thất bại", exc_info=True)
        raise SystemExit(1)

if __name__ == "__main__":
    main()