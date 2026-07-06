from fastapi import APIRouter, Depends

from src.auth.base_config import fastapi_users, auth_backend, current_user
from src.auth.models import User
from src.auth.schemas import UserRead, UserCreate

router = APIRouter(tags=['Auth'])

router.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/auth/jwt",
)


router.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
    prefix="/auth",
)



