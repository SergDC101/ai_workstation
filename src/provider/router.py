from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.base_config import current_user
from src.auth.models import User
from src.database import get_async_session
from src.provider.manager import get_provider_list, get_available_models, create_mcp_server, get_mcp_server_list, \
    get_mcp_server_by_uuid, delete_mcp_server, add_mcp_servers_to_agent, remove_mcp_servers_from_agent
from src.provider.schemas import ProviderResponse, ModelsResponse, CreateMcpServerRequest, McpServerResponseMCP

router = APIRouter(prefix="/provider", tags=["Provider"])


@router.get("/")
async def get_providers(
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
) -> List[ProviderResponse]:
    return await get_provider_list(session)


@router.get("/models")
async def get_models(
        provider_id: UUID,
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
) -> ModelsResponse:
    return await get_available_models(provider_id, session)


@router.post("/mcp")
async def add_mcp_server(
        data: CreateMcpServerRequest,
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
):
    return await create_mcp_server(data, session)

@router.get("/mcp")
async def get_mcp_list(
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
):
    return await get_mcp_server_list(session)

@router.get("/mcp/{mcp_server_uuid}")
async def get_mcp_by_uuid(
    mcp_server_uuid:UUID,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
) -> McpServerResponseMCP:
    return await get_mcp_server_by_uuid(mcp_server_uuid, session)

@router.delete("/mcp/{mcp_server_uuid}")
async def remove_mcp_server(
    mcp_server_uuid: UUID,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await delete_mcp_server(mcp_server_uuid, session)

@router.post("/mcp/agent")
async def add_mcp_to_agent(
    agent_id: UUID,
    mcp_server_uuids: List[UUID],
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await add_mcp_servers_to_agent(agent_id, mcp_server_uuids, session)

@router.delete("/mcp/agent/{agent_id}")
async def delete_mcp_to_agent(
    agent_id: UUID,
    mcp_server_uuids: List[UUID],
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await remove_mcp_servers_from_agent(agent_id, mcp_server_uuids, session)