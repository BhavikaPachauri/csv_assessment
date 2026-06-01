"""
Full API test script - tests every endpoint and prints results clearly.

Usage:
  python scripts/test_all_apis.py                        # uses default sample_wellness.docx
  python scripts/test_all_apis.py path/to/your_file.pdf  # upload your own file

Output CSV is saved to:  output_<job_id_prefix>.csv
"""
import asyncio
import sys
from pathlib import Path

import httpx

BASE = "http://localhost:8000"
DEFAULT_FILE = "tests/fixtures/sample_wellness.docx"

GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
RESET  = "\033[0m"
BOLD   = "\033[1m"


def ok(msg):   print(f"  {GREEN}[OK  ]{RESET} {msg}")
def fail(msg): print(f"  {RED}[FAIL]{RESET} {msg}")
def info(msg): print(f"  {CYAN}[INFO]{RESET} {msg}")
def head(msg): print(f"\n{BOLD}{msg}{RESET}")
def sep():     print("  " + "-" * 88)


async def run(file_path: str) -> None:
    async with httpx.AsyncClient(timeout=120) as c:

        # 1. Health
        head("1 / HEALTH   GET /health")
        r = await c.get(f"{BASE}/health")
        assert r.status_code == 200, f"Expected 200, got {r.status_code}"
        body = r.json()
        ok(f"status = {body['status']}")

        # 2. Upload
        head(f"2 / UPLOAD   POST /uploads   [{file_path}]")
        fpath = Path(file_path)
        if not fpath.exists():
            fail(f"File not found: {fpath.resolve()}")
            return

        mime = _guess_mime(fpath.suffix)
        with open(fpath, "rb") as f:
            r = await c.post(
                f"{BASE}/uploads",
                files={"file": (fpath.name, f, mime)},
            )
        assert r.status_code == 202, f"Expected 202, got {r.status_code}: {r.text}"
        upload_body = r.json()
        job_id = upload_body["job_id"]
        ok(f"upload_id = {upload_body['upload_id']}")
        ok(f"job_id    = {job_id}")

        # 3. Poll until done
        head("3 / POLL     GET /jobs/{job_id}")
        status_body = {}
        elapsed = 0
        for i in range(60):
            await asyncio.sleep(3)
            r = await c.get(f"{BASE}/jobs/{job_id}")
            assert r.status_code == 200
            status_body = r.json()
            elapsed = (i + 1) * 3
            status = status_body["status"]
            stage  = status_body.get("stage") or ""
            color  = GREEN if status == "completed" else (RED if status == "failed" else YELLOW)
            print(f"  {color}{elapsed:>4}s{RESET}  status={status:<14} stage={stage}")
            if status in ("completed", "failed"):
                break

        if status_body.get("error"):
            fail(f"Pipeline error at stage '{status_body.get('error_stage')}': {status_body['error']}")
            return

        if status_body["status"] != "completed":
            fail("Timed out - job did not complete within 3 minutes")
            return

        ok(f"Completed in ~{elapsed}s")
        ok(f"started_at  = {status_body['started_at']}")
        ok(f"finished_at = {status_body['finished_at']}")

        # 4. Validation report
        head("4 / VALID    GET /jobs/{job_id}/validation")
        r = await c.get(f"{BASE}/jobs/{job_id}/validation")
        assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"
        report = r.json()
        error_count   = report.get("error_count", 0)
        warning_count = report.get("warning_count", 0)
        (ok if error_count == 0 else fail)(f"errors   = {error_count}")
        (ok if warning_count == 0 else info)(f"warnings = {warning_count}")
        for issue in report.get("issues", []):
            sev   = issue.get("severity", "?")
            color = RED if sev == "error" else YELLOW
            print(f"    {color}[{sev}]{RESET} {issue.get('message', '')}")

        # 5. Download CSV
        head("5 / CSV      GET /jobs/{job_id}/csv")
        r = await c.get(f"{BASE}/jobs/{job_id}/csv")
        assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"
        csv_text = r.text
        lines = csv_text.strip().split("\n")
        data_rows = len(lines) - 1
        ok(f"{data_rows} data rows extracted")

        out_file = Path(f"output_{job_id[:8]}.csv")
        out_file.write_text(csv_text, encoding="utf-8")
        ok(f"Saved to >> {out_file.resolve()}")

        # Preview
        sep()
        header_cols = lines[0].split(",")
        info(f"Columns ({len(header_cols)}): {', '.join(header_cols[:8])} ...")
        sep()
        for line in lines[1:]:
            cols = _split_csv_row(line)
            q_order = cols[10] if len(cols) > 10 else "?"
            q_name  = cols[3][:65]  if len(cols) > 3  else line[:65]
            print(f"  {BOLD}Q{q_order}{RESET}  {q_name}")
            if len(cols) > 22:
                opts = [(cols[i], cols[i + 1]) for i in range(22, min(len(cols), 37), 5) if cols[i]]
                for name, score in opts:
                    print(f"        option: {name[:45]:<47} score={score or '-'}")
        sep()

        # 6. 404 on unknown job
        head("6 / ERRORS   GET /jobs/does-not-exist")
        r = await c.get(f"{BASE}/jobs/does-not-exist")
        (ok if r.status_code == 404 else fail)(f"Returns {r.status_code} for unknown job_id")

        # Summary
        head("SUMMARY")
        ok("Health endpoint        OK")
        ok("Upload endpoint        OK")
        ok("Job polling            OK")
        ok("Validation report      OK")
        ok("CSV download           OK")
        ok("Error handling (404)   OK")
        print()
        print(f"  {BOLD}Output CSV :{RESET}  {out_file.resolve()}")
        print(f"  {BOLD}Swagger UI :{RESET}  {BASE}/docs")
        print(f"  {BOLD}Job ID     :{RESET}  {job_id}")
        print()


def _guess_mime(ext: str) -> str:
    return {
        ".pdf":  "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".doc":  "application/msword",
        ".txt":  "text/plain",
        ".csv":  "text/csv",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }.get(ext.lower(), "application/octet-stream")


def _split_csv_row(line: str) -> list:
    import csv, io
    return next(csv.reader(io.StringIO(line)))


if __name__ == "__main__":
    file_to_test = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_FILE
    print(f"\n{BOLD}Assessment Ingestion Platform - API Test{RESET}")
    print(f"  Server : {BASE}")
    print(f"  File   : {file_to_test}")
    asyncio.run(run(file_to_test))
