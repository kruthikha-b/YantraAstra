"""
YANTRAASTRA Pagination Utilities
Enforces standardized pagination parameters and bounds across collection endpoints.
"""

from typing import Dict, Any, Tuple
from flask import request


def get_pagination_params(default_page: int = 1, default_page_size: int = 20, max_page_size: int = 100) -> Tuple[int, int]:
    """Extracts and validates page and page_size from query parameters."""
    try:
        page = int(request.args.get("page", default_page))
        if page < 1:
            page = default_page
    except (ValueError, TypeError):
        page = default_page

    try:
        page_size = int(request.args.get("page_size", default_page_size))
        if page_size < 1:
            page_size = default_page_size
        elif page_size > max_page_size:
            page_size = max_page_size
    except (ValueError, TypeError):
        page_size = default_page_size

    return page, page_size


def paginate_query(query, serialize_fn=None, default_page_size: int = 20, max_page_size: int = 100) -> Dict[str, Any]:
    """Executes a paginated SQLAlchemy query and returns a standardized payload."""
    page, page_size = get_pagination_params(default_page_size=default_page_size, max_page_size=max_page_size)
    total_items = query.count()
    total_pages = (total_items + page_size - 1) // page_size if total_items > 0 else 1

    records = query.offset((page - 1) * page_size).limit(page_size).all()
    
    if serialize_fn:
        items = [serialize_fn(item) for item in records]
    else:
        items = [item.to_dict() if hasattr(item, "to_dict") else item for item in records]

    return {
        "items": items,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1,
        }
    }
