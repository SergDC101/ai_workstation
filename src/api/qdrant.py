import uuid
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass

from fastapi import HTTPException
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct
)
from starlette import status

from src.config import QDRANT_HOST, QDRANT_PORT


@dataclass
class SearchResult:
    """Датакласс для результатов поиска"""
    id: Union[int, str]
    score: float
    payload: Dict[str, Any]
    vector: Optional[List[float]] = None


class QdrantManager:
    """
        Менеджер для работы с векторной базой Qdrant.
        Предоставляет удобные методы для создания коллекций,
        добавления векторов и поиска документов.
    """
    def __init__(self):
        self.client = QdrantClient(
            host=QDRANT_HOST,
            port=QDRANT_PORT,
            timeout=10
        )
        self._collections_cache = set()

    def create_collection(
            self,
            collection_name: str,
            vector_size: int,
            distance: str = "cosine"
    ) -> bool:
        """
        Создание новой коллекции.
        """
        if self.collection_exists(collection_name):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "status": "error",
                    "message": f"Коллекция {collection_name} уже существует."
                }
            )

        # Маппинг метрик
        distance_map = {
            "cosine": Distance.COSINE,
            "euclid": Distance.EUCLID,
            "dot": Distance.DOT,
        }

        self.client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=distance_map.get(distance, Distance.COSINE)
            )
        )

        print(f"✅ Коллекция '{collection_name}' создана (size={vector_size}, distance={distance})")
        return True

    def delete_collection(self, collection_name: str) -> bool:
        """
        Удаление коллекции.
        """
        if self.collection_exists(collection_name):
            self.client.delete_collection(collection_name)
            print(f"🗑️  Коллекция '{collection_name}' удалена")
            return True

        print(f"⚠️  Коллекция '{collection_name}' не найдена")
        return False

    def add_vectors(
            self,
            collection_name: str,
            vectors: List[List[float]],
            texts: List[str],
            group_ids: str,
            document_name: str
    ) -> List[Union[int, str]]:
        """
        Добавление массива векторов с метаданными в коллекцию.
        """
        if not self.collection_exists(collection_name):
            raise ValueError(f"Коллекция '{collection_name}' не существует")

        n = len(vectors)

        ids = [str(uuid.uuid4()) for _ in range(n)]


        # Создаём payload и точки
        points = []
        for i in range(n):
            payload = {
                "text": texts[i],
                "page": i,
                "total_pages": n,
                "group_id": group_ids,
                "document_name": document_name
            }

            points.append(
                PointStruct(
                    id=ids[i],
                    vector=vectors[i],
                    payload=payload
                )
            )

        # Вставляем все точки одной операцией
        self.client.upsert(
            collection_name=collection_name,
            points=points,
            wait=True
        )

        print(f"✅ Добавлено {len(points)} векторов в '{collection_name}'")
        return ids

    def search_vectors(
            self,
            collection_list: List[str],
            query_vector: List[float],
            limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """
                Поиск ближайших векторов по нескольким коллекциям.

                Args:
                    collection_list: Список названий коллекций для поиска
                    query_vector: Вектор запроса
                    limit: Общее количество результатов

                Returns:
                    List[Dict]: Объединённые и отсортированные результаты поиска
                """
        if not collection_list:
            raise ValueError("Список коллекций не может быть пустым")

        # Проверяем существование всех коллекций
        for collection_name in collection_list:
            if not self.collection_exists(collection_name):
                raise ValueError(f"Коллекция '{collection_name}' не существует")

        # Ищем в каждой коллекции отдельно
        combined_results = []

        for collection_name in collection_list:
            # Поиск в одной коллекции (используем query_points)
            results = self.client.query_points(
                collection_name=collection_name,
                query=query_vector,
                limit=limit,
                with_payload=True,
                with_vectors=False
            )

            # Добавляем результаты с указанием коллекции
            for point in results.points:
                combined_results.append({
                    "id": point.id,
                    "score": point.score,
                    "payload": point.payload,
                    "collection_name": collection_name
                })

        # Сортируем по score (по убыванию)
        combined_results.sort(key=lambda x: x["score"], reverse=True)

        # Оставляем только top-limit результатов
        return combined_results[:limit]

    def collection_exists(self, collection_name: str) -> bool:
        """Проверка существования коллекции"""
        try:
            self.client.get_collection(collection_name)
            return True
        except Exception:
            return False

    def get_collections(self) -> List[str]:
        """Список всех коллекций"""
        collections = self.client.get_collections()
        return [c.name for c in collections.collections]


if __name__ == '__main__':
    from src.api.llm.yandex_llm import YandexLLM

    manager = QdrantManager()
    llm = YandexLLM()

    # manager.create_collection(
    #     collection_name="documents_embed",
    #     vector_size=256,
    #     distance="cosine"
    # )
    #
    # documents_01 = [
    #     {
    #         "text": "Python это язык программирования высокого уровня",
    #         "document_name": "python_intro.pdf",
    #         "group_id": "doc_001"
    #     },
    #     {
    #         "text": "Основные типы данных в Python: int, str, list, dict",
    #         "document_name": "python_intro.pdf",
    #         "group_id": "doc_001"
    #     },
    #     {
    #         "text": "Функции в Python определяются через def",
    #         "document_name": "python_intro.pdf",
    #         "group_id": "doc_001"
    #     }
    # ]
    # documents_02 = [
    #     {
    #         "text": "Машинное обучение использует нейронные сети",
    #         "document_name": "ml_basics.pdf",
    #         "group_id": "doc_002"
    #     },
    #     {
    #         "text": "Тензоры являются основой глубокого обучения",
    #         "document_name": "ml_basics.pdf",
    #         "group_id": "doc_002"
    #     }
    # ]
    #
    #
    # texts_01 = [doc["text"] for doc in documents_01]
    #
    # vectors = llm.get_embeddings(texts_01)
    # print(vectors)
    #
    # # Добавляем векторы одной операцией
    # ids = manager.add_vectors(
    #     collection_name="documents_embed",
    #     vectors=vectors,
    #     texts=texts_01,
    #     document_name="python_intro.pdf",
    #     group_ids="doc_001"
    # )
    #
    # texts_02 = [doc["text"] for doc in documents_02]
    #
    # vectors = llm.get_embeddings(texts_02)
    # print(vectors)
    #
    # # Добавляем векторы одной операцией
    # ids = manager.add_vectors(
    #     collection_name="documents_embed",
    #     vectors=vectors,
    #     texts=texts_02,
    #     document_name="ml_basics.pdf",
    #     group_ids="doc_002"
    # )

    query_text = "Как программировать на Python?"

    # Получаем эмбеддинг запроса
    query_vector = llm.get_embeddings([query_text])[0]

    # Ищем по коллекции
    results = manager.search_vectors(
        collection_list=["documents_embed"],
        query_vector=query_vector,
        limit=3
    )
    print(results)




