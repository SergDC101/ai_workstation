from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from src.provider.models import provider, model, provider_model
from src.provider.schemas import ProviderResponse, ModelsResponse


async def get_provider_list(session: AsyncSession):
    """Получить список провайдеров"""
    query = select(provider)
    result = await session.execute(query)

    rows = result.all()

    providers = [
        ProviderResponse(uuid=str(row.uuid), name=row.name)
        for row in rows
    ]
    return providers


async def get_available_models(provider_id: UUID, session: AsyncSession):
    """ Получить список доступных моделей """
    query = select(model, provider_model.c.model_type).where(
        and_(
            provider_model.c.model_id == model.c.uuid,
            provider_model.c.provider_id == provider_id
        )
    )
    result = await session.execute(query)
    chat = []
    embedding = []

    rows = result.all()

    for row in rows:
        if row.model_type == "embedding":
            embedding.append({"uuid": row.uuid, "name": row.name})
        else:
            chat.append({"uuid": row.uuid, "name": row.name})


    return ModelsResponse(chat=chat, embedding=embedding)