from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_async_session
from src.provider.manager import get_provider_list, get_available_models
from src.provider.schemas import ProviderResponse, ModelsResponse

router = APIRouter(prefix="/provider", tags=["Provider"])


@router.get("/")
async def get_providers(
        session: AsyncSession = Depends(get_async_session)
) -> List[ProviderResponse]:
    return await get_provider_list(session)


@router.get("/models")
async def get_models(
        provider_id: UUID,
        session: AsyncSession = Depends(get_async_session)
) -> ModelsResponse:
    return await get_available_models(provider_id, session)
