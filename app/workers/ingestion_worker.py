"""
In-process async worker for Phase 1.

Uses asyncio.create_task — no Celery/Redis dependency.
The job state lives in MySQL so tasks survive process inspection even if
they can't survive restarts (acceptable for Phase 1 local dev).

When to graduate: when you need > 1 worker process or job durability across
restarts. At that point, replace run_ingestion_job with an Arq task.
"""
from __future__ import annotations

import asyncio
import threading

import structlog

from app.core.logging import get_logger
from app.db.session import AsyncSessionLocal
from app.services.ingestion_service import IngestionService

log = get_logger(__name__)


async def run_ingestion_job(job_public_id: str) -> None:
    """
    Entry point for background ingestion.
    Gets its own DB session — completely isolated from the request lifecycle.
    """
    structlog.contextvars.bind_contextvars(job_id=job_public_id)
    log.info("worker.started", job_id=job_public_id)

    async with AsyncSessionLocal() as db:
        service = IngestionService(db)
        try:
            await service.run(job_public_id)
        except Exception as exc:
            log.exception("worker.unhandled_error", job_id=job_public_id, error=str(exc))
        finally:
            structlog.contextvars.unbind_contextvars("job_id")


def dispatch(job_public_id: str) -> asyncio.Task:
    """
    Fire-and-forget: enqueue the job without blocking the HTTP response.
    The caller should not await the returned task.
    """
    task = asyncio.create_task(
        run_ingestion_job(job_public_id),
        name=f"ingest-{job_public_id}",
    )

    def _on_done(t: asyncio.Task) -> None:
        exc = t.exception()
        if exc:
            log.error("worker.task_exception", job_id=job_public_id, error=str(exc))

    task.add_done_callback(_on_done)
    return task


def dispatch_threaded(job_public_id: str, replay: bool = False) -> threading.Thread:
    """
    Local-dev fallback dispatcher (used for replay endpoint).
    Runs the async worker in its own thread with a fresh event loop.
    Primary uploads use FastAPI BackgroundTasks instead.
    """
    async def _coro() -> None:
        async with AsyncSessionLocal() as db:
            service = IngestionService(db)
            if replay:
                await service.replay_from_ir(job_public_id)
            else:
                await service.run(job_public_id)

    def _run() -> None:
        try:
            asyncio.run(_coro())
        except Exception as exc:
            log.exception("worker.thread_unhandled_error", job_id=job_public_id, error=str(exc))

    thread = threading.Thread(target=_run, name=f"ingest-{job_public_id}", daemon=True)
    thread.start()
    return thread
