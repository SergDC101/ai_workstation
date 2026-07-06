from fastapi import HTTPException
from sqlalchemy import select, and_, insert
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.agent.models import agent
from src.agent.schemas import CreateAgentRequest, AgentResponse
from src.provider.models import provider_model, provider, model
from src.source.schemas import CreateSourceResponse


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
        return {"status": "success",
                "message": "Агент успешно создан",
                "uuid": db_result.uuid}
    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при создании источника: {str(e)}"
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
            agent.c.system_prompt,
            agent.c.max_tokens,
            agent.c.temperature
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
        AgentResponse(uuid=row.uuid, name=row.name, provider=row.provider_name,
                      model=row.model_name, system_prompt=row.system_prompt,
                      max_tokens=row.max_tokens, temperature=row.temperature)
        for row in rows
    ]

    return agents