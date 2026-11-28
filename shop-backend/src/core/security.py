import uuid
from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.setting import get_settings
from src.db.pg_db import get_db
from src.models.users import User

# 与 SQL 种子数据里 pgcrypto 生成的 bcrypt 哈希兼容
_password_hasher = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 模块加载时预计算一次，登录时用户不存在也走同样的 verify 路径，
# 避免耗时差异泄露邮箱是否注册
_DUMMY_PASSWORD_HASH = _password_hasher.hash("__timing_protection_dummy__")


def hash_password(raw: str) -> str:
    return _password_hasher.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    if not hashed:
        return False
    return _password_hasher.verify(raw, hashed)


# 签发时：payload 里放 sub（用户 id 的字符串）和 exp（过期时间），
# 用 jwt_secret + HS256 做对称签名。
def create_access_token(subject: str) -> str:
    settings = get_settings()
    expire = datetime.now(UTC) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


# 负责 JWT 的“验证 + 解包”：给你一串 token，它判断这串 token 是不是本服务签发的、
# 有没有过期，并取出里面代表用户身份的 sub。
def decode_access_token(token: str) -> str | None:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except JWTError:
        return None
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        return None
    return subject


def dummy_password_hash() -> str:
    return _DUMMY_PASSWORD_HASH


# OAuth2 密码流：前端在 Authorization 头携带 Bearer <token>。
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """从 JWT 解析并返回当前登录用户；失败抛 401。"""
    try:
        payload = jwt.decode(
            token,
            get_settings().jwt_secret,
            algorithms=[get_settings().jwt_algorithm],
        )
        user_id = payload.get("sub")
        if not user_id:
            raise JWTError("缺少 sub")
        uuid_obj = uuid.UUID(str(user_id))
    except (JWTError, ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="凭证无效或已过期",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await db.get(User, uuid_obj)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在或已被禁用",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_roles(*allowed_roles: str):
    """返回一个 FastAPI 依赖，要求当前用户角色在 allowed_roles 中，否则 403。"""

    async def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"需要角色：{', '.join(allowed_roles)}",
            )
        return current_user

    return checker
