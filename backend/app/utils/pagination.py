from flask import request


def get_pagination_params(default_per_page: int = 12, max_per_page: int = 100) -> tuple[int, int]:
    try:
        page = max(1, int(request.args.get("page", 1)))
    except (ValueError, TypeError):
        page = 1
    try:
        per_page = int(request.args.get("per_page", default_per_page))
        per_page = max(1, min(per_page, max_per_page))
    except (ValueError, TypeError):
        per_page = default_per_page
    return page, per_page


def paginate_query(query, page: int | None = None, per_page: int | None = None, default_per_page: int = 12):
    if page is None or per_page is None:
        page, per_page = get_pagination_params(default_per_page=default_per_page)
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    total_pages = max(1, (total + per_page - 1) // per_page)
    return items, {
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1,
    }
