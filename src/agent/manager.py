from typing import List, Any, Dict, Optional

from fastapi import HTTPException
from sqlalchemy import select, and_, insert, UUID, delete, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.agent.models import agent
from src.agent.schemas import CreateAgentRequest, AgentResponse, UpdateAgentRequest, AgentResponseList, SourceShort, \
    McpServerShort
from src.api.ai_chatwoot import add_workstation, delete_workstation
from src.api.llm.llm_service import LLMService
from src.api.qdrant import QdrantManager
from src.permission.models import source_agent, permission
from src.provider.models import provider_model, provider, model, mcp_server, mcp_server_agent
from src.source.manager import search_relevant_docs_vector
from src.source.models import source

llm = LLMService()
manager = QdrantManager()

async def create_agent(
        agent_data: CreateAgentRequest,
        session: AsyncSession
):
    check_query = select(provider_model).where(
        and_(
            provider_model.c.model_id == agent_data.model_id,
            provider_model.c.model_type == "chat"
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

    try:
        # Преобразуем данные для вставки
        insert_data = {
            "name": agent_data.name,
            "provider_id": provider_id,
            "provider_model_id": provider_model_id,
            "system_prompt": agent_data.system_prompt,
            "max_tokens": agent_data.max_tokens,
            "temperature": agent_data.temperature
        }

        stmt = insert(agent).values(**insert_data).returning(agent)

        result = await session.execute(stmt)
        await session.commit()

        db_result = result.first()

        add_workstation(db_result.uuid)

        return {"status": "success",
                "message": "Агент успешно создан",
                "uuid": db_result.uuid}
    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при создании источника: {str(e)}"
        )

async def update_agent(
    agent_uuid: UUID,
    agent_data: UpdateAgentRequest,
    session: AsyncSession
):
    """Обновление агента. Провайдера менять нельзя, модель — можно в рамках того же провайдера."""

    # 1. Проверяем, что агент существует, и получаем его текущего провайдера
    check_query = select(agent).where(agent.c.uuid == agent_uuid)
    check_result = await session.execute(check_query)
    existing_agent = check_result.first()

    if not existing_agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": "Агент не найден"
            }
        )

    current_provider_id = existing_agent.provider_id

    # 2. Собираем поля для обновления
    update_data = agent_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "message": "Нет данных для обновления"
            }
        )

    # 3. Если меняется модель — проверяем, что она chat-типа и принадлежит ТОМУ ЖЕ провайдеру
    if "model_id" in update_data:
        new_model_id = update_data.pop("model_id")

        model_query = select(provider_model).where(
            and_(
                provider_model.c.model_id == new_model_id,
                provider_model.c.model_type == "chat",
                provider_model.c.provider_id == current_provider_id  # ✅ Тот же провайдер
            )
        )
        model_result = await session.execute(model_query)
        new_provider_model = model_result.first()

        if not new_provider_model:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "status": "error",
                    "message": "Модель не найдена у текущего провайдера агента"
                }
            )

        update_data["provider_model_id"] = new_provider_model.id
        # provider_id НЕ трогаем — он остаётся прежним

    # 4. Обновляем
    try:
        stmt = (
            update(agent)
            .where(agent.c.uuid == agent_uuid)
            .values(**update_data)
            .returning(agent)
        )

        result = await session.execute(stmt)
        await session.commit()

        db_result = result.first()

        return {
            "status": "success",
            "message": "Агент успешно обновлён",
            "uuid": db_result.uuid
        }
    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при обновлении агента: {str(e)}"
        )


async def delete_agent(
    agent_uuid: UUID,
    session: AsyncSession
):
    """Удаление агента."""

    check_query = select(agent).where(agent.c.uuid == agent_uuid)
    check_result = await session.execute(check_query)
    existing_agent = check_result.first()

    if not existing_agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": "Агент не найден"
            }
        )

    try:
        stmt = delete(agent).where(agent.c.uuid == agent_uuid)
        await session.execute(stmt)
        await session.commit()

        delete_workstation(str(agent_uuid))

        return {
            "status": "success",
            "message": "Агент успешно удалён",
            "uuid": agent_uuid
        }
    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при удалении агента: {str(e)}"
        )

async def get_agent_info(
    agent_uuid: UUID,
    session: AsyncSession
) -> AgentResponse:
    """Получить информацию по одному агенту вместе с его источниками."""

    # 1. Основная информация по агенту
    query = (
        select(
            agent.c.uuid,
            agent.c.name,
            agent.c.system_prompt,
            agent.c.max_tokens,
            agent.c.temperature,
            provider.c.name.label('provider_name'),
            model.c.name.label('model_name'),
        )
        .select_from(
            agent
            .join(provider, agent.c.provider_id == provider.c.uuid)
            .join(provider_model, agent.c.provider_model_id == provider_model.c.id)
            .join(model, provider_model.c.model_id == model.c.uuid)
        )
        .where(agent.c.uuid == agent_uuid)
    )

    result = await session.execute(query)
    row = result.first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": "Агент не найден"
            }
        )

    # 2. Источники, доступные агенту (напрямую через source_agent)
    sources_query = (
        select(
            source.c.uuid,
            source.c.name,
        )
        .select_from(
            source
            .join(source_agent, source_agent.c.source_id == source.c.uuid)
        ).where(source_agent.c.agent_id == agent_uuid)
    )

    sources_result = await session.execute(sources_query)
    sources_rows = sources_result.all()

    sources = [
        SourceShort(uuid=s.uuid, name=s.name)
        for s in sources_rows
    ]

    # 3. MCP-серверы, подключённые к агенту
    mcp_query = (
        select(
            mcp_server.c.uuid,
            mcp_server.c.name,
        )
        .select_from(
            mcp_server
            .join(mcp_server_agent, mcp_server_agent.c.mcp_server_uuid == mcp_server.c.uuid)
        )
        .where(mcp_server_agent.c.agent_uuid == agent_uuid)
    )

    mcp_result = await session.execute(mcp_query)
    mcp_rows = mcp_result.all()

    mcp_servers = [
        McpServerShort(uuid=m.uuid, name=m.name)
        for m in mcp_rows
    ]

    return AgentResponse(
        uuid=row.uuid,
        name=row.name,
        provider=row.provider_name,
        model=row.model_name,
        system_prompt=row.system_prompt,
        max_tokens=row.max_tokens,
        temperature=row.temperature,
        sources=sources,
        mcp_servers=mcp_servers
    )

async def get_agent_list(
    session: AsyncSession
):
    query = (
        select(
            agent.c.uuid,
            agent.c.name,
            provider.c.name.label('provider_name'),
            model.c.name.label('model_name'),
        )
        .select_from(
            agent
            .join(provider, agent.c.provider_id == provider.c.uuid)
            .join(provider_model, agent.c.provider_model_id == provider_model.c.id)
            .join(model, provider_model.c.model_id == model.c.uuid)
        )
    )

    check_result = await session.execute(query)
    rows = check_result.all()

    agents = [
        AgentResponseList(uuid=row.uuid, name=row.name, provider=row.provider_name,
                      model=row.model_name)
        for row in rows
    ]

    return agents


async def add_sources_to_agent(
        source_ids: List[UUID],
        agent_id: UUID,
        session: AsyncSession
):
    """
    Добавление списка источников к агенту
    """
    # Проверяем, что список не пустой
    if not source_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "message": "Список источников не может быть пустым"
            }
        )

    # Проверяем существование всех источников
    sources_check = await session.execute(
        select(source.c.uuid).where(source.c.uuid.in_(source_ids))
    )
    existing_sources = {row[0] for row in sources_check.all()}

    missing_sources = set(source_ids) - existing_sources
    if missing_sources:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"Источники не найдены: {list(missing_sources)}"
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

    # Проверяем, какие источники уже добавлены к агенту
    existing_links = await session.execute(
        select(source_agent.c.source_id).where(
            and_(
                source_agent.c.agent_id == agent_id,
                source_agent.c.source_id.in_(source_ids)
            )
        )
    )
    already_linked = {row[0] for row in existing_links.all()}

    # Фильтруем только новые источники (которых еще нет)
    new_source_ids = [sid for sid in source_ids if sid not in already_linked]

    if not new_source_ids:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "status": "error",
                "message": "Все указанные источники уже добавлены к агенту",
                "already_linked": [str(sid) for sid in already_linked]
            }
        )

    try:
        # Формируем данные для массовой вставки
        insert_data = [
            {"source_id": sid, "agent_id": agent_id}
            for sid in new_source_ids
        ]

        stmt = insert(source_agent).values(insert_data)
        await session.execute(stmt)
        await session.commit()

        return {
            "status": "success",
            "message": f"Успешно добавлено {len(new_source_ids)} источников к агенту",
            "agent_id": agent_id,
            "added_count": len(new_source_ids),
            "added_sources": [str(sid) for sid in new_source_ids],
            "already_linked": [str(sid) for sid in already_linked],
            "skipped_count": len(already_linked)
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при добавлении источников: {str(e)}"
            }
        )

async def remove_sources_from_agent(
    source_ids: List[UUID],
    agent_id: UUID,
    session: AsyncSession
):
    """
    Удаление списка источников у агента
    """
    # Проверяем, что список не пустой
    if not source_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "message": "Список источников не может быть пустым"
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

    # Проверяем, какие источники реально привязаны к агенту
    existing_links = await session.execute(
        select(source_agent.c.source_id).where(
            and_(
                source_agent.c.agent_id == agent_id,
                source_agent.c.source_id.in_(source_ids)
            )
        )
    )
    linked_sources = {row[0] for row in existing_links.all()}

    if not linked_sources:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": "Ни один из указанных источников не привязан к агенту",
                "requested": [str(sid) for sid in source_ids]
            }
        )

    try:
        # Удаляем связи
        stmt = delete(source_agent).where(
            and_(
                source_agent.c.agent_id == agent_id,
                source_agent.c.source_id.in_(linked_sources)
            )
        )
        await session.execute(stmt)
        await session.commit()

        return {
            "status": "success",
            "message": f"Успешно удалено {len(linked_sources)} источников у агента",
            "agent_id": agent_id,
            "removed_count": len(linked_sources),
            "removed_sources": [str(sid) for sid in linked_sources],
            "not_linked": [str(sid) for sid in set(source_ids) - linked_sources]
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при удалении источников: {str(e)}"
            }
        )
