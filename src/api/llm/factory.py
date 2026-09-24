from typing import Dict

from src.api.llm.base import BaseLLMProvider
from src.api.llm.ollama_llm import OllamaProvider
from src.api.llm.yandex_llm import YandexProvider



class LLMProviderFactory:
    """Фабрика для создания провайдеров LLM"""

    _providers: Dict[str, BaseLLMProvider] = {}

    @classmethod
    def get_provider(cls, provider_name: str) -> BaseLLMProvider:
        """Получить экземпляр провайдера по имени"""
        provider_name = provider_name.lower()

        if provider_name not in cls._providers:
            if provider_name == "yandex":
                cls._providers[provider_name] = YandexProvider()
            elif provider_name == "ollama":
                cls._providers[provider_name] = OllamaProvider()
            else:
                raise ValueError(f"Unknown provider: {provider_name}")

        return cls._providers[provider_name]

