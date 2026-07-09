from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_async_session
from src.doc_converter.schemas import SplitMode
from src.source.manager import create_new_source, get_sources_list, create_document
from src.source.schemas import SourceResponse

router = APIRouter(prefix="/source", tags=["Source & Documents"])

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

@router.post("/{source_id}/document")
async def add_document_sync(
        source_id: UUID,
        file: UploadFile = File(..., description="Файл для конвертации"),
        split_mode: SplitMode = Form(SplitMode.NONE, description="Режим разбиения текста"),
        chunk_size: int = Form(1000, description="Размер чанка в символах (для режима chunks)", ge=100, le=10000),
        chunk_overlap: int = Form(200, description="Перекрытие между чанками (для режима chunks)", ge=0, le=1000),
        session: AsyncSession = Depends(get_async_session)
):
    return await create_document(source_id, file, split_mode,
                                 chunk_size, chunk_overlap, session)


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


@router.post("/document/vector/{document_id}")
async def create_doc_vector(
        document_id: UUID,
        session: AsyncSession = Depends(get_async_session)
):
    pass
