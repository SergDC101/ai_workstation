from typing import List, Dict

from src.api.llm.base import LLMResponse
from src.api.llm.factory import LLMProviderFactory


class LLMService:
    """Сервис для работы с LLM"""

    async def generate_response(
            self,
            prompt: str,
            provider_name: str,
            model: str,
            history: List[Dict[str, str]] = None,
            context: str = "",
            system_prompt: str = "",
            temperature: float = 0.3,
            max_tokens: int = 500,
            **kwargs
    ) -> LLMResponse:
        """Сгенерировать ответ через указанного провайдера и модель"""
        provider = LLMProviderFactory.get_provider(provider_name)
        return await provider.generate(
            prompt=prompt,
            model=model,
            history=history,
            context=context,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )

    def create_embedding(
            self,
            text:str,
            provider_name: str,
            model: str,
            **kwargs
    ) -> List[float]:
        """Создать эмбеддинг через указанного провайдера и модель"""
        provider = LLMProviderFactory.get_provider(provider_name)
        return provider.get_embedding(text=text, model=model, **kwargs)

    def create_embeddings(
            self,
            texts: List[str],
            provider_name: str,
            model: str,
            **kwargs
    ) -> List[List[float]]:
        """Создать эмбеддинги для списка текстов"""
        provider = LLMProviderFactory.get_provider(provider_name)
        return provider.get_embeddings(texts=texts, model=model, **kwargs)