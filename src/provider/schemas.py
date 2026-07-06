from typing import List
from uuid import UUID

from pydantic import BaseModel


class ProviderResponse(BaseModel):
    uuid: UUID
    name: str

class LLMModelBase(BaseModel):
    uuid: UUID
    name: str

class ModelsResponse(BaseModel):
    chat: List[LLMModelBase]
    embedding: List[LLMModelBase]

