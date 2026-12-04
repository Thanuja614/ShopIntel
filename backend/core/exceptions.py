"""Custom domain exceptions and FastAPI exception handlers."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class ShopIntelError(Exception):
    """Base application error carrying an HTTP status code and machine-readable code."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        code: str = "shopintel_error",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class AuthenticationError(ShopIntelError):
    """Raised when credentials or JWT tokens are invalid."""

    def __init__(self, message: str = "Invalid authentication credentials") -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, "authentication_error")


class AuthorizationError(ShopIntelError):
    """Raised when the authenticated user lacks required permissions."""

    def __init__(self, message: str = "Insufficient permissions for this operation") -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN, "authorization_error")


class NotFoundError(ShopIntelError):
    """Raised when a requested entity cannot be found."""

    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, status.HTTP_404_NOT_FOUND, "not_found")


class ConflictError(ShopIntelError):
    """Raised when a unique constraint or state transition conflict occurs."""

    def __init__(self, message: str = "Resource conflict") -> None:
        super().__init__(message, status.HTTP_409_CONFLICT, "conflict")


class ValidationFailureError(ShopIntelError):
    """Raised on domain validation or dataset format failures."""

    def __init__(self, message: str = "Validation failed") -> None:
        super().__init__(message, status.HTTP_422_UNPROCESSABLE_ENTITY, "validation_error")


def register_exception_handlers(app: FastAPI) -> None:
    """Attach structured JSON exception handlers to the FastAPI app."""

    @app.exception_handler(ShopIntelError)
    async def handle_shopintel_error(_request: Request, exc: ShopIntelError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

