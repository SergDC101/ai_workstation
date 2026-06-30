from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from starlette import status

from src.auth.manager import create_access_token, get_current_user, ACCESS_TOKEN_EXPIRE_MINUTES, authenticate_user
from src.auth.models import User
from src.auth.schemas import Token
from src.database import get_db

router = APIRouter(tags=["Авторизация"])


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Аутентификация и получение токена"""
    user = authenticate_user(db, form_data.username, form_data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Обновляем last_login
    user.last_login = datetime.utcnow()
    db.commit()

    # Создаем токен
    access_token = create_access_token(data={"sub": user.id})

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }


@router.get("/protected")
async def protected_route(current_user: User = Depends(get_current_user)):
    """Пример защищенного маршрута"""
    return {
        "message": f"Hello {current_user.username}, you have access to protected route!",
        "timestamp": datetime.utcnow().isoformat()
    }

