import os
from typing import List
import requests

from src.api.llm.base import BaseLLMProvider, LLMResponse
from src.config import OLLAMA_URL


class OllamaProvider(BaseLLMProvider):
    """Провайдер для работы с Ollama API"""

    def __init__(self):
        super().__init__("Ollama")
        self.base_url = OLLAMA_URL
        self.generate_url = f"{self.base_url}/api/generate"
        self.embed_url = f"{self.base_url}/api/embeddings"

    def generate(
            self,
            prompt: str,
            model: str,
            history: str,
            context: str = "",
            system_prompt: str = "",
            temperature: float = 0.3,
            max_tokes: int = 500,
            **kwargs
    ) -> LLMResponse:
        """Генерация ответа от Ollama"""
        full_prompt = self._build_prompt(prompt, history, context, system_prompt)

        payload = {
            "model": model,
            "prompt": full_prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokes,
            },
            **kwargs
        }

        response = requests.post(self.generate_url, json=payload)
        response.raise_for_status()
        data = response.json()

        return LLMResponse(
            text=data.get("response", ""),
            tokens_used=data.get("eval_count", 0),
            model=model,
            raw_response=data
        )

    def get_embeddings(
            self,
            texts: str,
            model: str,
            **kwargs
    ) -> List[float]:
        """Получение эмбеддинга от Ollama"""

        payload = {
            "model": model,
            "prompt": text,
            **kwargs
        }

        response = requests.post(self.embed_url, json=payload)
        response.raise_for_status()
        data = response.json()

        return data.get("embedding", [])

