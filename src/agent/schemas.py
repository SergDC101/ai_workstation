from typing import Optional, Dict, Any, List
from uuid import UUID

from pydantic import BaseModel, Field


class CreateAgentRequest(BaseModel):
    name: str
    model_id: UUID
    name: str
    system_prompt: str
    max_tokens: int
    temperature: float

class UpdateAgentRequest(BaseModel):
    name: Optional[str] = None
    model_id: Optional[UUID] = None
    system_prompt: Optional[str] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None

class AgentResponseList(BaseModel):
    uuid: UUID
    name: str
    provider: str
    model: str

class SourceShort(BaseModel):
    uuid: UUID
    name: str

class McpServerShort(BaseModel):
    uuid: UUID
    name: str

class AgentResponse(BaseModel):
    uuid: UUID
    name: str
    provider: str
    model: str
    system_prompt: str
    max_tokens: int
    temperature: float
    sources: list[SourceShort] = []
    mcp_servers: list[McpServerShort] = []

class SourcesRequest(BaseModel):
    source_ids: List[UUID]

