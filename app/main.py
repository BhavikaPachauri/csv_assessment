from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from app.core.config import settings
from app.core.errors import AppError
from app.core.logging import configure_logging, get_logger
from app.api.routes import health, uploads, jobs

configure_logging(settings.app_log_level)
log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("app.startup", env=settings.app_env)
    # Ensure storage directories exist
    (settings.storage_path / "uploads").mkdir(parents=True, exist_ok=True)
    (settings.storage_path / "ocr_cache").mkdir(parents=True, exist_ok=True)
    (settings.storage_path / "outputs").mkdir(parents=True, exist_ok=True)
    yield
    log.info("app.shutdown")


app = FastAPI(
    title="Assessment Document Ingestion Platform",
    description="Ingests PDF/DOCX/TXT/CSV/XLSX documents and produces structured assessment CSVs.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten when exposing beyond localhost
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=exc.to_dict())


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    log.exception("unhandled_exception", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=500,
        content={"error_code": "INTERNAL_ERROR", "message": "An unexpected error occurred"},
    )


app.include_router(health.router)
app.include_router(uploads.router)
app.include_router(jobs.router)
