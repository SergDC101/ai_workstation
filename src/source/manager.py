from uuid import UUID

from fastapi import Depends, HTTPException
from sqlalchemy import select, and_, insert
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.database import get_async_session
from src.provider.models import provider_model, provider, model
from src.source.models import source
from src.source.schemas import CreateSourceResponse, SourceResponse


async def create_new_source(
    name: str,
    model_id: UUID,
    session: AsyncSession = Depends(get_async_session)
):
    check_query = select(provider_model).where(
        and_(
            provider_model.c.model_id == model_id,
            provider_model.c.model_type == "embedding"
        )
    )
    check_result = await session.execute(check_query)
    result = check_result.first()

    if not result:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "status": "error",
                "message": "Модель не найдена"
            }
        )

    provider_model_id = result.id
    provider_id = result.provider_id

    # Логика создания коллекции в Qdrant

    try:
    # Преобразуем данные для вставки
        insert_data = {
            "name": name,
            "provider_id": provider_id,
            "provider_model_id": provider_model_id
        }

        stmt = insert(source).values(**insert_data).returning(source)

        result = await session.execute(stmt)
        await session.commit()

        db_result = result.first()
        return CreateSourceResponse(status="success",
                                    message="Источник успешно создан",
                                    uuid=db_result.uuid)
    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при создании источника: {str(e)}"
        )

async def get_sources_list(session: AsyncSession = Depends(get_async_session)):
    query = (
        select(
            source.c.uuid,
            source.c.name,
            provider.c.name.label('provider_name'),
            model.c.name.label('model_name')
        )
        .select_from(
            source
            .join(provider, source.c.provider_id == provider.c.uuid)
            .join(provider_model, source.c.provider_model_id == provider_model.c.id)
            .join(model, provider_model.c.model_id == model.c.uuid)
        )
    )

    check_result = await session.execute(query)
    rows = check_result.all()

    sources = [
        SourceResponse(uuid=row.uuid, name=row.name, provider=row.provider_name, model=row.model_name)
        for row in rows
    ]

    return sources