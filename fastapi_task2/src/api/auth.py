from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm  # Добавляем этот импорт
from ..schemas.token import Token
from ..core.security import create_access_token, verify_password
from ..infrastructure.sqlite.database import database
from ..infrastructure.sqlite.repositories.user_repository import UserRepository

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("/login", response_model=Token)
async def login(
    # Заменяем LoginRequest на OAuth2PasswordRequestForm
    # Теперь FastAPI будет искать данные в полях формы (как хочет Swagger)
    form_data: OAuth2PasswordRequestForm = Depends(),
    repo: UserRepository = Depends()
):
    with database.session() as session:
        # ВАЖНО: Swagger передает email в поле form_data.username
        user = repo.get_by_email(session, form_data.username)

        if not user or not verify_password(form_data.password, user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Неверный username или пароль",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Создаем токен
        access_token = create_access_token(subject=str(user.id))

        return {
            "access_token": access_token,
            "token_type": "bearer"
        }