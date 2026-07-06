from typing import Optional, Any
from uuid import UUID

from fastapi_users import schemas
from pydantic import model_validator, ConfigDict, Field


class UserRead(schemas.BaseUser[UUID]):
    email: str
    is_active: bool = True
    is_superuser: bool = False
    is_verified: bool = False

    class Config:
        from_attributes = True
        json_encoders = {
            UUID: str  # конвертировать UUID в строку при JSON сериализации
        }



class UserCreate(schemas.BaseUserCreate):
    email: str
    password: str
    is_active: Optional[bool] = True
    is_superuser: Optional[bool] = False
    is_verified: Optional[bool] = False


