"""Common shared Pydantic schemas."""

from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class MessageResponse(BaseModel):
    """Standard status message response."""

    message: str
    detail: str | None = None


class PaginatedResponse[T](BaseModel):
    """Generic paginated list response."""

    items: list[T]
    total: int
    page: int
    page_size: int

