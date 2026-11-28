from src.core.response_code import ResponseCode


class APIContract:
    @staticmethod
    def success(data):
        return {
            "status": "success",
            "code": ResponseCode.SUCCESS,
            "message": "Request was successful",
            "data": data
        }

    @staticmethod
    def error(message: str, status_code: int = 400):
        return {
            "status": "error",
            "code": status_code,
            "message": message
        }