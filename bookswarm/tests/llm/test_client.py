import asyncio
from unittest.mock import patch

import pytest
from pydantic import BaseModel

from bookswarm.llm.client import LLMClient, LLMRateLimitError
from bookswarm.llm.provider import LLMProvider
from bookswarm.llm.schemas import LLMAPIError, LLMConfig, LLMJSONError


class OutputSchema(BaseModel):
    text: str


class FakeProvider(LLMProvider):
    def __init__(self) -> None:
        self.complete_calls: list[dict] = []
        self.complete_json_calls: list[dict] = []
        self._next_response = ""
        self._next_error: Exception | None = None
        self._persistent_error: Exception | None = None

    def set_response(self, text: str) -> None:
        self._next_response = text

    def set_error(self, error: Exception, persistent: bool = False) -> None:
        if persistent:
            self._persistent_error = error
        else:
            self._next_error = error

    def _get_error(self) -> Exception | None:
        if self._persistent_error:
            return self._persistent_error
        err = self._next_error
        self._next_error = None
        return err

    async def complete(self, **kwargs) -> str:
        self.complete_calls.append(kwargs)
        err = self._get_error()
        if err:
            raise err
        return self._next_response

    async def complete_json(self, **kwargs) -> BaseModel:
        self.complete_json_calls.append(kwargs)
        err = self._get_error()
        if err:
            raise err
        output_schema = kwargs["output_schema"]
        return output_schema.model_validate({"text": self._next_response})


@pytest.mark.asyncio
async def test_client_complete_calls_provider():
    provider = FakeProvider()
    provider.set_response("success")
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config, semaphore_limit=10)

    result = await client.complete(
        system="sys",
        messages=[{"role": "user", "content": "hello"}],
    )
    assert result == "success"
    assert len(provider.complete_calls) == 1
    assert provider.complete_calls[0]["model"] == "test-model"


@pytest.mark.asyncio
async def test_client_complete_json_returns_parsed():
    provider = FakeProvider()
    provider.set_response("hello json")
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)

    result = await client.complete_json(
        output_schema=OutputSchema,
        system="sys",
        messages=[{"role": "user", "content": "hi"}],
    )
    assert isinstance(result, OutputSchema)
    assert result.text == "hello json"


@pytest.mark.asyncio
async def test_retries_on_429_then_raises():
    provider = FakeProvider()
    provider.set_error(LLMAPIError("rate limited", status_code=429), persistent=True)
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config, semaphore_limit=10)

    with patch("asyncio.sleep", return_value=None):
        with pytest.raises(LLMRateLimitError):
            await client.complete(
                system="sys",
                messages=[{"role": "user", "content": "boom"}],
            )
    assert len(provider.complete_calls) == 5


@pytest.mark.asyncio
async def test_recovers_after_429_then_success():
    provider = FakeProvider()
    call_count = [0]

    async def flaky_complete(**kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            raise LLMAPIError("rate limited", status_code=429)
        return "recovered"

    provider.complete = flaky_complete  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config, semaphore_limit=10)

    with patch("asyncio.sleep", return_value=None):
        result = await client.complete(
            system="sys",
            messages=[{"role": "user", "content": "try"}],
        )
    assert result == "recovered"
    assert call_count[0] == 2


@pytest.mark.asyncio
async def test_complete_json_retries_on_json_error():
    provider = FakeProvider()
    call_count = [0]

    async def flaky_json(**kwargs):
        call_count[0] += 1
        if call_count[0] < 3:
            raise LLMJSONError("bad json", "raw...")
        return OutputSchema(text="finally")

    provider.complete_json = flaky_json  # type: ignore[method-assign]
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)

    with patch("asyncio.sleep", return_value=None):
        result = await client.complete_json(
            output_schema=OutputSchema,
            system="sys",
            messages=[{"role": "user", "content": "json please"}],
        )
    assert result.text == "finally"
    assert call_count[0] == 3


@pytest.mark.asyncio
async def test_json_error_exhausted_retries():
    provider = FakeProvider()
    provider.set_error(LLMJSONError("bad json", "raw..."), persistent=True)
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config)

    with patch("asyncio.sleep", return_value=None):
        with pytest.raises(LLMJSONError):
            await client.complete_json(
                output_schema=OutputSchema,
                system="sys",
                messages=[{"role": "user", "content": "json please"}],
            )
    assert len(provider.complete_json_calls) == 3


@pytest.mark.asyncio
async def test_semaphore_limits_concurrency():
    provider = FakeProvider()
    provider.set_response("ok")
    config = LLMConfig(model="test-model", api_key="k")
    client = LLMClient(provider, config, semaphore_limit=2)

    async def one_call(i: int) -> str:
        return await client.complete(
            system="sys",
            messages=[{"role": "user", "content": str(i)}],
        )

    results = await asyncio.gather(*(one_call(i) for i in range(5)))
    assert results == ["ok"] * 5
    assert len(provider.complete_calls) == 5
