import json
import re
from abc import ABC, abstractmethod

from anthropic import APIStatusError, AsyncAnthropic
from pydantic import BaseModel

from bookswarm.llm.schemas import LLMAPIError, LLMJSONError


class LLMProvider(ABC):
    @abstractmethod
    async def complete(
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str: ...

    @abstractmethod
    async def complete_json(
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        output_schema: type[BaseModel],
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> BaseModel: ...


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, base_url: str | None = None) -> None:
        kwargs: dict = {"api_key": api_key}
        if base_url is not None:
            kwargs["base_url"] = base_url
        self._client = AsyncAnthropic(**kwargs)

    async def complete(
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        try:
            response = await self._client.messages.create(
                model=model,
                system=system,
                messages=messages,  # type: ignore[arg-type]
                max_tokens=max_tokens,
                temperature=temperature,
            )
        except APIStatusError as exc:
            raise LLMAPIError(str(exc), exc.status_code) from exc
        for block in response.content:
            if hasattr(block, "text"):
                return block.text
        return response.content[0].text  # fallback

    async def complete_json(
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        output_schema: type[BaseModel],
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> BaseModel:
        text = await self.complete(
            model=model,
            system=system,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        cleaned = _strip_fences(text)
        try:
            data = json.loads(cleaned)
            return output_schema.model_validate(data)
        except (json.JSONDecodeError, ValueError) as exc:
            raise LLMJSONError(str(exc), text) from exc


class DeepSeekProvider(LLMProvider):
    def __init__(self, api_key: str) -> None:
        from openai import AsyncOpenAI
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com/v1",
        )

    async def complete(
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        openai_messages: list[dict[str, str]] = []
        if system:
            openai_messages.append({"role": "system", "content": system})
        openai_messages.extend(messages)

        response = await self._client.chat.completions.create(
            model=model,
            messages=openai_messages,  # type: ignore[arg-type]
            max_tokens=max_tokens,
            temperature=temperature,
        )
        content = response.choices[0].message.content
        return content if content is not None else ""

    async def complete_json(
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        output_schema: type[BaseModel],
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> BaseModel:
        text = await self.complete(
            model=model,
            system=system,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        cleaned = _strip_fences(text)
        try:
            data = json.loads(cleaned)
            return output_schema.model_validate(data)
        except (json.JSONDecodeError, ValueError) as exc:
            raise LLMJSONError(str(exc), text) from exc


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()
