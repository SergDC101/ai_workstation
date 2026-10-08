from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.base_config import current_user
from src.auth.models import User
from src.database import get_async_session
from src.permission.manager import create_permission, get_permission_list, delete_permission, update_permission
from src.permission.schemas import PermissionResponse, TokenWorkstationsResponse

router = APIRouter(prefix="/permission", tags=["Permission"])

@router.post("/")
async def add_permission(
    agent_id: UUID,
    name: str,
    uuid_client: UUID,
    chatwoot_token: Optional[str] = None,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await create_permission(name, agent_id, session,uuid_client, chatwoot_token)

@router.delete("/{external_token}")
async def remove_permission(
    external_token: UUID,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await delete_permission(external_token, session)

@router.patch("/")
async def edit_permission(
    agent_id: UUID,
    external_token: UUID,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await update_permission(agent_id, external_token,session)

@router.get("/")
async def get_permission_list_endpoint(
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await get_permission_list(session)