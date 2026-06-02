import json
from unittest.mock import AsyncMock, patch

import pytest
from pydantic import BaseModel

from bookswarm.llm.provider import AnthropicProvider, _strip_fences
from bookswarm.llm.schemas import LLMAPIError, LLMJSONError


class FakeContent:
    def __init__(self, text: str):
        self.text = text


class FakeResponse:
    def __init__(self, text: str):
        self.content = [FakeContent(text)]


def _mock_create(return_value):
    return AsyncMock(return_value=return_value)


@pytest.mark.asyncio
async def test_complete_returns_text():
    provider = AnthropicProvider(api_key="test-key")
    fake_response = FakeResponse("Hello, world!")
    with patch.object(
        provider._client.messages, "create", _mock_create(fake_response)
    ):
        result = await provider.complete(
            model="claude-test",
            system="You are helpful.",
            messages=[{"role": "user", "content": "Hi"}],
        )
    assert result == "Hello, world!"


@pytest.mark.asyncio
async def test_complete_raises_llm_api_error():
    from anthropic import APIStatusError

    provider = AnthropicProvider(api_key="test-key")
    mock_resp = AsyncMock()
    mock_resp.status_code = 429
    err = APIStatusError("rate limited", response=mock_resp, body=None)
    with patch.object(
        provider._client.messages, "create", AsyncMock(side_effect=err)
    ):
        with pytest.raises(LLMAPIError) as exc_info:
            await provider.complete(
                model="claude-test",
                system="",
                messages=[{"role": "user", "content": "Hi"}],
            )
    assert exc_info.value.status_code == 429


class TestSchema(BaseModel):
    name: str
    value: int


@pytest.mark.asyncio
async def test_complete_json_parses_valid():
    provider = AnthropicProvider(api_key="test-key")
    payload = {"name": "test", "value": 42}
    fake_response = FakeResponse(json.dumps(payload))
    with patch.object(
        provider._client.messages, "create", _mock_create(fake_response)
    ):
        result = await provider.complete_json(
            model="claude-test",
            system="",
            messages=[{"role": "user", "content": "Output JSON"}],
            output_schema=TestSchema,
        )
    assert isinstance(result, TestSchema)
    assert result.name == "test"
    assert result.value == 42


@pytest.mark.asyncio
async def test_complete_json_strips_fences():
    provider = AnthropicProvider(api_key="test-key")
    payload = {"name": "fenced", "value": 7}
    fake_response = FakeResponse("```json\n" + json.dumps(payload) + "\n```")
    with patch.object(
        provider._client.messages, "create", _mock_create(fake_response)
    ):
        result = await provider.complete_json(
            model="claude-test",
            system="",
            messages=[{"role": "user", "content": "Output JSON"}],
            output_schema=TestSchema,
        )
    assert result.name == "fenced"


@pytest.mark.asyncio
async def test_complete_json_raises_on_malformed():
    provider = AnthropicProvider(api_key="test-key")
    fake_response = FakeResponse("not json at all")
    with patch.object(
        provider._client.messages, "create", _mock_create(fake_response)
    ):
        with pytest.raises(LLMJSONError) as exc_info:
            await provider.complete_json(
                model="claude-test",
                system="",
                messages=[{"role": "user", "content": "Output JSON"}],
                output_schema=TestSchema,
            )
    assert exc_info.value.raw_response == "not json at all"


def test_strip_fences_removes_json_fence():
    result = _strip_fences('```json\n{"a": 1}\n```')
    assert result == '{"a": 1}'


def test_strip_fences_preserves_plain_text():
    result = _strip_fences('{"a": 1}')
    assert result == '{"a": 1}'
