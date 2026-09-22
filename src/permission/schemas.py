from datetime import datetime
from typing import List
from uuid import UUID

from pydantic import BaseModel

class AvailableWorkstation(BaseModel):
    """Рабочая станция, доступная для привязки к токену Chatwoot."""
    id: int
    agent_id: UUID
    external_token: UUID
    created_at: datetime

    class Config:
        from_attributes = True


class TokenWorkstationsResponse(BaseModel):
    token_chatwoot: str
    name: str
    available_workstations: List[AvailableWorkstation]

class PermissionResponse(BaseModel):
    uuid: UUID
    chatwoot_name: str
    agent_id: UUID
    external_token: str
    date_create: datetime
    date_update: datetime | None


class AgentShort(BaseModel):
    uuid: UUID
    name: str


class PermissionDetailResponse(BaseModel):
    uuid: UUID
    agent: AgentShort
    external_token: str
    date_create: datetime
    date_update: datetime | None