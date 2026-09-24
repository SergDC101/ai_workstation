from datetime import datetime
from typing import List, Any, Dict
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

class CreateMcpServerRequest(BaseModel):
    name: str
    url: str


class McpServerResponse(BaseModel):
    uuid: UUID
    name: str
    url: str

class McpServerResponseMCP(BaseModel):
    uuid: UUID
    name: str
    url: str
    tools: List[Dict[str, Any]]

class AgentShort(BaseModel):
    uuid: UUID
    name: str