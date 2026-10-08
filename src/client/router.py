from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.base_config import current_user
from src.auth.models import User
from src.client.manager import create_client, get_client_list, update_client, delete_client
from src.client.schemas import (
    CreateClientRequest,
    UpdateClientRequest,
    ClientResponse,
)
from src.database import get_async_session

router = APIRouter(prefix="/clients", tags=["clients"])


@router.post("/")
async def create_client_endpoint(
    data: CreateClientRequest,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await create_client(data, session)


@router.get("/", response_model=List[ClientResponse])
async def get_client_list_endpoint(
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await get_client_list(session)


@router.patch("/{client_uuid}")
async def update_client_endpoint(
    client_uuid: UUID,
    data: UpdateClientRequest,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await update_client(client_uuid, data, session)


@router.delete("/{client_uuid}")
async def delete_client_endpoint(
    client_uuid: UUID,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await delete_client(client_uuid, session)