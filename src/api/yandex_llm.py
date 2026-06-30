import requests
import numpy as np
from typing import List, Optional, Dict, Any

from mammoth.documents import document
from pydantic import BaseModel

from src.config import YANDEX_API_KEY, YANDEX_PROJECT_ID, YANDEX_URL


class LLMResponse(BaseModel):
    """Класс для хранения ответа от LLM"""
    text: str
    tokens_used: int
    model: str
    raw_response: Dict[str, Any]


class YandexLLM:
    """Класс для работы с Yandex LLM API (генерация текста и эмбеддинги)"""

    def __init__(self):
        self.api_key = YANDEX_API_KEY
        self.folder_id = YANDEX_PROJECT_ID
        self.base_url = YANDEX_URL

        self.generation_url = f"{self.base_url}/v1/responses"
        self.embed_url = f"{self.base_url}:443/foundationModels/v1/textEmbedding"

        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "x-folder-id": self.folder_id
        }

        # URI для эмбеддингов
        self.doc_uri = f"emb://{self.folder_id}/text-search-doc/latest"
        self.query_uri = f"emb://{self.folder_id}/text-search-query/latest"

    def generate(
            self,
            prompt: str,
            model: str = None,
            instructions: str = "",
            temperature: float = 0.3,
            max_tokens: int = 500,
            **kwargs
    ) -> LLMResponse:
        """
       Генерация ответа от LLM.

       Args:
           prompt: Текст запроса
           model: Модель (по умолчанию gpt://{folder_id}/aliceai-llm/latest)
           instructions: Инструкции для модели
           temperature: Температура генерации (0.0 - 1.0)
           max_tokens: Максимальное количество токенов в ответе
           **kwargs: Дополнительные параметры для API

       Returns:
           LLMResponse с текстом ответа и метаданными
       """

        if model is None:
            model = f"gpt://{self.folder_id}/aliceai-llm/latest"

        payload = {
            "model": model,
            "instructions": instructions,
            "input": prompt,
            "temperature": temperature,
            "max_output_tokens": max_tokens,
            **kwargs
        }

        response = requests.post(
            self.generation_url,
            json=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "OpenAI-Project": self.folder_id
            }
        )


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

    def get_embedding(
            self,
            text: str,
            text_type: str = "doc",
            model_uri: Optional[str] = None
    ) -> np.ndarray:
        """
        Получение эмбеддинга для текста.

        Args:
            text: Текст для векторизации
            text_type: Тип текста ("doc" для документов, "query" для запросов)
            model_uri: URI модели (если None, используется стандартный)

        Returns:
            numpy array с эмбеддингом
        """
        if model_uri is None:
            model_uri = self.doc_uri if text_type == "doc" else self.query_uri

        payload = {
            "modelUri": model_uri,
            "text": text
        }

        response = requests.post(
            self.embed_url,
            json=payload,
            headers=self.headers
        )

        response.raise_for_status()
        embedding = response.json()["embedding"]

        return np.array(embedding)

    def get_embeddings(
            self,
            texts: List[str],
            text_type: str = "doc"
    ) -> List[np.ndarray]:
        """
                Получение эмбеддингов для списка текстов.

                Args:
                    texts: Список текстов
                    text_type: Тип текста ("doc" или "query")

                Returns:
                    Список numpy array с эмбеддингами
                """
        return [self.get_embedding(text, text_type) for text in texts]


# Пример использования
if __name__ == '__main__':
    # Инициализация клиента (переменные окружения должны быть установлены)
    llm = YandexLLM()

    # # Генерация текста
    # response = llm.generate(
    #     prompt="Что такое нейронные сети?",
    #     temperature=0.7,
    #     max_tokens=300
    # )
    # print(f"Ответ: {response.text}")
    # print(f"Использовано токенов: {response.tokens_used}")

    # Получение эмбеддингов
    # documents = [
    #     "Python - это язык программирования высокого уровня",
    #     "Нейронные сети используются в глубоком обучении",
    #     "Кошки - популярное домашнее животное"
    # ]

    # doc_embeddings = llm.get_embeddings(documents)
    query_embedding = llm.get_embedding("Расскажи о машинном обучении")

    print(f"Размерность эмбеддинга: {query_embedding}")


