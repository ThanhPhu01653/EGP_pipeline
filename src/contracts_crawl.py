"""Dat file trong EGP_pipeline/src, dien CONTRACTS_URL roi chay.

Luu ket qua thuc hien hop dong, giu nguyen cac phien ban.
Chay lai se lay tu dau vao .part; chi thay contracts.jsonl khi thanh cong.
"""
import json
import ssl
import time
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

CONTRACTS_URL = "https://muasamcong.mpi.gov.vn/o/egp-portal-database/services/result-perform-contract/search-view-po"
PAGE_SIZE = 1000
REQUEST_DELAY = 1
TIMEOUT = (10, 60)
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "bronze"
OUTPUT_PATH = OUTPUT_DIR / "contracts.jsonl"
TEMP_PATH = OUTPUT_DIR / "contracts.jsonl.part"


class EGPAdapter(HTTPAdapter):
    def init_poolmanager(self, connections, maxsize, block=False, **kwargs):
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
        respect_retry_after_header=True,
    )
    session = requests.Session()
    session.mount("https://", EGPAdapter(max_retries=retry))
    session.headers.update({"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    return session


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


def request_page(session, payload):
    with session.post(CONTRACTS_URL, json=payload, timeout=TIMEOUT) as response:
        response.raise_for_status()
        data = response.json()
    if not isinstance(data, dict) or not isinstance(data.get("page"), dict):
        raise ValueError("Response thieu page dang dict")
    page = data["page"]
    if not isinstance(page.get("content"), list):
        raise ValueError("Response thieu page.content dang list")
    for key in ("totalElements", "totalPages", "pageSize"):
        if type(page.get(key)) is not int or page[key] < 0:
            raise ValueError(f"page.{key} khong hop le")
    if page["pageSize"] == 0:
        raise ValueError("pageSize server bang 0")
    return page


def crawl_contracts():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = make_payload()
    expected = None
    seen = set()
    written = 0
    with create_session() as session:
        with TEMP_PATH.open("w", encoding="utf-8") as file:
            while True:
                number = payload["pageNumber"]
                if number:
                    time.sleep(REQUEST_DELAY)
                print(f"Request page {number}...", flush=True)
                page = request_page(session, payload)
                metadata = (page["totalElements"], page["totalPages"], page["pageSize"])
                if expected is None:
                    expected = metadata
                    print(f"Tong {expected[0]} ban ghi, {expected[1]} trang", flush=True)
                    if expected[2] != PAGE_SIZE:
                        raise ValueError(
                            f"Server tra pageSize={expected[2]}; sua PAGE_SIZE "
                            "theo gia tri nay va chay lai de tranh thieu du lieu"
                        )
                elif metadata != expected:
                    raise ValueError("Metadata phan trang thay doi trong luc crawl; dung de kiem tra")

                rows = page["content"]
                remaining = expected[0] - written
                if len(rows) != min(PAGE_SIZE, remaining):
                    raise ValueError(f"So dong page {number} bat thuong: {len(rows)}")
                for row in rows:
                    if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
                        raise ValueError("Ban ghi thieu id hop le")
                    if row["id"] in seen:
                        raise ValueError(f"Trung id tai page {number}: {row['id']}")
                    # Khong loai trung theo contractCode: can giu cac phien ban.
                    seen.add(row["id"])
                    file.write(json.dumps(row, ensure_ascii=False) + "\n")
                    written += 1
                file.flush()
                print(f"Done page {number} | {written}/{expected[0]} dong", flush=True)
                # Request bat dau tu 0; khong dung currentPage cua response.
                if number + 1 >= expected[1]:
                    break
                payload["pageNumber"] += 1
    if written != expected[0]:
        raise ValueError(f"Thieu du lieu: {written}/{expected[0]}")
    TEMP_PATH.replace(OUTPUT_PATH)
    print(f"Hoan tat: {written} dong -> {OUTPUT_PATH}")


def main():
    if not CONTRACTS_URL.startswith("https://"):
        raise SystemExit("Hay dien Request URL vao CONTRACTS_URL truoc khi chay.")
    try:
        crawl_contracts()
    except (requests.exceptions.RequestException, OSError, ValueError, TypeError) as exc:
        print(f"Loi: {exc}")
        print(f"Du lieu da ghi neu co nam tai {TEMP_PATH}")
        print("File contracts.jsonl cu chua bi thay the. Chay lai se crawl tu dau.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
