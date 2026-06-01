"""Quick end-to-end test: upload DOCX, poll until done, print CSV."""
import asyncio
import httpx

DOCX = "tests/fixtures/sample_wellness.docx"
BASE = "http://localhost:8000"


async def main():
    async with httpx.AsyncClient(timeout=30) as c:
        # Upload
        with open(DOCX, "rb") as f:
            r = await c.post(
                f"{BASE}/uploads",
                files={"file": ("sample_wellness.docx", f,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            )
        job_id = r.json()["job_id"]
        print(f"Uploaded -> job_id: {job_id}")

        # Poll
        status = {}
        for i in range(40):
            await asyncio.sleep(3)
            status = (await c.get(f"{BASE}/jobs/{job_id}")).json()
            print(f"  {(i+1)*3}s -> status={status['status']} stage={status.get('stage','')}")
            if status["status"] in ("completed", "failed"):
                break

        if status.get("error"):
            print("Pipeline error:", status["error"])
            return

        if status["status"] != "completed":
            print("Timed out waiting for job")
            return

        # Get validation report
        report = (await c.get(f"{BASE}/jobs/{job_id}/validation")).json()
        print(f"\nValidation: errors={report['error_count']} warnings={report['warning_count']}")

        # Download CSV
        csv_text = (await c.get(f"{BASE}/jobs/{job_id}/csv")).text
        lines = csv_text.strip().split("\n")
        print(f"\nCSV: {len(lines)-1} data rows")
        print("=" * 80)
        for line in lines[:6]:   # header + first 5 rows
            print(line[:160])
        print("=" * 80)
        print(f"\nFull CSV saved: run  curl {BASE}/jobs/{job_id}/csv -o output.csv")


if __name__ == "__main__":
    asyncio.run(main())
