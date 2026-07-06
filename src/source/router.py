from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_async_session
from src.source.manager import create_new_source, get_sources_list
from src.source.schemas import SourceResponse

router = APIRouter(prefix="/source")


@router.post("/")
async def create_source(
        name: str,
        model_id: UUID,
        session: AsyncSession = Depends(get_async_session)
):
    return await create_new_source(name, model_id, session)


@router.get("/")
async def get_source(
        session: AsyncSession = Depends(get_async_session)
) -> List[SourceResponse]:
    return await get_sources_list(session)

@router.post("/")
async def add_document(

        session: AsyncSession = Depends(get_async_session)
):
    pass


@router.get("/")
async def get_documents_from_source(
        source_id: UUID,
        session: AsyncSession = Depends(get_async_session)
):
    pass


@router.get("/document/")
async def get_document(
        document_id: UUID,
        session: AsyncSession = Depends(get_async_session)
):
    pass


@router.post("/document/vector/")
async def create_doc_vector(
        document_id: UUID,
        session: AsyncSession = Depends(get_async_session)
):
    pass
