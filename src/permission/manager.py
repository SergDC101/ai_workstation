from typing import List, Optional
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select, insert, delete, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.agent.models import agent
from src.api.ai_chatwoot import get_chatwoot_tokens, get_chatwoot_by_external_token, add_relation, add_workstation, \
    delete_relation, delete_workstation
from src.client.models import client
from src.permission.models import permission
from src.permission.schemas import PermissionResponse, TokenWorkstationsResponse


async def create_permission(
    name: str,
    agent_id: UUID,
    session: AsyncSession,
    uuid_client: UUID = None,
    chatwoot_token: str = None
):
    external_token = str(uuid4())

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

    # Определяем client_id
    client_id = None

    if chatwoot_token:
        # Принудительно ставим клиента с name='Chatwoot'
        chatwoot_check = await session.execute(
            select(client.c.uuid).where(client.c.name == "Chatwoot")
        )
        chatwoot_client = chatwoot_check.first()

        if not chatwoot_client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "status": "error",
                    "message": "Клиент с именем 'Chatwoot' не найден. "
                               "Убедитесь, что add_chatwoot_client_data() выполнен."
                }
            )

        client_id = chatwoot_client.uuid

    elif uuid_client:
        # Проверяем существование клиента
        client_check = await session.execute(
            select(client.c.uuid).where(client.c.uuid == uuid_client)
        )
        if not client_check.first():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "status": "error",
                    "message": f"Клиент с UUID {uuid_client} не найден"
                }
            )
        client_id = uuid_client

    try:
        # Создаем запись
        stmt = insert(permission).values(
            agent_id=agent_id,
            external_token=external_token,
            name=name,
            client_id=client_id,
            chatwoot_flag=True if chatwoot_token else False
        ).returning(permission)

        result = await session.execute(stmt)
        await session.commit()

        db_result = result.first()

        if chatwoot_token:
            add_workstation(external_token)
            add_relation(chatwoot_token, [external_token])

        return {
            "status": "success",
            "message": "Разрешение успешно создано",
            "uuid": db_result.uuid,
            "agent_id": db_result.agent_id,
            "client_id": db_result.client_id,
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
):
    tokens = get_chatwoot_tokens()
    chatwoot_result = []
    for token in tokens:
        token_dict = {
            'token_chatwoot': token['token_chatwoot'],
            'name': token['name'],

        }
        query = (
            select(
                client.c.uuid,
                client.c.name,
            ).where(client.c.name == "Chatwoot")
        )
        result = await session.execute(query)
        client_auth = result.mappings().first()

        token_dict['client_uuid'] = client_auth['uuid']
        token_dict['client_name'] = client_auth['name']

        token_dict['available_workstations']= []

        if len(token['available_workstations']) > 0:
            for ws in token['available_workstations']:
                ws_dict = dict(ws)  # копируем объект рабочей станции

                # Ищем permission + client.name по external_token
                query = (
                    select(
                        permission.c.agent_id,
                    )
                    .select_from(
                        permission
                        .outerjoin(client, permission.c.client_id == client.c.uuid)
                    )
                    .where(permission.c.external_token == ws['external_token'])
                )
                result = await session.execute(query)
                workstation = result.mappings().first()

                if workstation:
                    ws_dict['agent_id'] = workstation['agent_id']

                token_dict['available_workstations'].append(ws_dict)

        chatwoot_result.append(token_dict)

    other_result = []
    query = (
        select(
            permission.c.name,
            permission.c.agent_id,
            permission.c.external_token,
            permission.c.client_id,
            client.c.name.label('client_name'),
        )
        .select_from(
            permission
            .outerjoin(client, permission.c.client_id == client.c.uuid)
        )
        .where(permission.c.chatwoot_flag.is_(False))
    )
    result = await session.execute(query)
    rows = result.mappings().all()

    for row in rows:
        other_result.append({
            "name": row['name'],
            "client_id": row['client_id'],
            "client_name": row['client_name'],
            "available_workstations": [
                {
                    "agent_id": row['agent_id'],
                    "external_token": row['external_token'],
                }
            ]
        })

    return {"chatwoot": chatwoot_result, "other": other_result}

async def delete_permission(
        external_token: UUID,
        session: AsyncSession
):
    external_token = str(external_token)
    # 1. Проверяем, что permission существует
    query = select(permission).where(
        permission.c.external_token == external_token
    )
    result = await session.execute(query)
    existing_permission = result.first()

    if not existing_permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"Разрешение с токеном {external_token} не найдено"
            }
        )

    # 2. Если chatwoot_flag = True — удаляем связь в Chatwoot
    if existing_permission.chatwoot_flag:
        try:
            # Получаем token_chatwoot из Chatwoot
            chatwoot_response = get_chatwoot_by_external_token(external_token)

            token_chatwoot = chatwoot_response[0]['token_chatwoot']

            # Удаляем связь в Chatwoot
            delete_relation(
                token_value=token_chatwoot,
                external_token=external_token
            )
            delete_workstation(external_token)

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "status": "error",
                    "message": f"Ошибка при удалении связи в Chatwoot: {str(e)}"
                }
            )

    # 3. Удаляем permission из БД
    try:
        stmt = delete(permission).where(
            permission.c.external_token == external_token
        )
        await session.execute(stmt)
        await session.commit()

        return {
            "status": "success",
            "message": "Разрешение успешно удалено",
            "external_token": external_token,
            "chatwoot_relation_deleted": existing_permission.chatwoot_flag
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при удалении разрешения: {str(e)}"
            }
        )

async def update_permission(
    agent_id: UUID,
    external_token: UUID,
    session: AsyncSession
):
    """Обновление agent_id у разрешения по external_token."""
    external_token = str(external_token)

    # 1. Проверяем, что разрешение существует
    perm_query = select(permission).where(
        permission.c.external_token == external_token
    )
    perm_result = await session.execute(perm_query)
    existing_permission = perm_result.first()

    if not existing_permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"Разрешение с токеном {external_token} не найдено"
            }
        )

    # 2. Проверяем, что новый агент существует
    agent_query = select(agent.c.uuid).where(agent.c.uuid == agent_id)
    agent_result = await session.execute(agent_query)

    if not agent_result.first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"Агент с UUID {agent_id} не найден"
            }
        )

    # 3. Если agent_id не изменился — не делаем лишний UPDATE
    if existing_permission.agent_id == agent_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "status": "error",
                "message": "У разрешения уже указан этот агент"
            }
        )

    # 4. Обновляем
    try:
        stmt = (
            update(permission)
            .where(permission.c.external_token == external_token)
            .values(agent_id=agent_id)
            .returning(permission)
        )

        result = await session.execute(stmt)
        await session.commit()

        db_result = result.first()

        return {
            "status": "success",
            "message": "Разрешение успешно обновлено",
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
                "message": f"Ошибка при обновлении разрешения: {str(e)}"
            }
        )
