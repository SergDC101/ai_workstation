from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional


class CreateClientRequest(BaseModel):
    name: str


class UpdateClientRequest(BaseModel):
    name: Optional[str] = None
    auth_token: Optional[UUID] = None


class ClientResponse(BaseModel):
    uuid: UUID
    name: str
    auth_token: UUID
    date_update: Optional[datetime] = None