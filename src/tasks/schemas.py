from typing import Optional, Dict, Any, List
from uuid import UUID

from pydantic import BaseModel, Field


class GenerateAnswerRequest(BaseModel):
    external_token: UUID = Field(..., description="Внешний токен агента")
    question: str = Field(...,description="Вопрос клиента")
    history: Optional[List[Dict[str, str]]] = Field(None,description="История диалога (опционально)")
    data: Optional[Dict[str, Any]] = Field(default_factory=dict,description="Произвольные данные (метаданные, контекст и т.д.)")
    reply_to: str = Field(...,description="Очередь пересылки сообщения")