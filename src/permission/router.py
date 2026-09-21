from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_async_session
from src.permission.manager import create_permission, get_permission_list
from src.permission.schemas import PermissionResponse

router = APIRouter(prefix="/permission", tags=["Permission"])

@router.post("/")
async def add_permission(
    agent_id: UUID,
    external_token: UUID,
    session: AsyncSession = Depends(get_async_session)
):
    return await create_permission(agent_id, external_token, session)

@router.get("/", response_model=List[PermissionResponse])
async def get_permission_list_endpoint(
    agent_id: Optional[UUID] = Query(None),
    session: AsyncSession = Depends(get_async_session)
):
    return await get_permission_list(session, agent_id)