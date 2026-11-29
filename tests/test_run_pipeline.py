"""Kiểm tra src/run_pipeline.py: thứ tự bước, dừng khi bước lỗi, file khóa, --dry-run, UTF-8 cho tiến trình con, nhật ký etl.etl_run_log.
Các bước chạy bằng lệnh giả (python -c ...) trong thư mục tạm; không crawl, không Silver, không Gold, không kết nối PostgreSQL.
Chạy: PYTHONPATH=src python -m unittest tests.test_run_pipeline -v"""
import argparse
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import run_pipeline as rp  # noqa: E402


def py(code):
    return [sys.executable, "-c", code]


class FakeEtl:
    def __init__(self, fail_start=False):
        self.calls, self.fail_start = [], fail_start

    def start(self, run_id, started_at):
        if self.fail_start:
            raise RuntimeError("PostgreSQL không kết nối được")
        self.calls.append(("start", run_id))

    def finish(self, run_id, finished_at, status, **kw):
        self.calls.append(("finish", status, kw))


class PipelineTestBase(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.marks = self.root / "marks.txt"
        self.out = []

    def mark(self, name, code=0):
        return (name, py(f"open(r'{self.marks}', 'a').write('{name}\\n'); raise SystemExit({code})"))

    def run_main(self, argv, steps, etl=None):
        etl = etl if etl is not None else FakeEtl()
        code = rp.main(argv, steps=steps, root=self.root, etl=etl, out=self.out.append)
        return code, etl

    def log_text(self):
        logs = sorted((self.root / "logs").glob("pipeline_*.log"))
        return logs[-1].read_text(encoding="utf-8") if logs else ""

    def marked(self):
        return self.marks.read_text(encoding="utf-8").split() if self.marks.exists() else []


class BuildStepsTests(unittest.TestCase):
    def args(self, *argv):
        return rp.build_parser().parse_args(list(argv))

    def test_order_is_crawl_silver_gold_with_same_interpreter(self):
        steps = rp.build_steps(self.args())
        self.assertEqual([n for n, _ in steps], ["crawl", "silver", "gold"])
        self.assertTrue(all(cmd[0] == sys.executable for _, cmd in steps))
        self.assertEqual([Path(cmd[1]).name for _, cmd in steps], ["equipments_crawl.py", "equipments_silver.py", "gold_load.py"])
        self.assertTrue(all(Path(cmd[1]).exists() for _, cmd in steps))                 # file đích có thật

    def test_skip_crawl_and_only(self):
        self.assertEqual([n for n, _ in rp.build_steps(self.args("--skip-crawl"))], ["silver", "gold"])
        for step in rp.STEP_NAMES:
            self.assertEqual([n for n, _ in rp.build_steps(self.args("--only", step))], [step])

    def test_memory_limit_and_threads_go_to_gold_only(self):
        steps = dict(rp.build_steps(self.args("--memory-limit", "4GB", "--threads", "4")))
        self.assertEqual(steps["gold"][2:], ["--memory-limit", "4GB", "--threads", "4"])
        self.assertEqual(len(steps["crawl"]), 2)
        self.assertEqual(len(steps["silver"]), 2)
        self.assertEqual(len(dict(rp.build_steps(self.args()))["gold"]), 2)             # không truyền thì dùng mặc định của gold_load

    def test_only_and_skip_crawl_are_exclusive(self):
        import contextlib
        import io
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            rp.main(["--only", "gold", "--skip-crawl"], out=lambda *_: None)
        self.assertEqual(cm.exception.code, 2)


class RunTests(PipelineTestBase):
    def test_steps_run_in_order_and_success_is_logged(self):
        code, etl = self.run_main([], [self.mark("a"), self.mark("b"), self.mark("c")])
        self.assertEqual(code, 0)
        self.assertEqual(self.marked(), ["a", "b", "c"])
        text = self.log_text()
        self.assertIn("PIPELINE THÀNH CÔNG", text)
        self.assertLess(text.index("BƯỚC a"), text.index("BƯỚC b"))
        self.assertEqual(etl.calls[0][0], "start")
        self.assertEqual(etl.calls[-1][:2], ("finish", "success"))
        self.assertIsNone(etl.calls[-1][2]["failed_step"])
        self.assertFalse((self.root / "data" / "pipeline.lock").exists())              # khóa được gỡ

    def test_stops_at_first_failing_step_and_names_it(self):
        code, etl = self.run_main([], [self.mark("a"), self.mark("b", code=7), self.mark("c")])
        self.assertEqual(code, 7)                                                      # mã thoát của bước lỗi
        self.assertEqual(self.marked(), ["a", "b"])                                    # bước c không chạy
        text = self.log_text()
        self.assertIn("DỪNG Ở BƯỚC b (mã 7)", text)
        self.assertNotIn("PIPELINE THÀNH CÔNG", text)
        self.assertEqual(etl.calls[-1][:2], ("finish", "failed"))
        self.assertEqual(etl.calls[-1][2]["failed_step"], "b")
        self.assertFalse((self.root / "data" / "pipeline.lock").exists())              # lỗi vẫn gỡ khóa

    def test_command_that_cannot_start_is_a_failure(self):
        code, etl = self.run_main([], [("a", [str(self.root / "khong_co_lenh")]), self.mark("b")])
        self.assertNotEqual(code, 0)
        self.assertEqual(self.marked(), [])
        self.assertEqual(etl.calls[-1][2]["failed_step"], "a")

    def test_dry_run_prints_commands_and_touches_nothing(self):
        code = rp.main(["--dry-run", "--skip-crawl", "--threads", "2"], root=self.root, etl=FakeEtl(), out=self.out.append)
        self.assertEqual(code, 0)
        text = "\n".join(self.out)
        self.assertIn("equipments_silver.py", text)
        self.assertIn("gold_load.py --threads 2", text)
        self.assertNotIn("equipments_crawl.py", text)
        self.assertFalse((self.root / "data").exists())
        self.assertFalse((self.root / "logs").exists())

    def test_children_get_utf8_mode_even_when_output_is_redirected(self):
        step = ("utf8", py("import sys; print(sys.flags.utf8_mode, 'Chế độ: hóa chất đồng')"))
        code, _ = self.run_main([], [step])
        self.assertEqual(code, 0)
        self.assertIn("1 Chế độ: hóa chất đồng", self.log_text())

    def test_etl_log_failure_does_not_stop_the_run(self):
        code, _ = self.run_main([], [self.mark("a")], etl=FakeEtl(fail_start=True))
        self.assertEqual(code, 0)
        self.assertEqual(self.marked(), ["a"])
        self.assertIn("CẢNH BÁO: không ghi được etl.etl_run_log", self.log_text())

    def test_row_counts_and_latest_date_reach_the_run_log(self):
        cfg = self.root / "config"
        cfg.mkdir()
        (cfg / "equipments_checkpoint.json").write_text(json.dumps({"completed": {
            "2026-11-09_2026-11-16": {"rows": 10, "coverage": {"start": "2026-11-09", "end": "2026-11-16"}},
            "2026-11-17_2026-11-24": {"rows": 5, "coverage": {"start": "2026-11-17", "end": "2026-11-22"}}}}), encoding="utf-8")
        code, etl = self.run_main([], [("crawl", py("pass"))])
        self.assertEqual(code, 0)
        kw = etl.calls[-1][2]
        self.assertEqual((kw["latest_data_date"], kw["crawl_rows"]), ("2026-11-22", 15))


class LockTests(PipelineTestBase):
    def lock(self):
        return self.root / "data" / "pipeline.lock"

    def write_lock(self, age_hours, pid=999999):
        self.lock().parent.mkdir(parents=True, exist_ok=True)
        started = rp.now_vn() - timedelta(hours=age_hours)
        self.lock().write_text(json.dumps({"pid": pid, "run_id": "cu", "started_at": started.isoformat(timespec="seconds")}), encoding="utf-8")

    def test_fresh_lock_blocks_a_second_run(self):
        self.write_lock(1)
        code, etl = self.run_main([], [self.mark("a")])
        self.assertEqual(code, rp.EXIT_LOCK_HELD)
        self.assertEqual(self.marked(), [])
        self.assertTrue(self.lock().exists())                                          # khóa của lượt kia còn nguyên
        self.assertEqual(json.loads(self.lock().read_text())["pid"], 999999)
        self.assertEqual(etl.calls, [])
        self.assertIn("đang có lượt chạy khác", self.log_text())

    def test_dead_lock_older_than_12_hours_is_reported_then_removed(self):
        self.write_lock(13)
        code, _ = self.run_main([], [self.mark("a")])
        self.assertEqual(code, 0)
        self.assertEqual(self.marked(), ["a"])
        text = self.log_text()
        self.assertIn("KHÓA CHẾT", text)
        self.assertIn("PID 999999", text)
        self.assertLess(text.index("KHÓA CHẾT"), text.index("BƯỚC a"))               # báo trước khi chạy
        self.assertFalse(self.lock().exists())

    def test_lock_holds_pid_and_start_time_while_running(self):
        step = ("a", py(f"import json; d = json.load(open(r'{self.lock()}', encoding='utf-8')); open(r'{self.marks}', 'w').write(str(d['pid']) + ' ' + d['started_at'])"))
        code, _ = self.run_main([], [step])
        self.assertEqual(code, 0)
        pid, started = self.marked()[0], self.marked()[1]
        self.assertEqual(int(pid), os.getpid())
        datetime.fromisoformat(started)

    def test_lock_age_boundary_and_unreadable_lock(self):
        now = rp.now_vn()
        self.write_lock(11.9)
        with self.assertRaises(rp.LockHeld):
            rp.acquire_lock(self.lock(), "x", now)
        self.lock().write_text("không phải JSON", encoding="utf-8")                    # khóa hỏng: lấy giờ sửa file (mới) nên còn hạn
        with self.assertRaises(rp.LockHeld):
            rp.acquire_lock(self.lock(), "x", now)
        old = (now - timedelta(hours=20)).timestamp()
        os.utime(self.lock(), (old, old))                                              # khóa hỏng và cũ: khóa chết
        rp.acquire_lock(self.lock(), "x", now, log=self.out.append)
        self.assertTrue(any("KHÓA CHẾT" in m for m in self.out))

    def test_release_only_removes_own_lock(self):
        self.write_lock(1, pid=999999)
        rp.release_lock(self.lock())
        self.assertTrue(self.lock().exists())


class StepRowsTests(PipelineTestBase):
    def test_silver_and_gold_rows_come_from_reports_written_after_the_step_started(self):
        silver, gold = self.root / "silver", self.root / "gold"
        silver.mkdir()
        gold.mkdir()
        (silver / "equipment_run_x.json").write_text(json.dumps({"status": "completed", "total_parquet_rows": 1030452}), encoding="utf-8")
        (gold / "reconcile_a.json").write_text(json.dumps({"status": "passed_swapped", "gold_fact_rows_after_swap": 1030452}), encoding="utf-8")
        (gold / "reconcile_b_sample.json").write_text(json.dumps({"status": "passed_swapped", "gold_fact_rows_after_swap": 5}), encoding="utf-8")
        self.assertEqual(rp.step_rows("silver", 0, silver, gold), 1030452)
        self.assertEqual(rp.step_rows("gold", 0, silver, gold), 1030452)                # bỏ qua file _sample
        future = datetime.now().timestamp() + 3600
        self.assertIsNone(rp.step_rows("silver", future, silver, gold))                 # báo cáo cũ hơn lúc bước bắt đầu không được tính
        (gold / "reconcile_a.json").write_text(json.dumps({"status": "reconcile_failed"}), encoding="utf-8")
        self.assertIsNone(rp.step_rows("gold", 0, silver, gold))

    def test_checkpoint_summary(self):
        p = self.root / "cp.json"
        p.write_text(json.dumps({"completed": {"a": {"rows": 2, "coverage": {"end": "2026-01-08"}}, "b": {"rows": 3, "coverage": {"end": "2026-01-16"}}}}), encoding="utf-8")
        self.assertEqual(rp.checkpoint_summary(p), (5, "2026-01-16"))
        self.assertEqual(rp.checkpoint_summary(self.root / "khong_co.json"), (None, None))
        self.assertEqual(rp.step_rows("crawl", 0, checkpoint=p), 5)


class EtlRunLogSqlTests(unittest.TestCase):
    """sql/gold/04_etl_run_log.sql chạy trên DuckDB qua đúng lớp EtlRunLog mà run_pipeline dùng với PostgreSQL."""

    def setUp(self):
        import duckdb
        self.con = duckdb.connect()
        self.log = rp.EtlRunLog(lambda sql: self.con.execute(sql))

    def rows(self):
        return self.con.execute("select run_id, status, failed_step, crawl_rows, silver_rows, gold_fact_rows, cast(latest_data_date as varchar), finished_at is not null "
                                "from etl.etl_run_log order by run_id").fetchall()

    def test_ddl_is_in_etl_schema_not_gold_and_is_idempotent(self):
        from gold_load import split_schema_sql
        statements, after = split_schema_sql(rp.ETL_SQL.read_text(encoding="utf-8"))
        self.assertEqual((len(statements), after), (2, []))
        code = " ".join(statements).replace("gold_fact_rows", "")
        self.assertIn("etl.etl_run_log", code)
        self.assertNotIn("gold", code)                                                 # chỉ schema etl, không đụng schema gold
        self.log.ensure_table()
        self.log.ensure_table()
        self.assertEqual(self.rows(), [])
        cols = [r[0] for r in self.con.execute("select column_name from information_schema.columns where table_schema = 'etl' and table_name = 'etl_run_log' order by ordinal_position").fetchall()]
        self.assertEqual(cols, ["run_id", "started_at", "finished_at", "status", "failed_step", "crawl_rows", "silver_rows", "gold_fact_rows", "latest_data_date"])

    def test_success_and_failed_runs_are_both_kept(self):
        t0 = rp.now_vn()
        self.log.start("20261129_021700", t0)
        self.assertEqual(self.rows()[0][1:3], ("running", None))
        self.log.finish("20261129_021700", t0 + timedelta(minutes=9), "success", crawl_rows=1030452, silver_rows=1030452, gold_fact_rows=1030452, latest_data_date="2026-11-22")
        self.log.start("20261206_021700", t0)
        self.log.finish("20261206_021700", t0, "failed", failed_step="silver", crawl_rows=1030999, latest_data_date="2026-11-29")
        rows = self.rows()
        self.assertEqual(rows[0], ("20261129_021700", "success", None, 1030452, 1030452, 1030452, "2026-11-22", True))
        self.assertEqual(rows[1], ("20261206_021700", "failed", "silver", 1030999, None, None, "2026-11-29", True))      # số dòng bước chưa chạy xong là NULL

    def test_status_is_constrained_and_run_id_is_unique(self):
        self.log.start("r1", rp.now_vn())
        with self.assertRaises(Exception):
            self.log.start("r1", rp.now_vn())
        with self.assertRaises(Exception):
            self.con.execute("update etl.etl_run_log set status = 'xong' where run_id = 'r1'")

    def test_quotes_in_values_are_escaped(self):
        self.assertEqual(rp.sql_text("a'b"), "'a''b'")
        self.assertEqual(rp.sql_text(None), "NULL")
        self.assertEqual(rp.sql_date(None), "NULL")


if __name__ == "__main__":
    unittest.main()
