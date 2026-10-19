"""Đặt trong src/. Mỗi ngày thu thập lưu một snapshot toàn bộ danh mục.
Giữ nguyên bộ lọc NDT/NDTPER của file cũ; chưa khẳng định đây là danh mục
chủ đầu tư mua sắm. Xác minh vai trò trên UI trước khi dùng để join maCdt.
Snapshot khác ngày KHÔNG được cộng gộp như các bản ghi tổ chức khác nhau.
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
REQUEST_DELAY = 0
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
    temp = path.with_suffix(path.suffix + ".tmp")
    candidates = [candidate for candidate in (temp, path) if candidate.exists()]
    if not candidates:
        return {"completed": {}, "in_progress": {}}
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
        if "in_progress" not in checkpoint:
            checkpoint["in_progress"] = {}
        if not isinstance(checkpoint["in_progress"], dict):
            raise ValueError(f"Checkpoint sai cấu trúc phần in_progress: {candidate}")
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
    logger.warning(f"Checkpoint chính đang bị khóa; giữ tiến độ mới trong {temp}")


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


def crawl_pages(session, payload, path, first_page, checkpoint, checkpoint_path, snapshot_key,
                start_date=None, end_date=None):
    """Dùng totalPages của server; không dùng currentPage để tăng trang."""
    expected = (get_total(first_page), first_page["totalPages"])
    if "pageSize" in first_page and first_page["pageSize"] != PAGE_SIZE:
        raise ValueError(f"Server pageSize={first_page['pageSize']}; chỉnh PAGE_SIZE trước khi chạy lại")
    if expected[0] and expected[1] != math.ceil(expected[0] / PAGE_SIZE):
        raise ValueError("Metadata phân trang không khớp PAGE_SIZE; cần kiểm tra response")
    page_count = max(1, expected[1])
    progress = checkpoint["in_progress"].get(snapshot_key, {})
    can_resume = (
        not FORCE_REFRESH
        and progress.get("path") == str(path)
        and progress.get("total_rows") == expected[0]
        and progress.get("total_pages") == expected[1]
        and type(progress.get("next_page")) is int
        and 0 <= progress["next_page"] <= page_count
        and type(progress.get("rows")) is int
        and path.is_file()
    )
    seen = set()
    written = 0
    start_page = 0
    if can_resume:
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        saved_rows = progress["rows"]
        if len(lines) < saved_rows:
            raise ValueError("File tạm có ít dòng hơn checkpoint; không thể tiếp tục an toàn")
        with path.open("w", encoding="utf-8") as file:
            file.writelines(lines[:saved_rows])
        for line in lines[:saved_rows]:
            row = json.loads(line)
            identity = row.get(ID_FIELD) if isinstance(row, dict) else None
            if not isinstance(identity, str) or not identity.strip() or identity in seen:
                raise ValueError("Dữ liệu trong file tạm không khớp checkpoint")
            seen.add(identity)
        written = saved_rows
        start_page = progress["next_page"]
        logger.info(f"Tiếp tục từ page {start_page}/{page_count}")
    else:
        path.write_text("", encoding="utf-8")
        progress = {
            "path": str(path), "next_page": 0, "rows": 0,
            "total_rows": expected[0], "total_pages": expected[1]
        }
        checkpoint["in_progress"][snapshot_key] = progress
        save_checkpoint(checkpoint_path, checkpoint)

    for number in range(start_page, page_count):
        data = first_page if number == 0 else request_page(
            session, payload, number, start_date, end_date)
        page_metadata = (get_total(data), data["totalPages"])
        if page_metadata != expected:
            logger.warning(
                f"Metadata thay đổi tại page {number}: {expected} -> {page_metadata}; "
                "có thể dữ liệu được thêm/bớt trong lúc crawl, vẫn tiếp tục"
            )
        rows = get_row(data)
        expected_page_rows = min(PAGE_SIZE, expected[0] - written)
        if len(rows) != expected_page_rows:
            logger.warning(
                f"Page {number} trả {len(rows)} dòng, dự kiến {expected_page_rows}; vẫn tiếp tục"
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
        progress["next_page"] = number + 1
        progress["rows"] = written
        save_checkpoint(checkpoint_path, checkpoint)
        logger.info(f"Done page {number}: {written}/{expected[0]}")
    if written != expected[0]:
        logger.warning(f"Tổng số dòng đã lưu khác API báo: {written}/{expected[0]}")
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


ORG_URL = "https://muasamcong.mof.gov.vn/o/egp-portal-investors-data/services/get-list-approve-bidder"
PAGE_SIZE = 10
ID_FIELD = "orgCode"
SNAPSHOT_DATE = today_vn().isoformat()
FORCE_REFRESH = False  # True: lấy lại snapshot đã hoàn thành trong cùng ngày
BRONZE_DIR = PROJECT_DIR / "data" / "bronze" / "investors"
CHECKPOINT_PATH = PROJECT_DIR / "config" / "investors_checkpoint.json"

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


def edit_payload(payload, page_number):
    new_payload = copy.deepcopy(payload)
    new_payload["pageNumber"] = page_number
    return new_payload


def request_page(session, payload, page_number, start_date=None, end_date=None):
    time.sleep(REQUEST_DELAY)
    with session.post(ORG_URL, json=edit_payload(payload, page_number), timeout=TIMEOUT) as response:
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "")
        if "json" not in content_type.lower():
            raise ValueError(f"Response không phải JSON: {content_type}")
        data = response.json()
    return data_validation(data)


def crawl_snapshot(session, payload):
    # Ngày ở đây là ngày lấy dữ liệu, không phải effRoleDate của tổ chức.
    snapshot = date.fromisoformat(SNAPSHOT_DATE)
    if snapshot != today_vn():
        raise ValueError("SNAPSHOT_DATE phải là ngày thu thập hiện tại, không phải ngày lịch sử")
    key = snapshot.isoformat()
    path = BRONZE_DIR / f"snapshot_date={key}" / "investors.jsonl"
    checkpoint = load_checkpoint(CHECKPOINT_PATH)
    if not CHECKPOINT_PATH.exists():
        save_checkpoint(CHECKPOINT_PATH, checkpoint)
    first_page = request_page(session, payload, 0)
    expected = get_total(first_page)
    logger.info(f"Snapshot {key} | Total rows: {expected} | Total pages: {first_page['totalPages']}")
    saved = checkpoint["completed"].get(key)
    saved_server_total = saved.get("server_total_rows", saved.get("rows")) if saved else None
    if saved and saved.get("rows") != expected:
        logger.warning(
            f"Checkpoint có {saved.get('rows')} dòng, API báo {expected} dòng"
        )
    if (saved and path.is_file() and not FORCE_REFRESH
            and saved.get("closed") is True and saved_server_total == expected
            and saved.get("path") == str(path)):
        logger.info(f"Skipping snapshot: {key}; đặt FORCE_REFRESH=True nếu muốn cập nhật trong ngày")
        return expected
    temp = path.with_suffix(path.suffix + ".tmp")
    page_count = max(1, first_page["totalPages"])
    progress = checkpoint["in_progress"].get(key, {})
    if (not FORCE_REFRESH and progress.get("path") == str(temp)
            and progress.get("next_page") == page_count
            and progress.get("total_rows") == expected
            and type(progress.get("rows")) is int
            and not temp.exists() and path.is_file()):
        checkpoint["completed"][key] = {
            "path": str(path), "rows": progress["rows"],
            "server_total_rows": expected, "closed": True,
            "snapshot_date": key, "fetched_at": datetime.now(timezone.utc).isoformat()
        }
        checkpoint["in_progress"].pop(key, None)
        save_checkpoint(CHECKPOINT_PATH, checkpoint)
        logger.info(f"Khôi phục trạng thái snapshot hoàn tất: {key}")
        return expected
    path.parent.mkdir(parents=True, exist_ok=True)
    if FORCE_REFRESH:
        checkpoint["in_progress"].pop(key, None)
        temp.unlink(missing_ok=True)
    written = crawl_pages(
        session, payload, temp, first_page, checkpoint, CHECKPOINT_PATH, key
    )
    temp.replace(path)
    checkpoint["completed"][key] = {
        "path": str(path), "rows": written, "server_total_rows": expected, "closed": True,
        "snapshot_date": key, "fetched_at": datetime.now(timezone.utc).isoformat()
    }
    checkpoint["in_progress"].pop(key, None)
    save_checkpoint(CHECKPOINT_PATH, checkpoint)
    logger.info(f"Hoàn thành snapshot {key}: {written} dòng -> {path}")
    return written


def run(session):
    return crawl_snapshot(session, make_payload())


if __name__ == "__main__":
    main()
