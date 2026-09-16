from enum import Enum

from dotenv import load_dotenv
import os

load_dotenv()

YANDEX_URL = os.getenv("YANDEX_URL")
YANDEX_API_KEY = os.getenv("YANDEX_API_KEY")
YANDEX_PROJECT_ID = os.getenv("YANDEX_PROJECT_ID")

OLLAMA_URL= ""

RABBITMQ_HOST= os.getenv("RABBITMQ_HOST")
RABBITMQ_PORT= os.getenv("RABBITMQ_PORT")
RABBITMQ_USERNAME = os.getenv("RABBITMQ_USERNAME")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD")

DB_HOST = os.environ.get("DB_HOST")
DB_PORT = os.environ.get("DB_PORT")
DB_NAME = os.environ.get("DB_NAME")
DB_USER = os.environ.get("DB_USER")
DB_PASS = os.environ.get("DB_PASS")

QDRANT_HOST = os.environ.get("QDRANT_HOST")
QDRANT_PORT = os.environ.get("QDRANT_PORT")

SECRET_AUTH = os.environ.get("SECRET_AUTH")

class QueueName(str, Enum):
    """Зарегламентированные названия очередей"""
    CLIENT_TO_AI = "client_to_ai"      # сообщения от клиента к ИИ
    AI_TO_CLIENT = "ai_to_client"      # ответы от ИИ к клиенту
    DOCUMENT_PROCESSING = "document_processing"  # обработка документов

# Настройки очередей
QUEUE_CONFIG = {
    QueueName.CLIENT_TO_AI: {
        "durable": True,
        "arguments": {
            "x-message-ttl": 3600000,      # 1 час
            "x-max-length": 100000,        # максимум 100k сообщений
            "x-dead-letter-exchange": "dlx",
            "x-dead-letter-routing-key": "client_to_ai_dead",
        }
    },
    QueueName.AI_TO_CLIENT: {
        "durable": True,
        "arguments": {
            "x-message-ttl": 3600000,
            "x-max-length": 100000,
            "x-dead-letter-exchange": "dlx",
            "x-dead-letter-routing-key": "ai_to_client_dead",
        }
    },
    QueueName.DOCUMENT_PROCESSING: {
        "durable": True,
        "arguments": {
            "x-message-ttl": 86400000,     # 24 часа
            "x-max-length": 10000,
            "x-dead-letter-exchange": "dlx",
            "x-dead-letter-routing-key": "document_processing_dead",
        }
    },
}