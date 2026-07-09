from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent.manager import create_agent, get_agent_list
from src.agent.schemas import CreateAgentRequest, AgentResponse
from src.database import get_async_session

router = APIRouter(prefix="/agent", tags=["Agents"])

@router.post("/")
async def add_agent(
        agent: CreateAgentRequest,
        session: AsyncSession = Depends(get_async_session)
):
    return await create_agent(agent, session)


@router.get("/")
async def get_agents(
        session: AsyncSession = Depends(get_async_session)
) -> List[AgentResponse]:
    return await get_agent_list(session)