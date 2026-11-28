import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.dao.base_dao import BaseDao
from src.models.users import User


class UserDao(BaseDao):
    def __init__(self, db: AsyncSession):
        super().__init__(db, User)

    async def get_user_by_username(self, username: str) -> User | None:
        stmt = select(User).where(User.username == username)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self, page: int = 1, page_size: int = 20
    ) -> tuple[list[User], int]:
        offset = (page - 1) * page_size
        query = select(User).order_by(User.created_at.desc()).offset(offset).limit(page_size)
        count_query = select(func.count(User.id))
        result = await self.db.execute(query)
        total = await self.db.execute(count_query)
        return result.scalars().all(), total.scalar_one()

    async def create_user(
        self,
        username: str,
        hashed_password: str,
        display_name: str | None = None,
        role: str = "agent",
        is_active: bool = True,
    ) -> User:
        user = User(
            username=username,
            hashed_password=hashed_password,
            display_name=display_name,
            role=role,
            is_active=is_active,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def toggle_active(self, user_id: uuid.UUID, is_active: bool) -> User | None:
        user = await self.db.get(User, user_id)
        if not user:
            return None
        user.is_active = is_active
        await self.db.commit()
        await self.db.refresh(user)
        return user
