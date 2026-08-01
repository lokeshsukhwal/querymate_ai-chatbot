"""Custom exception hierarchy + FastAPI exception handlers."""
from fastapi import Request, status
from fastapi.responses import JSONResponse


class AppError(Exception):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "app_error"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code


class MissingRuntimeContextError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "missing_runtime_context"


class UntrustedRequestError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "untrusted_request"


class ForbiddenScopeError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "forbidden_scope"


class IpBlockedError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "ip_blocked"


class CustomerNotInitializedError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "customer_not_initialized"


class ConversationNotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "conversation_not_found"


class UnsafeSqlError(AppError):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "unsafe_sql_rejected"


class UnsupportedProviderError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "unsupported_ai_provider"


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "internal_error", "message": "An unexpected error occurred."}},
    )
