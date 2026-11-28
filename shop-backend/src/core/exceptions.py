class AppError(Exception):
    """业务异常基类：Service 抛出，Router 统一翻译为 HTTP 响应。"""

    status_code = 400

    def __init__(self, detail: str):
        self.detail = detail
        super().__init__(detail)


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class AuthError(AppError):
    status_code = 401
