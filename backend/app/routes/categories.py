from flask import Blueprint, request
from sqlalchemy import func
from app.extensions import db
from app.models import Category, Listing
from app.utils.responses import APIError, success_response

categories_bp = Blueprint("categories", __name__, url_prefix="/api/v1/categories")


@categories_bp.get("")
def list_categories():
    include_disabled = request.args.get("include_disabled") == "true"
    query = Category.query.filter_by(is_archived=False)
    if not include_disabled:
        query = query.filter_by(is_enabled=True, is_restricted=False)
    cats = query.order_by(Category.display_order.asc(), Category.name.asc()).all()

    # Count active listings per category in a single query (avoid N+1)
    counts = dict(
        db.session.query(Listing.category_id, func.count(Listing.id))
        .filter(Listing.status == "active", Listing.deleted_at.is_(None))
        .group_by(Listing.category_id)
        .all()
    )

    result = []
    for c in cats:
        d = c.to_dict(include_fields=request.args.get("include_fields") == "true")
        d["active_listing_count"] = counts.get(c.id, 0)
        result.append(d)
    return success_response(result)


@categories_bp.get("/<cat_ref>")
def get_category(cat_ref: str):
    cat = Category.query.filter(
        (Category.id == cat_ref) | (Category.slug == cat_ref)
    ).first()
    if not cat or cat.is_archived:
        raise APIError("Category not found.", 404, "NOT_FOUND")
    d = cat.to_dict(include_fields=True)
    d["active_listing_count"] = Listing.query.filter_by(category_id=cat.id, status="active").count()
    return success_response(d)


@categories_bp.get("/<cat_ref>/fields")
def get_category_fields(cat_ref: str):
    cat = Category.query.filter(
        (Category.id == cat_ref) | (Category.slug == cat_ref)
    ).first()
    if not cat:
        raise APIError("Category not found.", 404, "NOT_FOUND")
    return success_response([f.to_dict() for f in cat.fields])
