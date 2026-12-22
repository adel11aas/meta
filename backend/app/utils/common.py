import re
import uuid
from typing import Any, Dict, Optional
from fastapi import HTTPException


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-{2,}", "-", value).strip("-")
    return value or str(uuid.uuid4())[:8]


def paginate(page: int = 1, page_size: int = 20, max_page_size: int = 100):
    page = max(1, page)
    page_size = max(1, min(page_size, max_page_size))
    offset = (page - 1) * page_size
    return page, page_size, offset


def paged_response(items: list, total: int, page: int, page_size: int) -> Dict[str, Any]:
    pages = (total + page_size - 1) // page_size if page_size else 1
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }


def get_or_404(db, model, id):
    obj = db.get(model, id)
    if not obj:
        raise HTTPException(status_code=404, detail=f"{model.__name__} not found")
    return obj
