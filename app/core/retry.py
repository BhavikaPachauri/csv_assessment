import asyncio
from collections.abc import Callable
from typing import Any, TypeVar

from tenacity import (
    AsyncRetrying,
    RetryError,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.logging import get_logger

log = get_logger(__name__)

T = TypeVar("T")


def build_llm_retry(attempts: int = 3) -> AsyncRetrying:
    """Retry policy for LLM API calls — exponential back-off, 3 attempts."""
    return AsyncRetrying(
        stop=stop_after_attempt(attempts),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((Exception,)),
        reraise=True,
    )


async def retry_async(
    fn: Callable[..., Any],
    *args: Any,
    attempts: int = 3,
    reraise: bool = True,
    **kwargs: Any,
) -> Any:
    """Generic async retry wrapper with exponential back-off."""
    async for attempt in build_llm_retry(attempts):
        with attempt:
            try:
                return await fn(*args, **kwargs)
            except Exception as exc:
                log.warning(
                    "retry_attempt_failed",
                    fn=fn.__name__,
                    attempt=attempt.retry_state.attempt_number,
                    error=str(exc),
                )
                raise
    return None
