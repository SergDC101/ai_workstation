from typing import List
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select, and_, insert, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from starlette import status

from src.agent.models import agent
from src.api.mcp.mcp_http_client import MCPClient
from src.provider.models import provider, model, provider_model, mcp_server, mcp_server_agent
from src.provider.schemas import ProviderResponse, ModelsResponse, CreateMcpServerRequest, McpServerResponse, \
    McpServerResponseMCP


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


async def create_mcp_server(
    data: CreateMcpServerRequest,
    session: AsyncSession
):
    """Создание MCP-сервера."""

    # Проверяем уникальность name
    name_check = await session.execute(
        select(mcp_server.c.uuid).where(mcp_server.c.name == data.name)
    )
    if name_check.first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "status": "error",
                "message": f"MCP-сервер с именем '{data.name}' уже существует"
            }
        )

    try:
        stmt = insert(mcp_server).values(
            name=data.name,
            url=data.url
        ).returning(mcp_server)

        result = await session.execute(stmt)
        await session.commit()

        db_result = result.first()

        return {
            "status": "success",
            "message": "MCP-сервер успешно создан",
            "uuid": db_result.uuid,
            "name": db_result.name,
            "url": db_result.url,
            "date_create": db_result.date_create
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при создании MCP-сервера: {str(e)}"
            }
        )

async def get_mcp_server_list(
    session: AsyncSession
) -> List[McpServerResponse]:
    """Получить список всех MCP-серверов."""

    query = (
        select(
            mcp_server.c.uuid,
            mcp_server.c.name,
            mcp_server.c.url,
        )
        .order_by(mcp_server.c.date_create.desc())
    )

    result = await session.execute(query)
    rows = result.mappings().all()

    return [
        McpServerResponse(
            uuid=row['uuid'],
            name=row['name'],
            url=row['url']
        )
        for row in rows
    ]

async def get_mcp_server_by_uuid(
    mcp_server_uuid: UUID,
    session: AsyncSession
) -> McpServerResponseMCP:
    """Получить MCP-сервер по UUID."""

    query = (
        select(
            mcp_server.c.uuid,
            mcp_server.c.name,
            mcp_server.c.url,
        )
        .where(mcp_server.c.uuid == mcp_server_uuid)
    )

    result = await session.execute(query)
    row = result.mappings().first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"MCP-сервер с UUID {mcp_server_uuid} не найден"
            }
        )

    client = MCPClient(row['url'])

    try:
        server_tools = await client.list_tools()
    except Exception as e:
        print(f"[MCP] Не удалось получить tools с {row['url']}: {e}")


    return McpServerResponseMCP(
        uuid=row['uuid'],
        name=row['name'],
        url=row['url'],
        tools=server_tools
    )

async def delete_mcp_server(
    mcp_server_uuid: UUID,
    session: AsyncSession
):
    """Удаление MCP-сервера. Связи с агентами удалятся каскадно."""

    # Проверяем существование
    check = await session.execute(
        select(mcp_server.c.uuid).where(mcp_server.c.uuid == mcp_server_uuid)
    )
    if not check.first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"MCP-сервер с UUID {mcp_server_uuid} не найден"
            }
        )

    try:
        stmt = delete(mcp_server).where(mcp_server.c.uuid == mcp_server_uuid)
        await session.execute(stmt)
        await session.commit()

        return {
            "status": "success",
            "message": "MCP-сервер успешно удалён",
            "uuid": mcp_server_uuid
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при удалении MCP-сервера: {str(e)}"
            }
        )

async def add_mcp_servers_to_agent(
    agent_id: UUID,
    mcp_server_uuids: List[UUID],
    session: AsyncSession
):
    """Добавление списка MCP-серверов к агенту."""
    if not mcp_server_uuids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "message": "Список MCP-серверов не может быть пустым"
            }
        )

    # Проверяем существование всех MCP-серверов
    servers_check = await session.execute(
        select(mcp_server.c.uuid).where(mcp_server.c.uuid.in_(mcp_server_uuids))
    )
    existing_servers = {row[0] for row in servers_check.all()}

    missing_servers = set(mcp_server_uuids) - existing_servers
    if missing_servers:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"MCP-серверы не найдены: {[str(s) for s in missing_servers]}"
            }
        )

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

    # Проверяем, какие MCP-серверы уже привязаны
    existing_links = await session.execute(
        select(mcp_server_agent.c.mcp_server_uuid).where(
            and_(
                mcp_server_agent.c.agent_uuid == agent_id,
                mcp_server_agent.c.mcp_server_uuid.in_(mcp_server_uuids)
            )
        )
    )
    already_linked = {row[0] for row in existing_links.all()}

    new_server_uuids = [sid for sid in mcp_server_uuids if sid not in already_linked]

    if not new_server_uuids:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "status": "error",
                "message": "Все указанные MCP-серверы уже добавлены к агенту",
                "already_linked": [str(sid) for sid in already_linked]
            }
        )

    try:
        insert_data = [
            {"mcp_server_uuid": sid, "agent_uuid": agent_id}
            for sid in new_server_uuids
        ]

        stmt = insert(mcp_server_agent).values(insert_data)
        await session.execute(stmt)
        await session.commit()

        return {
            "status": "success",
            "message": f"Успешно добавлено {len(new_server_uuids)} MCP-серверов к агенту",
            "agent_id": agent_id,
            "added_count": len(new_server_uuids),
            "added_servers": [str(sid) for sid in new_server_uuids],
            "already_linked": [str(sid) for sid in already_linked],
            "skipped_count": len(already_linked)
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при добавлении MCP-серверов: {str(e)}"
            }
        )

async def remove_mcp_servers_from_agent(
    agent_id: UUID,
    mcp_server_uuids: List[UUID],
    session: AsyncSession
):
    """Удаление списка MCP-серверов у агента."""

    if not mcp_server_uuids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "message": "Список MCP-серверов не может быть пустым"
            }
        )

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

    # Проверяем, какие MCP-серверы реально привязаны
    existing_links = await session.execute(
        select(mcp_server_agent.c.mcp_server_uuid).where(
            and_(
                mcp_server_agent.c.agent_uuid == agent_id,
                mcp_server_agent.c.mcp_server_uuid.in_(mcp_server_uuids)
            )
        )
    )
    linked_servers = {row[0] for row in existing_links.all()}

    if not linked_servers:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": "Ни один из указанных MCP-серверов не привязан к агенту",
                "requested": [str(sid) for sid in mcp_server_uuids]
            }
        )

    try:
        stmt = delete(mcp_server_agent).where(
            and_(
                mcp_server_agent.c.agent_uuid == agent_id,
                mcp_server_agent.c.mcp_server_uuid.in_(linked_servers)
            )
        )
        await session.execute(stmt)
        await session.commit()

        return {
            "status": "success",
            "message": f"Успешно удалено {len(linked_servers)} MCP-серверов у агента",
            "agent_id": agent_id,
            "removed_count": len(linked_servers),
            "removed_servers": [str(sid) for sid in linked_servers],
            "not_linked": [str(sid) for sid in set(mcp_server_uuids) - linked_servers]
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при удалении MCP-серверов: {str(e)}"
            }
        )
