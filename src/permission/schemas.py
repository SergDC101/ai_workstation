from datetime import datetime
from uuid import UUID

from pydantic import BaseModel



class PermissionResponse(BaseModel):
    uuid: UUID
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