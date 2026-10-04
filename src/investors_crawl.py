import json
import ssl
import time
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# ==================== CẤU HÌNH ====================

ORG_URL = "https://muasamcong.mpi.gov.vn/o/egp-portal-investors-data/services/get-list-approve-bidder"

PAGE_SIZE = 20
REQUEST_DELAY = 0
TIMEOUT = (10, 60)

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_DIR / "data" / "bronze"
OUTPUT_PATH = OUTPUT_DIR / "organizations.jsonl"
TEMP_PATH = OUTPUT_DIR / "organizations.jsonl.part"


# ==================== KẾT NỐI ====================

class EGPAdapter(HTTPAdapter):
    def init_poolmanager(
        self, connections, maxsize, block=False, **kwargs
    ):
        context = ssl.create_default_context()
        context.set_ciphers("DEFAULT:@SECLEVEL=1")
        kwargs["ssl_context"] = context

        return super().init_poolmanager(
            connections, maxsize, block=block, **kwargs
        )


def create_session():
    retry = Retry(
        total=3,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"],
        respect_retry_after_header=True
    )

    session = requests.Session()
    session.mount("https://", EGPAdapter(max_retries=retry))
    session.headers.update({
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json"
    })
    return session


# ==================== PAYLOAD ====================

def make_payload():
    return {
        "pageSize": PAGE_SIZE,
        "pageNumber": 0,
        "queryParams": {
            "roleType": {"in": ["NDT", "NDTPER"]},
            "orgName": {"contains": None},
            "taxCode": {"contains": None},
            "isForeignInvestor": {"equals": None},
            "decNo": {"contains": None},
            "effRoleDate": {
                "greaterThanOrEqual": None,
                "lessThanOrEqual": None
            },
            "officePro": {"equals": None},
            "orgNameOrOrgCode": {"contains": ""}
        }
    }


# ==================== LẤY DỮ LIỆU ====================

def request_page(session, payload):
    response = session.post(
        ORG_URL,
        json=payload,
        timeout=TIMEOUT
    )
    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "")
    if "json" not in content_type.lower():
        raise ValueError(
            f"Response không phải JSON: {content_type}"
        )

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError("Response không phải dict")

    if not isinstance(data.get("content"), list):
        raise ValueError("Thiếu content dạng list")

    for field in ("totalPages", "totalElements"):
        value = data.get(field)
        if type(value) is not int or value < 0:
            raise ValueError(f"{field} không hợp lệ: {value}")

    return data


def crawl_organizations():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    payload = make_payload()
    total_written = 0
    expected_total = None
    expected_pages = None
    seen_codes = set()

    # Chạy lại sẽ ghi mới file tạm, giữ file chính cho đến khi thành công.
    with create_session() as session:
        with TEMP_PATH.open("w", encoding="utf-8") as file:
            while True:
                page_number = payload["pageNumber"]

                if page_number > 0:
                    time.sleep(REQUEST_DELAY)

                print(f"Đang lấy page {page_number}...", flush=True)
                data = request_page(session, payload)

                if expected_total is None:
                    expected_total = data["totalElements"]
                    expected_pages = data["totalPages"]
                    print(
                        f"Tổng: {expected_total} bản ghi, "
                        f"{expected_pages} trang",
                        flush=True
                    )
                elif (
                    data["totalElements"] != expected_total
                    or data["totalPages"] != expected_pages
                ):
                    raise ValueError(
                        "Tổng dữ liệu thay đổi trong lúc crawl. "
                        "Dừng để tránh lưu kết quả thiếu hoặc trùng."
                    )

                rows = data["content"]

                if not rows and expected_total > 0:
                    raise ValueError(
                        f"Page {page_number} rỗng bất thường"
                    )

                for row in rows:
                    if not isinstance(row, dict):
                        raise ValueError("Bản ghi không phải dict")

                    org_code = row.get("orgCode")
                    if not isinstance(org_code, str) or not org_code.strip():
                        raise ValueError("Bản ghi thiếu orgCode hợp lệ")

                    if org_code in seen_codes:
                        raise ValueError(
                            f"Trùng orgCode {org_code} ở page {page_number}. "
                            "Cần kiểm tra phân trang hoặc dữ liệu nguồn."
                        )

                    seen_codes.add(org_code)
                    file.write(
                        json.dumps(row, ensure_ascii=False) + "\n"
                    )
                    total_written += 1

                file.flush()

                print(
                    f"Done page {page_number} | "
                    f"Đã ghi {total_written}/{expected_total}",
                    flush=True
                )

                # Dùng pageNumber gửi đi vì mẫu response đánh số
                # currentPage=1 cho request pageNumber=0.
                if page_number + 1 >= expected_pages:
                    break

                payload["pageNumber"] += 1

    if total_written != expected_total:
        raise ValueError(
            f"Số dòng không khớp: ghi {total_written}, "
            f"dự kiến {expected_total}. File tạm được giữ lại."
        )

    # Chỉ thay file chính khi đã ghi và kiểm tra xong.
    TEMP_PATH.replace(OUTPUT_PATH)

    print(f"\nHoàn tất: {total_written} tổ chức")
    print(f"File: {OUTPUT_PATH}")


def main():
    if ORG_URL == "DAN_REQUEST_URL_VAO_DAY":
        raise SystemExit("Bạn cần điền ORG_URL trước khi chạy.")

    try:
        crawl_organizations()
    except (requests.exceptions.RequestException, OSError, ValueError) as e:
        print(f"\nLỗi: {e}")
        print(f"Dữ liệu tạm nếu đã ghi: {TEMP_PATH}")
        print("File organizations.jsonl cũ chưa bị thay thế.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()