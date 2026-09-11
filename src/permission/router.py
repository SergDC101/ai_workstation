from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_async_session
from src.permission.manager import create_permission

router = APIRouter(prefix="/permission", tags=["Permission"])

@router.post("/")
async def add_permission(
    agent_id: UUID,
    external_token: UUID,
    session: AsyncSession = Depends(get_async_session)
):
    return await create_permission(agent_id, external_token, session)