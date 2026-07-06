from uuid import UUID

from pydantic import BaseModel


class CreateAgentRequest(BaseModel):
    name: str
    model_id: UUID
    name: str
    system_prompt: str
    max_tokens: int
    temperature: float

class AgentResponse(BaseModel):
    uuid: UUID
    name: str
    provider: str
    model: str
    system_prompt: str
    max_tokens: int
    temperature: float