import os
from typing import List, Dict, Optional
import requests

from src.api.llm.base import BaseLLMProvider, LLMResponse
from src.config import OLLAMA_URL


class OllamaProvider(BaseLLMProvider):
    """Провайдер для работы с Ollama API"""

    def __init__(self):
        super().__init__("Ollama")
        self.base_url = OLLAMA_URL
        self.generate_url = f"{self.base_url}/api/chat"
        self.embed_url = f"{self.base_url}/api/embeddings"

    def generate(
            self,
            prompt: str,
            model: str,
            history: List[Dict[str, str]] = None,
            context: str = "",
            system_prompt: str = "",
            temperature: float = 0.3,
            max_tokes: int = 500,
            **kwargs
    ) -> LLMResponse:
        """Генерация ответа от Ollama"""
        full_prompt = self._build_prompt(system_prompt, context)
        full_history = [{"role": "system", "content": full_prompt}] + history
        print(full_history)
        payload = {
            "model": model,
            "stream": False,
            "messages": full_history,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokes,
            },
            **kwargs
        }

        response = requests.post(self.generate_url, json=payload)
        print(response.text)
        response.raise_for_status()
        data = response.json()

        return LLMResponse(
            text=data.get("message", "").get("content", ""),
            tokens_used=data.get("eval_count", 0),
            model=model,
            raw_response=data
        )

    def get_embeddings(
            self,
            texts: str,
            vector_size: int = 768,
            text_type: str = "doc",
            model: Optional[str] = None
    ) -> List[float]:
        """Получение эмбеддинга от Ollama"""

        payload = {
            "model": model,
            "input": texts,
            "dimensions": vector_size
        }

        response = requests.post(self.embed_url, json=payload)
        response.raise_for_status()
        data = response.json()

        return data.get("embedding", [])

