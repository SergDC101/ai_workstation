from typing import List
from uuid import UUID
from sqlalchemy import select, insert, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from src.client.models import client
from src.client.schemas import (
    CreateClientRequest,
    UpdateClientRequest,
    ClientResponse,
)


async def create_client(
    data: CreateClientRequest,
    session: AsyncSession
):
    """Создание клиента. auth_token генерируется автоматически."""

    try:
        stmt = insert(client).values(
            name=data.name
        ).returning(client)

        result = await session.execute(stmt)
        await session.commit()

        db_result = result.first()

        return {
            "status": "success",
            "message": "Клиент успешно создан",
            "uuid": db_result.uuid,
            "name": db_result.name,
            "auth_token": db_result.auth_token,
            "date_create": db_result.date_create,
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при создании клиента: {str(e)}"
            }
        )


async def get_client_list(
    session: AsyncSession
) -> List[ClientResponse]:
    """Получить список всех клиентов."""

    query = (
        select(
            client.c.uuid,
            client.c.name,
            client.c.auth_token,
            client.c.date_update,
        )
        .where(client.c.private.isnot(True))
        .order_by(client.c.date_create.desc())
    )

    result = await session.execute(query)
    rows = result.mappings().all()

    return [
        ClientResponse(
            uuid=row['uuid'],
            name=row['name'],
            auth_token=row['auth_token'],
            date_update=row['date_update'],
        )
        for row in rows
    ]


async def update_client(
    client_uuid: UUID,
    data: UpdateClientRequest,
    session: AsyncSession
):
    """Обновление клиента. Можно менять name и auth_token."""

    # Проверяем существование
    check = await session.execute(
        select(client.c.uuid).where(client.c.uuid == client_uuid)
    )
    if not check.first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"Клиент с UUID {client_uuid} не найден"
            }
        )

    update_data = data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "message": "Нет данных для обновления"
            }
        )

    # Если меняется auth_token — проверяем уникальность
    if "auth_token" in update_data:
        token_check = await session.execute(
            select(client.c.uuid).where(
                client.c.auth_token == update_data["auth_token"]
            )
        )
        existing = token_check.first()

        if existing and existing.uuid != client_uuid:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "status": "error",
                    "message": "Клиент с таким auth_token уже существует"
                }
            )

    try:
        stmt = (
            update(client)
            .where(client.c.uuid == client_uuid)
            .values(**update_data)
            .returning(client)
        )

        result = await session.execute(stmt)
        await session.commit()

        db_result = result.first()

        return {
            "status": "success",
            "message": "Клиент успешно обновлён",
            "uuid": db_result.uuid,
            "name": db_result.name,
            "auth_token": db_result.auth_token,
            "date_create": db_result.date_create,
            "date_update": db_result.date_update,
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при обновлении клиента: {str(e)}"
            }
        )



async def delete_client(
    client_uuid: UUID,
    session: AsyncSession
):
    """Удаление клиента. Связанные permission удалятся каскадно (ondelete='CASCADE')."""
    # Проверяем существование
    check = await session.execute(
        select(client.c.uuid).where(client.c.uuid == client_uuid)
    )
    if not check.first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"Клиент с UUID {client_uuid} не найден"
            }
        )

    try:
        stmt = delete(client).where(client.c.uuid == client_uuid)
        await session.execute(stmt)
        await session.commit()

        return {
            "status": "success",
            "message": "Клиент успешно удалён",
            "uuid": client_uuid
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при удалении клиента: {str(e)}"
            }
        )