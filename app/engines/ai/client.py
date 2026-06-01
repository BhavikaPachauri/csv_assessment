"""
Multi-provider LLM client.

Switch via LLM_PROVIDER in .env:
  - "gemini"    → Google Gemini 1.5 Flash (FREE, best quality, recommended)
  - "groq"      → Groq + Llama-3.1-70B (FREE, very fast)
  - "ollama"    → Ollama local (FREE, fully offline, needs GPU/CPU)
  - "anthropic" → Anthropic Claude (paid, highest quality)

All providers implement the same interface:
  structured(system, user, schema) → BaseModel
  complete(system, user)           → str
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Type

from pydantic import BaseModel

from app.core.config import settings
from app.core.logging import get_logger
from app.core.retry import build_llm_retry

log = get_logger(__name__)


# ---------------------------------------------------------------------------
# Gemini schema cleaner
# Pydantic model_json_schema() emits fields Gemini rejects: default, title,
# $defs, anyOf, $ref. This function produces a Gemini-compatible schema dict.
# ---------------------------------------------------------------------------

_GEMINI_ALLOWED = {"type", "description", "properties", "required", "items", "enum", "nullable", "format"}


def _clean_for_gemini(schema: dict, defs: dict | None = None) -> dict:
    """
    Produce a Gemini-compatible schema from a Pydantic JSON schema.
    Gemini protos.Schema only supports a small whitelist of fields.
    Unsupported: default, title, minimum, maximum, $ref, $defs, anyOf, etc.
    """
    if defs is None:
        defs = schema.get("$defs", {})

    # Resolve $ref inline before processing
    if "$ref" in schema:
        ref_name = schema["$ref"].split("/")[-1]
        resolved = defs.get(ref_name, {})
        return _clean_for_gemini(resolved, defs)

    # Handle anyOf (Pydantic uses it for Optional[T] and Union types)
    if "anyOf" in schema:
        non_null = [s for s in schema["anyOf"] if not (isinstance(s, dict) and s.get("type") == "null")]
        if non_null:
            inner = _clean_for_gemini(non_null[0], defs)
            inner["nullable"] = True
            return inner
        return {"type": "string", "nullable": True}  # fallback

    result: dict = {}
    for key, value in schema.items():
        if key not in _GEMINI_ALLOWED:
            continue  # whitelist — drop everything else
        if key == "properties" and isinstance(value, dict):
            result[key] = {k: _clean_for_gemini(v, defs) for k, v in value.items()}
        elif key == "items" and isinstance(value, dict):
            result[key] = _clean_for_gemini(value, defs)
        else:
            result[key] = value

    return result


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------

class BaseLLMClient(ABC):
    @abstractmethod
    async def structured(
        self,
        system: str,
        user: str,
        schema: Type[BaseModel],
        use_fast_model: bool = False,
    ) -> BaseModel:
        ...

    @abstractmethod
    async def complete(self, system: str, user: str, use_fast_model: bool = False) -> str:
        ...


# ---------------------------------------------------------------------------
# Google Gemini (FREE — get key at https://aistudio.google.com)
# ---------------------------------------------------------------------------

class GeminiLLMClient(BaseLLMClient):
    """
    Uses google-generativeai SDK.
    FREE tier: 15 req/min, 1 million tokens/day, 1500 req/day.
    response_schema forces structured JSON output natively.
    """

    def __init__(self) -> None:
        import google.generativeai as genai
        genai.configure(api_key=settings.google_api_key)
        self._genai = genai

    async def structured(
        self,
        system: str,
        user: str,
        schema: Type[BaseModel],
        use_fast_model: bool = False,
    ) -> BaseModel:
        model_name = settings.llm_model_fast if use_fast_model else settings.llm_model_primary

        clean_schema = _clean_for_gemini(schema.model_json_schema())

        async for attempt in build_llm_retry(settings.pipeline_retry_attempts):
            with attempt:
                model = self._genai.GenerativeModel(
                    model_name=model_name,
                    system_instruction=system,
                    generation_config=self._genai.GenerationConfig(
                        response_mime_type="application/json",
                        response_schema=clean_schema,
                    ),
                )
                response = await model.generate_content_async(user)

        return schema.model_validate_json(response.text)

    async def complete(self, system: str, user: str, use_fast_model: bool = False) -> str:
        model_name = settings.llm_model_fast if use_fast_model else settings.llm_model_primary

        async for attempt in build_llm_retry(settings.pipeline_retry_attempts):
            with attempt:
                model = self._genai.GenerativeModel(
                    model_name=model_name,
                    system_instruction=system,
                )
                response = await model.generate_content_async(user)

        return response.text or ""


# ---------------------------------------------------------------------------
# Groq (FREE — get key at https://console.groq.com)
# ---------------------------------------------------------------------------

class GroqLLMClient(BaseLLMClient):
    """
    Uses Groq's OpenAI-compatible API.
    FREE tier: generous rate limits on Llama-3.1-70B and Mixtral.
    No native schema enforcement — we pass the schema as instructions and parse.
    """

    def __init__(self) -> None:
        from groq import AsyncGroq
        self._client = AsyncGroq(api_key=settings.groq_api_key)

    async def structured(
        self,
        system: str,
        user: str,
        schema: Type[BaseModel],
        use_fast_model: bool = False,
    ) -> BaseModel:
        model_name = settings.llm_model_fast if use_fast_model else settings.llm_model_primary
        schema_desc = json.dumps(schema.model_json_schema(), indent=2)
        enhanced_user = (
            f"{user}\n\n"
            f"You MUST respond with valid JSON that conforms EXACTLY to this schema:\n"
            f"```json\n{schema_desc}\n```\n"
            f"Return only the JSON object, no markdown fences, no extra text."
        )

        async for attempt in build_llm_retry(settings.pipeline_retry_attempts):
            with attempt:
                response = await self._client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": enhanced_user},
                    ],
                    response_format={"type": "json_object"},
                    timeout=settings.llm_timeout_s,
                )

        raw = response.choices[0].message.content or "{}"
        return schema.model_validate_json(raw)

    async def complete(self, system: str, user: str, use_fast_model: bool = False) -> str:
        model_name = settings.llm_model_fast if use_fast_model else settings.llm_model_primary

        async for attempt in build_llm_retry(settings.pipeline_retry_attempts):
            with attempt:
                response = await self._client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    timeout=settings.llm_timeout_s,
                )
        return response.choices[0].message.content or ""


# ---------------------------------------------------------------------------
# Ollama (FULLY LOCAL — install from https://ollama.com, no API key)
# ---------------------------------------------------------------------------

class OllamaLLMClient(BaseLLMClient):
    """
    Uses Ollama's OpenAI-compatible local endpoint.
    Completely free and offline. Quality depends on model pulled.
    Recommended: ollama pull llama3.2  (small, fast)
                 ollama pull mistral   (good quality)
    """

    def __init__(self) -> None:
        pass  # no client init needed; uses httpx

    async def structured(
        self,
        system: str,
        user: str,
        schema: Type[BaseModel],
        use_fast_model: bool = False,
    ) -> BaseModel:
        import httpx

        model_name = settings.llm_model_fast if use_fast_model else settings.llm_model_primary
        schema_desc = json.dumps(schema.model_json_schema(), indent=2)
        enhanced_user = (
            f"{user}\n\n"
            f"Respond ONLY with a JSON object conforming to this schema:\n{schema_desc}"
        )

        async for attempt in build_llm_retry(settings.pipeline_retry_attempts):
            with attempt:
                async with httpx.AsyncClient(timeout=settings.llm_timeout_s) as client:
                    response = await client.post(
                        f"{settings.ollama_base_url}/api/chat",
                        json={
                            "model": model_name,
                            "messages": [
                                {"role": "system", "content": system},
                                {"role": "user", "content": enhanced_user},
                            ],
                            "format": "json",
                            "stream": False,
                        },
                    )
                    response.raise_for_status()
                    data = response.json()

        raw = data["message"]["content"]
        return schema.model_validate_json(raw)

    async def complete(self, system: str, user: str, use_fast_model: bool = False) -> str:
        import httpx

        model_name = settings.llm_model_fast if use_fast_model else settings.llm_model_primary

        async for attempt in build_llm_retry(settings.pipeline_retry_attempts):
            with attempt:
                async with httpx.AsyncClient(timeout=settings.llm_timeout_s) as client:
                    response = await client.post(
                        f"{settings.ollama_base_url}/api/chat",
                        json={
                            "model": model_name,
                            "messages": [
                                {"role": "system", "content": system},
                                {"role": "user", "content": user},
                            ],
                            "stream": False,
                        },
                    )
                    response.raise_for_status()
        return response.json()["message"]["content"]


# ---------------------------------------------------------------------------
# Anthropic Claude (paid, kept for reference / future upgrade)
# ---------------------------------------------------------------------------

class AnthropicLLMClient(BaseLLMClient):
    def __init__(self) -> None:
        import anthropic
        self._client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def structured(
        self,
        system: str,
        user: str,
        schema: Type[BaseModel],
        use_fast_model: bool = False,
    ) -> BaseModel:
        model = settings.llm_model_fast if use_fast_model else settings.llm_model_primary
        tool_name = schema.__name__

        async for attempt in build_llm_retry(settings.pipeline_retry_attempts):
            with attempt:
                response = await self._client.messages.create(
                    model=model,
                    max_tokens=settings.llm_max_tokens,
                    system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                    messages=[{"role": "user", "content": user}],
                    tools=[{
                        "name": tool_name,
                        "description": f"Return structured {tool_name}",
                        "input_schema": schema.model_json_schema(),
                    }],
                    tool_choice={"type": "tool", "name": tool_name},
                    timeout=settings.llm_timeout_s,
                )

        for block in response.content:
            if block.type == "tool_use" and block.name == tool_name:
                return schema.model_validate(block.input)
        raise ValueError("Anthropic did not return tool_use block")

    async def complete(self, system: str, user: str, use_fast_model: bool = False) -> str:
        model = settings.llm_model_fast if use_fast_model else settings.llm_model_primary

        async for attempt in build_llm_retry(settings.pipeline_retry_attempts):
            with attempt:
                response = await self._client.messages.create(
                    model=model,
                    max_tokens=512,
                    system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                    messages=[{"role": "user", "content": user}],
                    timeout=settings.llm_timeout_s,
                )
        return response.content[0].text if response.content else ""


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

_client: BaseLLMClient | None = None


def get_llm_client() -> BaseLLMClient:
    global _client
    if _client is not None:
        return _client

    provider = settings.llm_provider.lower()
    if provider == "gemini":
        _client = GeminiLLMClient()
    elif provider == "groq":
        _client = GroqLLMClient()
    elif provider == "ollama":
        _client = OllamaLLMClient()
    elif provider == "anthropic":
        _client = AnthropicLLMClient()
    else:
        raise ValueError(
            f"Unknown LLM_PROVIDER='{provider}'. "
            f"Choose: gemini | groq | ollama | anthropic"
        )

    log.info("llm.client_initialized", provider=provider)
    return _client
