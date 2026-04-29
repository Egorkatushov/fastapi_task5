# src/domain/user/use_case/create_user.py
from ....infrastructure.sqlite.database import database
from ....infrastructure.sqlite.repositories.user_repository import UserRepository
from ....schemas.user import UserCreate, User
from ....core.exceptions.user_exceptions import (
    UserUsernameIsNotUniqueException,
    UserEmailIsNotUniqueException,
    UserAlreadyExistsException
)
# ИМПОРТИРУЕМ функцию хеширования
from ....core.security import hash_password
from sqlalchemy.exc import IntegrityError


class CreateUserUseCase:
    def __init__(self):
        self._database = database
        self._repo = UserRepository()

    async def execute(self, user_data: UserCreate) -> User:
        with self._database.session() as session:
            # 1. Проверка уникальности username
            existing_username = self._repo.get_by_username(session, user_data.username)
            if existing_username:
                raise UserUsernameIsNotUniqueException(user_data.username)

            # 2. Проверка уникальности email
            existing_email = self._repo.get_by_email(session, user_data.email)
            if existing_email:
                raise UserEmailIsNotUniqueException(user_data.email)

            # 3. ХЕШИРУЕМ ПАРОЛЬ ПЕРЕД СОХРАНЕНИЕМ
            # Это превратит "12345" в что-то вроде "$2b$12$..."
            user_data.password = hash_password(user_data.password)

            try:
                # ВАЖНО: убедитесь, что ваш репозиторий принимает user_data
                # и создает запись. ID обычно присваивается БД автоматически.
                user = self._repo.create(session, user_data)
                return User.model_validate(user)
            except IntegrityError:
                session.rollback()
                # Если упало на уникальности, которую мы не проверили
                raise UserAlreadyExistsException(user_data.username)