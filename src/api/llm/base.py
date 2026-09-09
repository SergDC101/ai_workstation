from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
import numpy as np
from pydantic import BaseModel

class LLMResponse(BaseModel):
    """Класс для хранения ответа от LLM"""
    text: str
    tokens_used: int
    model: str
    raw_response: Optional[Dict[str, Any]] = None

class BaseLLMProvider(ABC):
    """Абстрактный класс для всех LLM провайдеров"""

    def __init__(self, provider_name: str):
        self.provider_name = provider_name

    @abstractmethod
    def generate(
            self,
            prompt: str,
            model: str,
            context: str = "",
            system_prompt: str = "",
            temperature: float = 0.3,
            max_tokens: int = 500,
            **kwargs
    ) -> LLMResponse:
        """Генерация ответа от LLM."""
        pass

    # @abstractmethod
    # def get_embedding(
    #         self,
    #         text: str,
    #         vector_size: int,
    #         model: Optional[str] = None,
    #         **kwargs
    # ) -> List[float]:
    #     """Получение эмбеддинга для текста."""
    #     pass

    @abstractmethod
    def get_embeddings(
            self,
            texts: List[str],
            vector_size: int,
            model: Optional[str] = None,
            **kwargs
    ) -> List[List[float]]:
        """Получение эмбеддингов для списка текстов."""
        pass

    def _build_prompt(
            self,
            prompt: str,
            context: str = "",
            system_prompt: str = ""
    ) -> str:
        """Формирует полный промпт с контекстом и системным промптом"""
        parts = []
        if system_prompt:
            parts.append(f"System: {system_prompt}")

        if context:
            parts.append(f"Context: {context}")

        parts.append(f"Question: {prompt}")
        parts.append("Answer:")

        return "\n\n".join(parts)

    def get_provider_name(self) -> str:
        """Получить название провайдера"""
        return self.provider_name
