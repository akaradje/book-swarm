from bookswarm.config.settings import settings
from bookswarm.llm.client import LLMClient
from bookswarm.llm.provider import AnthropicProvider, DeepSeekProvider, LLMProvider
from bookswarm.llm.schemas import LLMConfig


def _create_provider(role: str) -> tuple[LLMProvider, LLMConfig]:
    if settings.llm_provider == "deepseek":
        api_key = settings.deepseek_api_key
        model = (
            settings.deepseek_worker_model
            if role == "worker"
            else settings.deepseek_critic_model
        )
        provider = DeepSeekProvider(api_key=api_key)
    else:
        if role == "worker":
            api_key = settings.worker_api_key or settings.anthropic_api_key
        else:
            api_key = settings.critic_api_key or settings.anthropic_api_key
        model = "claude-sonnet-4-6"
        provider = AnthropicProvider(api_key=api_key)
    config = LLMConfig(model=model, api_key=api_key)
    return provider, config


def create_llm_client(role: str = "worker") -> LLMClient:
    provider, config = _create_provider(role)
    return LLMClient(provider, config, semaphore_limit=settings.max_parallel_workers)
