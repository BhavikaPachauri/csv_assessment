#!/usr/bin/env python
"""
Replay pipeline stages 3–5 (map → validate → export) from stored IR.
Does NOT re-call the LLM. Use this when you change mapper/validator logic.

Usage:
    python scripts/replay_job.py <job_public_id>
"""
import asyncio
import sys


async def main(job_id: str):
    from app.db.session import AsyncSessionLocal
    from app.services.ingestion_service import IngestionService

    print(f"Replaying job {job_id} from stored IR...")
    async with AsyncSessionLocal() as db:
        service = IngestionService(db)
        await service.replay_from_ir(job_id)
    print("Done. Check /jobs/{job_id} for status.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/replay_job.py <job_public_id>")
        sys.exit(1)
    asyncio.run(main(sys.argv[1]))
