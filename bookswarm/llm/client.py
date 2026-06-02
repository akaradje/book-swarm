import asyncio
from typing import Optional

from pydantic import BaseModel

from bookswarm.llm.provider import LLMProvider
from bookswarm.llm.schemas import LLMAPIError, LLMConfig, LLMJSONError


class LLMRateLimitError(Exception):
    pass


class LLMClient:
    def __init__(
        self,
        provider: LLMProvider,
        config: LLMConfig,
        semaphore_limit: int = 50,
    ) -> None:
        self._provider = provider
        self._config = config
        self._semaphore = asyncio.Semaphore(semaphore_limit)

    async def complete(
        self,
        *,
        system: str = "",
        messages: Optional[list[dict[str, str]]] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> str:
        max_tokens = max_tokens or self._config.max_tokens
        temperature = temperature if temperature is not None else self._config.temperature
        messages = messages or []

        async with self._semaphore:
            return await self._complete_with_backoff(
                system=system,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )

    async def complete_json(
        self,
        *,
        output_schema: type[BaseModel],
        system: str = "",
        messages: Optional[list[dict[str, str]]] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> BaseModel:
        max_tokens = max_tokens or self._config.max_tokens
        temperature = temperature if temperature is not None else self._config.temperature
        messages = messages or []

        async with self._semaphore:
            for attempt in range(3):
                try:
                    return await self._provider.complete_json(
                        model=self._config.model,
                        system=system,
                        messages=messages,
                        output_schema=output_schema,
                        max_tokens=max_tokens,
                        temperature=temperature,
                    )
                except LLMJSONError:
                    if attempt == 2:
                        raise
                    await asyncio.sleep(0.5)

    async def _complete_with_backoff(
        self,
        *,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int,
        temperature: float,
    ) -> str:
        last_exc: Optional[Exception] = None
        for attempt in range(5):
            try:
                return await self._provider.complete(
                    model=self._config.model,
                    system=system,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
            except LLMAPIError as exc:
                last_exc = exc
                if exc.status_code == 429 and attempt < 4:
                    delay = min(2**attempt, 60)
                    await asyncio.sleep(delay)
                    continue
                if exc.status_code >= 500 and attempt < 1:
                    await asyncio.sleep(1)
                    continue
                if exc.status_code != 429 and exc.status_code < 500:
                    raise
                # 429 or 5xx on last attempt: let loop exit → LLMRateLimitError
        raise LLMRateLimitError(
            f"Rate limit exhausted after 5 retries: {last_exc}"
        ) from last_exc
