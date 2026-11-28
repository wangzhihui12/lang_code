import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import AppError, AuthError, ConflictError
from src.core.security import create_access_token, hash_password, verify_password
from src.dao.user_dao import UserDao
from src.dto.user_dto import (
    LoginRequest,
    TokenResponse,
    UserCreateRequest,
    UserDto,
    UserUpdateRequest,
)
from src.models.users import User
from src.services.base_service import BaseService


class UserService(BaseService):
    def __init__(self, db: AsyncSession):
        super().__init__(UserDao(db), UserDto)
        self.dao: UserDao = self.dao  # type: ignore[assignment]

    async def get_user_by_username(self, username: str) -> User | None:
        return await self.dao.get_user_by_username(username)

    async def login(self, request: LoginRequest) -> TokenResponse:
        username = request.username.strip()
        user = await self.dao.get_user_by_username(username)
        if not user:
            raise AuthError("用户名或密码错误")
        if not verify_password(request.password, user.hashed_password):
            raise AuthError("用户名或密码错误")
        if not user.is_active:
            raise AuthError("账号已被禁用")
        return TokenResponse(
            access_token=create_access_token(str(user.id)),
            token_type="bearer",
            user=UserDto.model_validate(user),
        )

    def to_dto(self, user: User) -> UserDto:
        return UserDto.model_validate(user)

    async def get_user_page(self, page: int, page_size: int) -> dict:
        users, total = await self.dao.get_all(page, page_size)
        offset = (page - 1) * page_size
        return {
            "list": [UserDto.model_validate(u) for u in users],
            "total": total,
            "has_more": offset + len(users) < total,
        }

    async def create_user(self, request: UserCreateRequest) -> UserDto:
        username = request.username.strip()
        if not username:
            raise AppError("用户名不能为空")
        existed = await self.dao.get_user_by_username(username)
        if existed:
            raise ConflictError("用户名已存在")
        if request.role not in ("agent", "reviewer", "admin"):
            raise AppError("角色只能是 agent / reviewer / admin")
        user = await self.dao.create_user(
            username=username,
            hashed_password=hash_password(request.password),
            display_name=request.display_name or username,
            role=request.role,
            is_active=request.is_active,
        )
        return UserDto.model_validate(user)

    async def update_user(
        self, user_id: str, request: UserUpdateRequest
    ) -> UserDto:
        user = await self.dao.get_by_primary_key(uuid.UUID(user_id))
        if not user:
            raise AppError("用户不存在", )
        if request.display_name is not None:
            user.display_name = request.display_name
        if request.role is not None:
            if request.role not in ("agent", "reviewer", "admin"):
                raise AppError("角色只能是 agent / reviewer / admin")
            user.role = request.role
        if request.is_active is not None:
            user.is_active = request.is_active
        await self.dao.db.commit()
        await self.dao.db.refresh(user)
        return UserDto.model_validate(user)

    async def set_active(self, user_id: str, is_active: bool) -> UserDto:
        user = await self.dao.toggle_active(uuid.UUID(user_id), is_active)
        if not user:
            raise AppError("用户不存在")
        return UserDto.model_validate(user)
