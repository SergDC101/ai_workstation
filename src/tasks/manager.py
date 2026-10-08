from typing import List, Any, Dict, Optional

from fastapi import HTTPException
from sqlalchemy import select, and_, UUID
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.agent.models import agent
from src.api.llm.llm_service import LLMService
from src.api.qdrant import QdrantManager
from src.client.models import client
from src.database import get_async_session, async_session_maker
from src.permission.models import source_agent, permission
from src.provider.models import provider_model, provider, model, mcp_server, mcp_server_agent
from src.source.manager import search_relevant_docs_vector
from src.source.models import source

llm = LLMService()
manager = QdrantManager()
session = async_session_maker()

async def check_token(external_token, auth_token):

    # 1. Приводим external_token к строке (в БД он хранится как String)
    external_token = str(external_token)

    if not external_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "message": "external_token обязателен"
            }
        )

    # 2. Находим клиента по auth_token
    client_query = select(client).where(client.c.auth_token == auth_token)
    client_result = await session.execute(client_query)
    found_client = client_result.first()

    if not found_client:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "status": "error",
                "message": "Клиент с таким token не найден"
            }
        )

    # 3. Находим permission по external_token и проверяем, что он принадлежит этому клиенту
    permission_query = select(permission).where(
        permission.c.external_token == external_token
    )
    permission_result = await session.execute(permission_query)
    found_permission = permission_result.first()

    if not found_permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "status": "error",
                "message": "Разрешение с таким external_token не найдено"
            }
        )

    # 4. Проверяем, что permission.client_id совпадает с найденным клиентом
    if found_permission.client_id != found_client.uuid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "status": "error",
                "message": "external_token не принадлежит этому клиенту"
            }
        )



async def process_client_question(
    external_token: UUID,
    question: str,
    data: Optional[Dict[str, Any]] = None,
    history: List[Dict[str, str]] = None
):
    external_token = str(external_token)
    # 2. Получаем полную информацию об агенте, провайдере и модели
    stmt = (
        select(
            # Данные агента
            agent.c.uuid.label('agent_id'),
            agent.c.name.label('agent_name'),
            agent.c.system_prompt,
            agent.c.max_tokens,
            agent.c.temperature,
            # Данные provider_model (промежуточная таблица)
            provider_model.c.id.label('provider_model_id'),
            provider_model.c.model_type,
            # Данные модели (из таблицы model)
            model.c.uuid.label('model_uuid'),
            model.c.name.label('model_name'),
            # Данные провайдера
            provider.c.uuid.label('provider_id'),
            provider.c.name.label('provider_name'),
        )
        # JOIN: permission -> agent
        .join(permission, permission.c.agent_id == agent.c.uuid)
        # JOIN: agent -> provider_model (по составному ключу)
        .join(
            provider_model,
            and_(
                provider_model.c.id == agent.c.provider_model_id,
                provider_model.c.provider_id == agent.c.provider_id
            )
        )
        # JOIN: provider_model -> model (НОВЫЙ JOIN)
        .join(model, model.c.uuid == provider_model.c.model_id)
        # JOIN: agent -> provider
        .join(provider, provider.c.uuid == agent.c.provider_id)
        .where(
            and_(
                permission.c.external_token == external_token,
                provider_model.c.model_type == "chat"  # проверка типа модели
            )
        )
    )

    result = await session.execute(stmt)
    row = result.first()

    if not row:
        return None

    agent_data = {
        'agent_id': row.agent_id,
        'agent_name': row.agent_name,
        'system_prompt': row.system_prompt,
        'max_tokens': row.max_tokens,
        'temperature': row.temperature,
        'provider_model_id': row.provider_model_id,
        'model_type': row.model_type,
        'model_uuid': row.model_uuid,
        'model_name': row.model_name,  # теперь берется из model.name
        'provider_id': row.provider_id,
        'provider_name': row.provider_name,
    }
    if not agent_data:
        print("Неверный или неактивный токен")
        # return {
        #     "status": "error",
        #     "answer": "Неверный или неактивный токен",
        #     "data": data
        # }


    # 3. Получаем список источников (названий коллекций) агента
    stmt = (
        select(source.c.uuid)
        .join(source_agent, source_agent.c.source_id == source.c.uuid)
        .where(source_agent.c.agent_id == agent_data['agent_id'])
    )

    result = await session.execute(stmt)
    sources = [row[0] for row in result.all()]

    # 3.1. Получаем список MCP-серверов агента
    mcp_stmt = (
        select(mcp_server.c.url)
        .join(mcp_server_agent, mcp_server_agent.c.mcp_server_uuid == mcp_server.c.uuid)
        .where(mcp_server_agent.c.agent_uuid == agent_data['agent_id'])
    )

    mcp_result = await session.execute(mcp_stmt)
    mcp_tools = [row[0] for row in mcp_result.all()]

    # 4. Получаем параметры LLM из базы
    # Приоритет: параметры агента -> параметры провайдера -> дефолтные значения

    llm_params = {
        'model_name': agent_data['model_name'],
        'provider_name': agent_data['provider_name'],
        'system_prompt': agent_data.get('system_prompt') or "",
        'temperature': agent_data.get('temperature') if agent_data.get('temperature') is not None else 0.3,
        'max_tokens': agent_data.get('max_tokens') if agent_data.get('max_tokens') is not None else 500,
        'context_limit': 5,  # можно вынести в настройки
    }

    # 5. Поиск релевантных документов в Qdrant
    context_docs = []
    warnings = []

    if not sources:
        warnings.append("У агента нет привязанных источников")
    else:
        try:
            context_docs = await search_relevant_docs_vector(
                sources=sources[0],
                question=question,
                session=session,
            )
            if not context_docs:
                warnings.append("Релевантные документы не найдены")
        except Exception as e:
            warnings.append(f"Ошибка поиска документов: {str(e)}")

    # 6. Формируем контекст из документов
    if context_docs:
        context_parts = []
        for i, doc in enumerate(context_docs, 1):
            payload = doc.get('payload', {})
            text = payload.get('text', '')
            score = doc.get('score', 0)
            page = payload.get('page')

            header = f"[Документ {i} | Релевантность: {score:.3f}"
            if page is not None:
                header += f" | Страница: {page}"
            header += "]"

            context_parts.append(f"{header}\n{text}")
        context = "\n\n---\n\n".join(context_parts)
    else:
        context = ""


    # 7. Вызов LLM с параметрами из базы
    try:
        llm_response = await llm.generate_response(
            prompt=question,
            model=llm_params['model_name'],
            history=history,
            context=context,
            system_prompt=llm_params['system_prompt'],
            temperature=llm_params['temperature'],
            max_tokens=llm_params['max_tokens'],
            provider_name = llm_params['provider_name'],
            mcp_tools=mcp_tools,
            meta_data=data
        )

    except Exception as e:
        return {
                "status": "error",
                "answer": f"Ошибка при генерации ответа: {str(e)}",
                "data": data
        }

    return {
        "status": "success",
        "answer": llm_response.text,
        "data": data
    }

