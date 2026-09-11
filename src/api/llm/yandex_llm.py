import requests
import numpy as np
from typing import List, Optional, Dict, Any

from pydantic import BaseModel

from src.api.llm.base import BaseLLMProvider, LLMResponse
from src.config import YANDEX_API_KEY, YANDEX_PROJECT_ID, YANDEX_URL




class YandexProvider(BaseLLMProvider):
    """Класс для работы с Yandex LLM API"""

    def __init__(self):
        super().__init__("Yandex")
        self.api_key = YANDEX_API_KEY
        self.folder_id = YANDEX_PROJECT_ID
        self.base_url = YANDEX_URL

        self.generation_url = f"{self.base_url}/v1/responses"
        self.embed_url = f"{self.base_url}:443/foundationModels/v1/textEmbedding"

        # URI для эмбеддингов
        self.doc_uri = f"emb://{self.folder_id}/text-embeddings-v2-doc"

    def generate(
            self,
            prompt: str,
            model: str,
            history: List[Dict[str, str]] = None,
            context: str = "",
            system_prompt: str = "",
            temperature: float = 0.3,
            max_tokens: int = 500,
            **kwargs
    ) -> LLMResponse:
        """Генерация ответа от LLM."""

        full_prompt = self._build_prompt(system_prompt, context)

        payload = {
            "model": f"gpt://{self.folder_id}/{model}/latest",
            "instructions": full_prompt,
            "input": history,
            "temperature": temperature,
            "max_output_tokens": max_tokens,
            **kwargs
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Api-Key {self.api_key}",
            "OpenAI-Project": self.folder_id
        }
        print(payload)
        response = requests.post(
            self.generation_url,
            json=payload,
            headers=headers
        )
        print(response.text)
        response.raise_for_status()
        data = response.json()

        # Извлекаем текст ответа
        answer_text = data.get("output", {})[0].get("content", {})[0].get("text", "")

        return LLMResponse(
            text=answer_text,
            tokens_used=data.get("usage", {}).get("total_tokens", 0),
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
        """
        Получение эмбеддинга для текста.
        """

        payload = {
            "modelUri": self.doc_uri,
            "text": texts,
            "dim": vector_size
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "x-folder-id": self.folder_id
        }

        response = requests.post(
            self.embed_url,
            json=payload,
            headers=headers
        )
        response.raise_for_status()
        data = response.json()

        return data.get("embedding", [])





