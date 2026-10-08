from typing import List

from fastapi import APIRouter, Depends
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent.manager import create_agent, get_agent_list, add_sources_to_agent, update_agent, delete_agent, \
    get_agent_info, remove_sources_from_agent
from src.agent.schemas import CreateAgentRequest, AgentResponse, UpdateAgentRequest, AgentResponseList, SourcesRequest
from src.auth.base_config import current_user
from src.auth.models import User
from src.database import get_async_session

router = APIRouter(prefix="/agent", tags=["Agents"])


@router.post("/")
async def add_agent(
        agent: CreateAgentRequest,
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
):
    return await create_agent(agent, session)

@router.get("/{agent_uuid}")
async def get_agent(
        agent_uuid: UUID,
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
) -> AgentResponse:
    return await get_agent_info(agent_uuid, session)

@router.patch("/{agent_uuid}")
async def update_agent_endpoint(
    agent_uuid: UUID,
    agent_data: UpdateAgentRequest,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await update_agent(agent_uuid, agent_data, session)


@router.delete("/{agent_uuid}")
async def delete_agent_endpoint(
    agent_uuid: UUID,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await delete_agent(agent_uuid, session)

@router.get("/")
async def get_agents(
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
) -> List[AgentResponseList]:
    return await get_agent_list(session)



@router.post("/source/")
async def add_source_agent(
    agent_id: UUID,
    source_uuid_list: List[UUID],
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await add_sources_to_agent(source_uuid_list, agent_id, session)

@router.delete("/{agent_id}/sources")
async def remove_sources_endpoint(
    agent_id: UUID,
    body: SourcesRequest,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await remove_sources_from_agent(body.source_ids, agent_id, session)


