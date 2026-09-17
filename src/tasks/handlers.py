import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.rabbitmq import RabbitMQManager
from src.config import QueueName
from src.database import get_async_session
from src.tasks.manager import process_client_question

rabbitmq = RabbitMQManager(prefetch_count=10,
    poll_interval=1.0)

logger = logging.getLogger(__name__)

# Обработчики
async def handle_client_message(body: dict,
                                message,
                                ):
    """Обработка сообщений от клиента"""
    logger.info(f"Получено от клиента: {body}")
    print(f"Получено от клиента: {body}")

    # Обработка вопроса
    answer = await process_client_question(
        external_token=body.get("external_token"),
        question=body.get("question"),
        history=body.get("history"),
        data=body.get("data", {}),
    )

    # Отправка ответа обратно
    await rabbitmq.publish(
        queue_name=QueueName.AI_TO_CLIENT.value,
        message={
            "answer": answer,
            "correlation_id": message.correlation_id,
            "external_token": str(body.get("external_token")),
        },
        correlation_id=message.correlation_id,
    )





@asynccontextmanager
async def lifespan(app: FastAPI):
    # Подключение
    await rabbitmq.connect()

    # Запуск автоматического опроса всех очередей
    await rabbitmq.start_polling(
        queue_name=QueueName.CLIENT_TO_AI.value,
        callback=handle_client_message,
    )


    logger.info("Все polling-задачи запущены")

    yield

    # Остановка при выключении
    await rabbitmq.disconnect()