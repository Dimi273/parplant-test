"""Pagination utility module."""

from typing import Generic, TypeVar

from crm_service.schemas import PaginatedResponse

T = TypeVar("T")


class PaginationHelper(Generic[T]):
    """Helper class for paginated responses."""

    @staticmethod
    def create_paginated_response(
        items: list[T],
        page: int,
        page_size: int,
        total: int,
    ) -> PaginatedResponse:
        """
        Create a paginated response.

        Args:
            items: List of items
            page: Current page number
            page_size: Items per page
            total: Total number of items

        Returns:
            Paginated response
        """
        total_pages = (total + page_size - 1) // page_size

        return PaginatedResponse(
            items=items,
            page=page,
            page_size=page_size,
            total_items=total,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )
