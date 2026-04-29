from typing import Optional, List
from sqlalchemy.orm import Session
from ..models.user import User
from ....schemas.user import UserCreate, UserUpdate


class UserRepository:
    def __init__(self):
        self.model = User

    def get(self, session: Session, user_id: int) -> Optional[User]:
        return session.get(self.model, user_id)

    def get_by_id(self, session: Session, user_id: int) -> Optional[User]:
        return self.get(session, user_id)

    def get_by_username(self, session: Session, username: str) -> Optional[User]:
        return session.query(self.model).filter(self.model.username == username).first()

    def get_by_email(self, session: Session, email: str) -> Optional[User]:
        return session.query(self.model).filter(self.model.email == email).first()

    def get_all(self, session: Session) -> List[User]:
        return session.query(self.model).all()

    def create(self, session: Session, user_data: UserCreate) -> User:
        """
        Создать нового пользователя.
        Автоматически фильтрует поля, которых нет в SQLAlchemy модели.
        """
        # Превращаем Pydantic схему в словарь
        data = user_data.model_dump()

        # Получаем список колонок, которые реально существуют в таблице базы данных
        allowed_columns = self.model.__table__.columns.keys()

        # Оставляем только те данные, для которых есть колонки в БД
        # Это предотвратит ошибку "invalid keyword argument" для last_login, first_name и т.д.
        filtered_data = {k: v for k, v in data.items() if k in allowed_columns}

        # Создаем экземпляр модели только с валидными полями
        user = self.model(**filtered_data)

        session.add(user)
        session.flush()  # Используем flush, чтобы получить ID, если он генерируется БД
        return user

    def update(self, session: Session, user_id: int, user_data: UserUpdate) -> Optional[User]:
        user = self.get(session, user_id)
        if not user:
            return None

        # Превращаем данные обновления в словарь, исключая неустановленные поля
        update_data = user_data.model_dump(exclude_unset=True)

        # Список колонок в БД для проверки
        allowed_columns = self.model.__table__.columns.keys()
        forbidden_fields = ['id', 'date_joined']

        for field, value in update_data.items():
            # Проверяем, что поле есть в БД и его можно менять
            if field in allowed_columns and field not in forbidden_fields:
                if value is not None:
                    setattr(user, field, value)

        return user

    def delete(self, session: Session, user_id: int) -> bool:
        user = self.get(session, user_id)
        if user:
            session.delete(user)
            return True
        return False