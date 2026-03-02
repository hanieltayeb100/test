"""HTTP routes for the admin dashboard."""

from __future__ import annotations

from flask import Blueprint, redirect, render_template, url_for
from sqlalchemy import func

from db import Competitor, PriceLog, Product, SessionLocal
from worker import reprice_product

bp = Blueprint("dashboard", __name__)


@bp.get("/")
def products() -> str:
    """Show all products with latest competitor snapshot."""
    with SessionLocal() as db:
        latest_subquery = (
            db.query(Competitor.product_id, func.max(Competitor.checked_at).label("max_checked"))
            .group_by(Competitor.product_id)
            .subquery()
        )

        rows = (
            db.query(Product, Competitor)
            .outerjoin(latest_subquery, Product.id == latest_subquery.c.product_id)
            .outerjoin(
                Competitor,
                (Competitor.product_id == Product.id)
                & (Competitor.checked_at == latest_subquery.c.max_checked),
            )
            .all()
        )

    return render_template("products.html", rows=rows)


@bp.get("/logs")
def logs() -> str:
    """Show latest price change logs."""
    with SessionLocal() as db:
        entries = db.query(PriceLog).order_by(PriceLog.timestamp.desc()).limit(200).all()
    return render_template("logs.html", entries=entries)


@bp.post("/reprice/<int:product_id>")
def manual_reprice(product_id: int):
    """Manual repricing trigger for one product."""
    with SessionLocal() as db:
        product = db.get(Product, product_id)

    if product:
        reprice_product(product)
    return redirect(url_for("dashboard.products"))
