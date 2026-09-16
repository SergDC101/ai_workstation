import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.api.rabbitmq import RabbitMQManager
from src.config import QueueName

rabbitmq = RabbitMQManager(prefetch_count=10,
    poll_interval=1.0)

logger = logging.getLogger(__name__)

# Обработчики
async def handle_client_message(body: dict, message):
    """Обработка сообщений от клиента"""
    logger.info(f"Получено от клиента: {body}")
    print(f"Получено от клиента: {body}")
    external_token = body.get("external_token")
    question = body.get("question")
    history = body.get("history")
    data = body.get("data", {})

    # Обработка вопроса
    # answer = await process_client_question(
    #     external_token=external_token,
    #     question=question,
    #     session=async_session_factory(),
    #     history=history,
    #     data=data,
    # )

    answer = "good"

    # Отправка ответа обратно
    await rabbitmq.publish(
        queue_name=QueueName.AI_TO_CLIENT.value,
        message={
            "answer": answer,
            "correlation_id": message.correlation_id,
            "external_token": str(external_token),
        },
        correlation_id=message.correlation_id,
    )


async def handle_ai_to_client(body: dict, message):
    """Обработка ответов от ИИ (например, для WebSocket)"""
    print(f"Получено от ИИ: {body}")
    # Здесь можно отправить через WebSocket клиенту


async def handle_document(body: dict, message):
    """Обработка документов"""
    logger.info(f"Обработка документа: {body}")
    # Логика обработки документа


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Подключение
    await rabbitmq.connect()

    # Запуск автоматического опроса всех очередей
    await rabbitmq.start_polling(
        queue_name=QueueName.CLIENT_TO_AI.value,
        callback=handle_client_message,
    )

    await rabbitmq.start_polling(
        queue_name=QueueName.AI_TO_CLIENT.value,
        callback=handle_ai_to_client,
    )

    await rabbitmq.start_polling(
        queue_name=QueueName.DOCUMENT_PROCESSING.value,
        callback=handle_document,
    )

    logger.info("Все polling-задачи запущены")

    yield

    # Остановка при выключении
    await rabbitmq.disconnect()