from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.APIContract import APIContract
from src.core.exceptions import AppError
from src.core.security import create_access_token, get_current_user, require_roles
from src.db.pg_db import get_db
from src.dto.user_dto import (
    LoginRequest,
    TokenResponse,
    UserCreateRequest,
    UserDto,
    UserUpdateRequest,
)
from src.services.user_service import UserService

router = APIRouter(prefix="/auth", tags=["用户认证"])


def _raise_http_error(error: AppError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.post("/login", description="用户登录")
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    try:
        result = await UserService(db).login(body)
    except AppError as error:
        _raise_http_error(error)
    return APIContract.success(result)


@router.get("/me", description="获取当前登录用户信息")
async def me(current_user=Depends(get_current_user)):
    return APIContract.success(UserDto.model_validate(current_user))


@router.get("/users", description="用户列表（分页，需 admin）")
async def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user=Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
):
    return APIContract.success(
        await UserService(db).get_user_page(page, page_size)
    )


@router.post("/users", description="新增用户（需 admin）")
async def create_user(
    request: UserCreateRequest,
    current_user=Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await UserService(db).create_user(request)
    except AppError as error:
        _raise_http_error(error)
    return APIContract.success(result)


@router.patch("/users/{user_id}", description="更新用户角色/状态（需 admin）")
async def update_user(
    user_id: str = Path(description="用户 ID"),
    request: UserUpdateRequest = Body(default=None, description="更新字段"),
    current_user=Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
):
    if request is None:
        request = UserUpdateRequest()
    try:
        result = await UserService(db).update_user(user_id, request)
    except AppError as error:
        _raise_http_error(error)
    return APIContract.success(result)


@router.post("/refresh", description="刷新 Access Token")
async def refresh_token(
    current_user=Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    return APIContract.success(
        TokenResponse(
            access_token=create_access_token(str(current_user.id)),
            token_type="bearer",
            user=UserDto.model_validate(current_user),
        )
    )


@router.post("/logout", description="登出（客户端清除 Token）")
async def logout(current_user=Depends(get_current_user)):
    return APIContract.success({"message": "已登出"})
