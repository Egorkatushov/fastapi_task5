from fastapi import APIRouter, Depends, status, HTTPException
from pydantic import ValidationError
from typing import List

from ..schemas.user import User, UserCreate, UserUpdate
from ..domain.user.use_case.get_user import GetUserUseCase
from ..domain.user.use_case.get_users import GetUsersUseCase
from ..domain.user.use_case.create_user import CreateUserUseCase
from ..domain.user.use_case.update_user import UpdateUserUseCase
from ..domain.user.use_case.delete_user import DeleteUserUseCase
from ..core.exceptions.user_exceptions import (
    UserNotFoundByIdException,
    UserUsernameIsNotUniqueException,
    UserEmailIsNotUniqueException,
    UserAlreadyExistsException
)

# ИМПОРТ ЗАВИСИМОСТИ АВТОРИЗАЦИИ
from .deps import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


# --- НОВЫЙ ЭНДПОИНТ: ПОЛУЧЕНИЕ СВОЕГО ПРОФИЛЯ ---
@router.get(
    "/me",
    # Используем ту же схему User, что и для обычного получения юзера
    response_model=User,
    status_code=status.HTTP_200_OK,
    operation_id="users_get_me"
)
async def get_me(
        current_user: User = Depends(get_current_user)
) -> User:
    """
    Возвращает информацию о текущем авторизованном пользователе на основе JWT токена
    """
    return current_user


# --- ЗАЩИЩЕННЫЙ СПИСОК ПОЛЬЗОВАТЕЛЕЙ ---
@router.get(
    "/",
    response_model=List[User],
    status_code=status.HTTP_200_OK,
    operation_id="users_get_all"
)
async def get_all_users(
        use_case: GetUsersUseCase = Depends(),
        current_user: User = Depends(get_current_user)  # Только для авторизованных
) -> List[User]:
    return await use_case.execute()


@router.get("/", response_model=List[User])
async def get_all_users(
        use_case: GetUsersUseCase = Depends(),
        current_user: User = Depends(get_current_user)
) -> List[User]:
    # Только админ или персонал видит всех
    if not current_user.is_superuser and not current_user.is_staff:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ запрещен"
        )
    return await use_case.execute()


# --- ПУБЛИЧНАЯ РЕГИСТРАЦИЯ ---
@router.post(
    "/",
    response_model=User,
    status_code=status.HTTP_201_CREATED,
    operation_id="users_create"
)
async def create_user(
        user_data: UserCreate,
        use_case: CreateUserUseCase = Depends()
) -> User:
    # Оставляем без Depends(get_current_user), чтобы люди могли регистрироваться
    try:
        return await use_case.execute(user_data=user_data)
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=e.errors()
        )
    except UserAlreadyExistsException as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=e.get_detail()
        )
    except (UserUsernameIsNotUniqueException, UserEmailIsNotUniqueException) as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=e.get_detail()
        )


# --- ЗАЩИЩЕННОЕ ОБНОВЛЕНИЕ ---
@router.put(
    "/{user_id}",
    response_model=User,
    status_code=status.HTTP_200_OK,
    operation_id="users_update"
)
async def update_user(
        user_id: int,
        user_data: UserUpdate,
        use_case: UpdateUserUseCase = Depends(),
        current_user: User = Depends(get_current_user)  # Защита
) -> User:
    # Логика: пользователь может редактировать только САМОГО СЕБЯ
    if current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Вы не можете редактировать чужой профиль"
        )

    try:
        return await use_case.execute(user_id=user_id, user_data=user_data)
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=e.errors()
        )
    except UserNotFoundByIdException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.get_detail()
        )
    except (UserUsernameIsNotUniqueException, UserEmailIsNotUniqueException) as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=e.get_detail()
        )



@router.delete(
    "/{user_id}",
    status_code=status.HTTP_200_OK,
    operation_id="users_delete"
)
async def delete_user(
        user_id: int,
        use_case: DeleteUserUseCase = Depends(),
        current_user: User = Depends(get_current_user)
) -> dict:
    # НОВАЯ ЛОГИКА:
    # Если ты НЕ админ И пытаешься удалить НЕ себя -> Ошибка 403
    if not current_user.is_superuser and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав. Удалять чужие профили может только администратор."
        )

    try:
        return await use_case.execute(user_id=user_id)
    except UserNotFoundByIdException as e:
        raise HTTPException(status_code=404, detail=e.get_detail())