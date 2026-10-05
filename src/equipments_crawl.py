import requests
import json
import ssl
import time
import math
import calendar
from datetime import date, timedelta
from pathlib import Path

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

url = "https://muasamcong.mpi.gov.vn/o/egp-portal-winning-bid-data/services/smart/search_prc"
#url = "https://httpbin.org/status/404"

#constants
PAGE_SIZE = 2500
START_DATE = "2023-01-01"
END_DATE = "2026-10-04"
BRONZE_DIR = Path(__file__).resolve().parent.parent / "data" / "bronze"
BRONZE_DIR.mkdir(parents= True, exist_ok= True)
PAYLOAD_PATH = Path(__file__).resolve().parent.parent / "config" / "payload_template.json"
MAX_RESULTS = 10000
TARGET_ROWS = 8000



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
    new_payload = payload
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
    #time.sleep(3)  # Optional: sleep to avoid overwhelming the server
    payload = edit_payload(payload, page_number, start_date, end_date)
    response = session.post(url, json=payload, timeout=(10, 30))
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
def crawl_recursive(session, payload, start_date, end_date):
    data = request_page(session, payload, 0, start_date, end_date)
    total_row = get_total(data)
    written_row = 0
    if total_row == 0:
        return 0
    elif 0 < total_row <= 10000:
        number_of_pages = math.ceil(total_row/PAGE_SIZE)
        print ("total elem: ", total_row, "\ntotal page: ", number_of_pages, "\n")
        for page in range (0, number_of_pages):
            data = request_page(session, payload, page, start_date, end_date)
            row = get_row(data)
            written_row = written_row + len(row)
            append_jsonl(BRONZE_DIR/f"year_{date.fromisoformat(start_date).year}"/f"month_{date.fromisoformat(start_date).month}"/f"equipments_{start_date}_{end_date}.jsonl", row)
            print("Done page ", page)
        return written_row
    elif total_row > 10000:
        #trong th 1 ngày hơn 10k record
        if  start_date == end_date:
                    raise ValueError(
                        f"Single day {start_date} "
                        f"contains {total_row} rows; "
                        "need another partition field.")
        mid_date = date.fromisoformat(start_date) + (date.fromisoformat(end_date) - date.fromisoformat(start_date)) // 2
        print("mid date: ", mid_date)
        lsplit_date = mid_date.isoformat()
        rsplit_date = (mid_date + timedelta(days=1)).isoformat()
        #crawl left
        written_row = written_row + crawl_recursive(session, payload, start_date, lsplit_date)
        #crawl right
        written_row = written_row + crawl_recursive(session, payload, rsplit_date, end_date)
        print("done extend >10k")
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
        print ("Error writing to file:", e)
        raise
    except (TypeError, ValueError) as e:
        print ("Error serializing JSON:", e)
        raise

def estimate_chunk_range(total_rows, start_date, end_date):
    total_day = (date.fromisoformat(end_date) - date.fromisoformat(start_date)).days + 1
    avg_rows_per_day = total_rows / total_day
    chunk_range = math.ceil(TARGET_ROWS / avg_rows_per_day)
    return max(1, chunk_range)

def date_partition(start_date, end_date, chunk_range):
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    current_start = start
    while current_start <= end:
        month_last_day = date(current_start.year, current_start.month, calendar.monthrange(current_start.year, current_start.month)[1])
        current_end = min(current_start + timedelta(days=chunk_range - 1), end, month_last_day)
        yield current_start.isoformat(), current_end.isoformat()
        current_start = current_end + timedelta(days=1)

def crawl_chunk(session, payload, start_date, end_date):
    # First, estimate the total number of rows to determine chunk size
    total_rows = get_total(request_page(session, payload, 0, start_date, end_date))
    chunk_range = estimate_chunk_range(total_rows, start_date, end_date)
    if total_rows == 0:
        print("No data found for the given date range.")
        return 0
    print(f"Total rows: {total_rows}")
    print(f"From {start_date} to {end_date}")
    print(f"Total days: {(date.fromisoformat(end_date) - date.fromisoformat(start_date)).days + 1}")
    print(f"Estimated chunk range: {chunk_range} days")
    total_written_rows = 0
    for ldate, rdate in date_partition(start_date, end_date, chunk_range):
        print(f"Crawling from {ldate} to {rdate}")
        written_rows = crawl_recursive(session, payload, ldate, rdate)
        total_written_rows += written_rows
        print(f"Written rows for this chunk: {written_rows}")
        print(f"Total written rows so far: {total_written_rows}")
        time.sleep(1)  # Optional: sleep to avoid overwhelming the server
    return total_written_rows

#Main code
def main():
    payload = make_payload()
    session=create_session()
    try:
        print("Total rows written:", crawl_chunk(session, payload, START_DATE, END_DATE))
    except requests.exceptions.RequestException as e:
        print("Error fetching data:", e)
    except ValueError as e:
        print("Error:", e)
    session.close()


if __name__ == "__main__":
    main()