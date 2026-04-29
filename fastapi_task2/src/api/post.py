from fastapi import APIRouter, Depends, status, HTTPException
from pydantic import ValidationError
from typing import List, Optional

from ..schemas.post import Post, PostCreate, PostUpdate
from ..schemas.user import User  # Импортируем схему User
from ..domain.post.use_cases.get_post import GetPostUseCase
from ..domain.post.use_cases.get_posts import GetPostsUseCase
from ..domain.post.use_cases.create_post import CreatePostUseCase
from ..domain.post.use_cases.update_post import UpdatePostUseCase
from ..domain.post.use_cases.delete_post import DeletePostUseCase
from ..core.exceptions.post_exceptions import (
    PostNotFoundByIdException,
    PostAuthorNotFoundException,
    PostCategoryNotFoundException,
    PostLocationNotFoundException,
    PostAlreadyExistsException
)
from ..core.exceptions.user_exceptions import UserNotFoundByIdException as UserNotFoundEx
from ..core.exceptions.category_exceptions import CategoryNotFoundByIdException
from ..core.exceptions.location_exceptions import LocationNotFoundByIdException

# ИМПОРТ ЗАВИСИМОСТИ АВТОРИЗАЦИИ
from .deps import get_current_user

router = APIRouter(prefix="/posts", tags=["Posts"])


@router.get("/", response_model=List[Post], status_code=status.HTTP_200_OK)
async def get_posts(
    category_id: Optional[int] = None,
    location_id: Optional[int] = None,
    author_id: Optional[int] = None,
    use_case: GetPostsUseCase = Depends()
) -> List[Post]:
    # Публичный метод: доступен всем без токена
    return await use_case.execute(category_id=category_id, location_id=location_id, author_id=author_id)


@router.get("/{post_id}", response_model=Post, status_code=status.HTTP_200_OK)
async def get_post(post_id: int, use_case: GetPostUseCase = Depends()) -> Post:
    # Публичный метод: доступен всем без токена
    try:
        return await use_case.execute(post_id=post_id)
    except PostNotFoundByIdException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.get_detail())


@router.post("/", response_model=Post, status_code=status.HTTP_201_CREATED)
async def create_post(
    post_data: PostCreate,
    use_case: CreatePostUseCase = Depends(),
    current_user: User = Depends(get_current_user) # ЗАЩИТА: только для залогиненных
) -> Post:
    try:
        # Принудительно устанавливаем author_id из токена,
        # чтобы пользователь не мог создать пост от чужого имени
        post_data.author_id = current_user.id
        return await use_case.execute(post_data=post_data)
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=e.errors())
    except PostAlreadyExistsException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.get_detail())
    except (UserNotFoundEx, PostAuthorNotFoundException) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.get_detail())
    except (CategoryNotFoundByIdException, PostCategoryNotFoundException) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.get_detail())
    except (LocationNotFoundByIdException, PostLocationNotFoundException) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.get_detail())


@router.put("/{post_id}", response_model=Post, status_code=status.HTTP_200_OK)
async def update_post(
    post_id: int,
    post_data: PostUpdate,
    use_case: UpdatePostUseCase = Depends(),
    get_post_use_case: GetPostUseCase = Depends(), # Нужен для проверки авторства
    current_user: User = Depends(get_current_user) # ЗАЩИТА
) -> Post:
    try:
        # Проверка авторства:
        existing_post = await get_post_use_case.execute(post_id=post_id)
        if existing_post.author_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Вы не можете редактировать чужой пост"
            )

        return await use_case.execute(post_id=post_id, post_data=post_data)
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=e.errors())
    except PostNotFoundByIdException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.get_detail())


@router.delete("/{post_id}", status_code=status.HTTP_200_OK)
async def delete_post(
    post_id: int,
    use_case: DeletePostUseCase = Depends(),
    get_post_use_case: GetPostUseCase = Depends(), # Нужен для проверки авторства
    current_user: User = Depends(get_current_user) # ЗАЩИТА
) -> dict:
    try:
        # Проверка авторства:
        existing_post = await get_post_use_case.execute(post_id=post_id)
        if existing_post.author_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Вы не можете удалить чужой пост"
            )

        return await use_case.execute(post_id=post_id)
    except PostNotFoundByIdException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.get_detail())