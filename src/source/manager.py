import uuid
from datetime import datetime
from typing import List
from uuid import UUID

from fastapi import Depends, HTTPException, UploadFile, File, Form
from sqlalchemy import select, and_, insert, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.api.llm.llm_service import LLMService
from src.api.qdrant import QdrantManager
from src.database import get_async_session
from src.doc_converter.manager import file_split
from src.doc_converter.schemas import SplitMode
from src.provider.models import provider_model, provider, model
from src.source.models import source, document
from src.source.schemas import CreateSourceResponse, SourceResponse

manager = QdrantManager()


async def create_new_source(
        name: str,
        model_id: UUID,
        session: AsyncSession
):
    check_query = select(provider_model).where(
        and_(
            provider_model.c.model_id == model_id,
            provider_model.c.model_type == "embedding"
        )
    )
    check_result = await session.execute(check_query)
    result = check_result.first()

    if not result:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "status": "error",
                "message": "Модель не найдена"
            }
        )

    provider_model_id = result.id
    provider_id = result.provider_id

    # Логика создания коллекции в Qdrant
    manager.create_collection(name, vector_size=768)

    try:
        # Преобразуем данные для вставки
        insert_data = {
            "name": name,
            "provider_id": provider_id,
            "provider_model_id": provider_model_id
        }

        stmt = insert(source).values(**insert_data).returning(source)

        result = await session.execute(stmt)
        await session.commit()

        db_result = result.first()
        return CreateSourceResponse(status="success",
                                    message="Источник успешно создан",
                                    uuid=db_result.uuid)
    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при создании источника: {str(e)}"
        )


async def delete_source_by_id(
        source_id: UUID,
        session: AsyncSession
):
    """
       Удаление источника по UUID
       """
    # Проверяем существование источника
    check_stmt = select(source).where(source.c.uuid == source_id)
    check_result = await session.execute(check_stmt)
    existing_source = check_result.first()

    if not existing_source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"Источник с UUID {source_id} не найден"
            }
        )

    try:
        # Удаляем источник (документы удалятся каскадно благодаря ondelete='CASCADE')
        delete_stmt = delete(source).where(source.c.uuid == source_id)
        await session.execute(delete_stmt)
        await session.commit()

        manager.delete_collection(existing_source.name)

        return {
            "status": "success",
            "message": f"Источник {existing_source.name} успешно удален",
            "uuid": source_id
        }

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при удалении источника: {str(e)}"
            }
        )



async def get_sources_list(session: AsyncSession):
    query = (
        select(
            source.c.uuid,
            source.c.name,
            provider.c.name.label('provider_name'),
            model.c.name.label('model_name')
        )
        .select_from(
            source
            .join(provider, source.c.provider_id == provider.c.uuid)
            .join(provider_model, source.c.provider_model_id == provider_model.c.id)
            .join(model, provider_model.c.model_id == model.c.uuid)
        )
    )

    check_result = await session.execute(query)
    rows = check_result.all()

    sources = [
        SourceResponse(uuid=row.uuid, name=row.name, provider=row.provider_name, model=row.model_name)
        for row in rows
    ]

    return sources


async def create_document(source_id: UUID,
                          file: UploadFile,
                          split_mode: SplitMode,
                          chunk_size: int,
                          chunk_overlap: int,
                          session: AsyncSession):
    texts = await file_split(file, split_mode, chunk_size, chunk_overlap)
    query = (
        select(
            source.c.uuid,
            source.c.name,
            provider.c.name.label('provider_name'),
            model.c.name.label('model_name')
        )
        .select_from(
            source
            .join(provider, source.c.provider_id == provider.c.uuid)
            .join(provider_model, source.c.provider_model_id == provider_model.c.id)
            .join(model, provider_model.c.model_id == model.c.uuid)
        )
        .where(source.c.uuid == source_id)
    )

    result = await session.execute(query)
    row = result.mappings().first()

    if row is None:
        return None

    source_uuid = row['uuid']
    collection_name = row['name']
    provider_name = row['provider_name']
    model_name = row['model_name']
    group_ids = uuid.uuid4()

    llm = LLMService()

    vectors = []
    for el in texts:
        vectors.append(llm.create_embeddings(el, provider_name, model_name))

    response = manager.add_vectors(collection_name, vectors, texts, str(group_ids), file.filename)

    for i in range(len(texts)):
        stmt = insert(document).values(
            uuid=uuid.uuid4(),
            name=file.filename,
            text=texts[i],
            split_type=split_mode,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            source_id=source_uuid,
            date_create=datetime.utcnow(),
            date_update=datetime.utcnow(),
            group_id=group_ids,
            page=i,
            total_pages=len(texts),
            qdrant_uuid=response[i]
        )
        await session.execute(stmt)
        await session.commit()

    if len(response) != 0:
        return {"message": "Документ успешно добавлен в базу", "data": response, "error": False}
    else:
        return {"message": "Не удалось добавить документы в базу", "data": response, "error": True}


async def get_unique_groups_by_source(source_id: UUID,
                                      session: AsyncSession):
    # Получаем уникальные group_id и соответствующие им name и total_pages
    stmt = (
        select(
            document.c.group_id,
            document.c.name,
            document.c.total_pages
        )
        .where(document.c.source_id == source_id)
        .where(document.c.group_id.isnot(None))  # исключаем NULL
        .distinct(document.c.group_id)  # уникальные group_id
    )

    result = await session.execute(stmt)
    return result.mappings().all()


async def get_document_info_by_group(group_id, session: AsyncSession):
    """
    Получение информации о документах по group_id
    Возвращает общие поля и список страниц
    """
    # Получаем все документы с данным group_id
    stmt = (
        select(
            document.c.uuid,
            document.c.split_type,
            document.c.chunk_size,
            document.c.chunk_overlap,
            document.c.text,
            document.c.page,
            document.c.total_pages,
            document.c.qdrant_uuid,
            document.c.name,
            document.c.source_id
        )
        .where(document.c.group_id == group_id)
        .order_by(document.c.page)  # сортируем по страницам
    )

    results = await session.execute(stmt)

    if not results:
        return None

    # Извлекаем общие поля из первого документа
    results = results.mappings().all()
    first_doc = results[0]
    common_info = {
        'group_id': group_id,
        'split_type': first_doc.split_type,
        'chunk_size': first_doc.chunk_size,
        'chunk_overlap': first_doc.chunk_overlap,
        'total_pages': first_doc.total_pages,
        'name': first_doc.name,
        'source_id': first_doc.source_id
    }

    # Собираем информацию по страницам
    pages_info = []
    for row in results:
        pages_info.append({
            'uuid': row.uuid,
            'page': row.page,
            'text': row.text,
            'qdrant_uuid': row.qdrant_uuid
        })

    common_info['pages'] = pages_info

    return common_info


async def delete_documents_by_group(
        group_id: UUID,
        session: AsyncSession
):
    check_stmt = select(func.count()).where(document.c.group_id == group_id)
    count_result = await session.execute(check_stmt)
    doc_count = count_result.scalar()

    if doc_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": f"Документы с group_id {group_id} не найдены"
            }
        )

    # Получаем информацию об источнике для имени коллекции
    source_stmt = (
        select(document.c.source_id, source.c.name)
        .join(source, document.c.source_id == source.c.uuid)
        .where(document.c.group_id == group_id)
        .limit(1)
    )
    source_result = await session.execute(source_stmt)
    source_info = source_result.first()

    if not source_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Источник не найден"
        )

    source_id, source_name = source_info

    try:
        manager.delete_vectors(source_name, str(group_id))

        delete_stmt = delete(document).where(document.c.group_id == group_id)
        result = await session.execute(delete_stmt)
        await session.commit()

        return {
            "status": "success",
            "message": f"Удалено {doc_count} документов из группы {group_id}",
            "group_id": group_id,
            "source_name": source_name,
            "deleted_count": doc_count
        }
    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": f"Ошибка при удалении документов: {str(e)}"
            }
        )

async def search_relevant_docs_vector(
    # Переписать на массив
    sources: UUID,
    question: str,
    session: AsyncSession = Depends(get_async_session)
):
    query = (
        select(
            source.c.uuid,
            source.c.name,
            provider.c.name.label('provider_name'),
            model.c.name.label('model_name')
        )
        .select_from(
            source
            .join(provider, source.c.provider_id == provider.c.uuid)
            .join(provider_model, source.c.provider_model_id == provider_model.c.id)
            .join(model, provider_model.c.model_id == model.c.uuid)
        )
        .where(source.c.uuid == sources)
    )

    result = await session.execute(query)
    row = result.mappings().first()

    if row is None:
        return None

    collection_name = row['name']
    provider_name = row['provider_name']
    model_name = row['model_name']


    llm = LLMService()

    vector = llm.create_embeddings(question, provider_name, model_name)
    result = manager.search_vectors([collection_name], vector, 3)

    return result
