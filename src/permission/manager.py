from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select, insert
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.agent.models import agent
from src.permission.models import permission
from src.permission.schemas import PermissionResponse


async def create_permission(
        agent_id: UUID,
        external_token: UUID,
        session: AsyncSession
):
    # Проверяем, что токен не пустой
    if not external_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "message": "external_token не может быть пустым"
            }
        )

    external_token = str(external_token)

    # Проверяем существование агента
    agent_check = await session.execute(
        select(agent.c.uuid).where(agent.c.uuid == agent_id)
    )
    if not agent_check.first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"Агент с UUID {agent_id} не найден"
            }
        )

    # Проверяем уникальность external_token
    token_check = await session.execute(
        select(permission.c.uuid).where(permission.c.external_token == external_token)
    )
    if token_check.first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "status": "error",
                "message": f"Токен уже существует"
            }
        )

    try:
        # Создаем запись
        stmt = insert(permission).values(
            agent_id=agent_id,
            external_token=external_token
        ).returning(permission)

        result = await session.execute(stmt)
        await session.commit()

        db_result = result.first()

        return {
            "status": "success",
            "message": "Разрешение успешно создано",
            "uuid": db_result.uuid,
            "agent_id": db_result.agent_id,
            "external_token": db_result.external_token,
            "date_create": db_result.date_create,
            "date_update": db_result.date_update
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при создании разрешения: {str(e)}"
            }
        )


async def get_permission_list(
        session: AsyncSession,
        agent_id: Optional[UUID] = None
) -> List[PermissionResponse]:
    """
    Получить список разрешений.

    Args:
        session: Сессия БД
        agent_id: Опциональный фильтр по агенту
    """

    query = select(permission)

    if agent_id is not None:
        query = query.where(permission.c.agent_id == agent_id)

    query = query.order_by(permission.c.date_create.desc())

    result = await session.execute(query)
    rows = result.all()

    return [
        PermissionResponse(
            uuid=row.uuid,
            agent_id=row.agent_id,
            external_token=row.external_token,
            date_create=row.date_create,
            date_update=row.date_update
        )
        for row in rows
    ]
