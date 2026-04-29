from fastapi import FastAPI, Depends
from starlette.middleware.cors import CORSMiddleware

# Импортируем роутер авторизации (который мы создали ранее)
from .api.auth import router as auth_router
# Импортируем зависимость для проверки токена
from .api.deps import get_current_user

from .api.base import router as base_router
from .api.user import router as user_router
from .api.category import router as category_router
from .api.location import router as location_router
from .api.post import router as post_router
from .api.comment import router as comment_router

def create_app() -> FastAPI:
    app = FastAPI(
        title="Blog API",
        description="API для блога с JWT авторизацией",
        version="1.0.0"
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 1. Роутер авторизации (всегда публичный, чтобы можно было залогиниться)
    app.include_router(auth_router)

    # 2. Публичные роутеры (доступны всем)
    app.include_router(base_router)

    # 3. Защищенные роутеры (Вариант А: Защитить ВЕСЬ роутер целиком)
    # Если вы хотите, чтобы КАТЕГОРИИ могли видеть только залогиненные пользователи:
    app.include_router(
        category_router,
        dependencies=[Depends(get_current_user)]
    )

    # 4. Смешанные роутеры (Вариант Б: Защита внутри самих файлов роутов)
    # Для постов и комментариев лучше оставить их тут публичными,
    # а в файлах api/post.py добавить Depends(get_current_user) только на POST/PUT/DELETE методы.
    app.include_router(user_router)
    app.include_router(location_router)
    app.include_router(post_router)
    app.include_router(comment_router)

    return app