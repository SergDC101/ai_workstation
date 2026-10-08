import uuid

from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.rabbitmq import RabbitMQManager
from src.config import QueueName
from src.tasks.manager import process_client_question, check_token
from src.tasks.schemas import GenerateAnswerRequest
from src.database import get_async_session

router = APIRouter(prefix="/generate", tags=["Tasks"])

rabbitmq = RabbitMQManager(prefetch_count=10,
    poll_interval=1.0)

@router.post("/answer")
async def generate_answer(
        request: GenerateAnswerRequest,
        token: str = Header(..., alias="Authorization"),
):
    await check_token(request.external_token, token)

    """Отправка вопроса — ответ придёт асинхронно через polling"""
    await rabbitmq.publish(
        queue_name=QueueName.CLIENT_TO_AI.value,
        message=request.model_dump(mode="json"),
        correlation_id=str(uuid.uuid4()),
    )
    return {"status": "processing"}
