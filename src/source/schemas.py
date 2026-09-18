from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel


class CreateSourceRequest(BaseModel):
    name: str
    model_id: UUID

class CreateSourceResponse(BaseModel):
    status: str
    message: Optional[str]
    uuid: Optional[UUID]


class SourceResponse(BaseModel):
    uuid: UUID
    name: str
    provider: str
    model: str
    # count_doc: int

