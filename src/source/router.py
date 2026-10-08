from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.base_config import current_user
from src.auth.models import User
from src.database import get_async_session
from src.doc_converter.schemas import SplitMode
from src.source.manager import create_new_source, get_sources_list, create_document, get_unique_groups_by_source, \
    get_document_info_by_group, delete_source_by_id, delete_documents_by_group, search_relevant_docs_vector
from src.source.schemas import SourceResponse, CreateSourceRequest

router = APIRouter(prefix="/source", tags=["Source & Documents"])

@router.post("/")
async def create_source(
        request: CreateSourceRequest,
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
):
    return await create_new_source(request.name, request.model_id, session)

@router.get("/", description="Получить список источников")
async def get_source(
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
) -> List[SourceResponse]:
    return await get_sources_list(session)

@router.delete("/{source_id}", description="Удалить источник")
async def delete_source(
    source_id: UUID,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await delete_source_by_id(source_id, session)

@router.post("/{source_id}/document")
async def add_document_sync(
        source_id: UUID,
        file: UploadFile = File(..., description="Файл для конвертации"),
        split_mode: SplitMode = Form(SplitMode.NONE, description="Режим разбиения текста"),
        chunk_size: int = Form(1000, description="Размер чанка в символах (для режима chunks)", ge=100, le=10000),
        chunk_overlap: int = Form(200, description="Перекрытие между чанками (для режима chunks)", ge=0, le=1000),
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
):
    return await create_document(source_id, file, split_mode,
                                 chunk_size, chunk_overlap, session)

@router.get("/{source_id}/document/")
async def get_document_list(
        source_id: UUID,
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
):
    return await get_unique_groups_by_source(source_id, session)

@router.get("/document/{group_id}")
async def get_document_info(
        group_id: UUID,
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
):
    return await get_document_info_by_group(group_id, session)


@router.delete("/document/{group_id}")
async def get_document_info(
        group_id: UUID,
        user_info: User = Depends(current_user),
        session: AsyncSession = Depends(get_async_session)
):
    return await delete_documents_by_group(group_id, session)

@router.post("/search/")
async def search_relevant_docs(
    sources: UUID,
    question: str,
    user_info: User = Depends(current_user),
    session: AsyncSession = Depends(get_async_session)
):
    return await search_relevant_docs_vector(sources, question, session)
