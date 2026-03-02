"""Background worker that synchronizes offers and runs repricing."""

from __future__ import annotations

import time
from datetime import datetime, timezone

from allegro import AllegroClient
from config import load_config
from db import Competitor, PriceLog, Product, SessionLocal
from pricing import calculate_new_price


def sync_offers_from_allegro() -> int:
    """Import own offers from Allegro into local products table."""
    client = AllegroClient()
    imported = 0
    offset = 0
    batch = 100

    with SessionLocal() as db:
        while True:
            payload = client.get_my_offers(limit=batch, offset=offset)
            offers = payload.get("offers", [])
            if not offers:
                break

            for offer in offers:
                offer_id = offer.get("id")
                product_id = offer.get("product", {}).get("id") or "unknown"
                name = offer.get("name") or f"Offer {offer_id}"
                amount = float(offer.get("sellingMode", {}).get("price", {}).get("amount", 0.0))

                existing = db.query(Product).filter(Product.offer_id == offer_id).first()
                if existing:
                    existing.name = name
                    existing.product_id = product_id
                    existing.current_price = amount
                else:
                    db.add(
                        Product(
                            offer_id=offer_id,
                            product_id=product_id,
                            name=name,
                            cost=0.0,
                            min_price=max(1.0, amount * 0.8),
                            current_price=amount,
                            pricing_strategy="conservative",
                        )
                    )
                imported += 1

            db.commit()
            offset += batch

    return imported


def reprice_product(product: Product) -> tuple[bool, str]:
    """Calculate and push a new price for one product."""
    cfg = load_config()
    client = AllegroClient()

    competitor_prices = client.get_competitor_prices(product.product_id, exclude_offer_id=product.offer_id)
    lowest_competitor = min(competitor_prices) if competitor_prices else None

    with SessionLocal() as db:
        db_product = db.get(Product, product.id)
        if db_product is None:
            return False, "Product no longer exists"

        if lowest_competitor is not None:
            db.add(Competitor(product_id=db_product.id, competitor_price=lowest_competitor))

        new_price, reason = calculate_new_price(
            competitor_price=lowest_competitor,
            min_price=db_product.min_price,
            current_price=db_product.current_price,
            strategy=db_product.pricing_strategy,
        )

        old_price = db_product.current_price
        if round(old_price, 2) == round(new_price, 2):
            db.commit()
            return False, f"No change for {db_product.name}"

        client.update_offer_price(db_product.offer_id, new_price, cfg["pricing"]["currency"])
        db_product.current_price = new_price
        db_product.last_update = datetime.now(timezone.utc)

        db.add(
            PriceLog(
                product_id=db_product.id,
                old_price=old_price,
                new_price=new_price,
                reason=reason,
            )
        )
        db.commit()

        if new_price <= db_product.min_price:
            print(f"ALERT: {db_product.name} reached minimum price ({new_price:.2f})")

    return True, f"Updated {product.name}: {old_price:.2f} -> {new_price:.2f}"


def run_repricing_cycle() -> list[str]:
    """Execute one complete repricing pass for all products."""
    results: list[str] = []
    with SessionLocal() as db:
        products = db.query(Product).all()

    for product in products:
        try:
            _, msg = reprice_product(product)
            results.append(msg)
        except Exception as exc:  # noqa: BLE001
            results.append(f"Error repricing {product.name}: {exc}")
    return results


def worker_loop() -> None:
    """Continuously run repricing in a polling loop for VPS deployment."""
    cfg = load_config()
    interval = int(cfg["worker"]["poll_interval_sec"])

    while True:
        print("Starting repricing cycle")
        messages = run_repricing_cycle()
        for msg in messages:
            print(msg)
        print(f"Cycle complete. Sleeping {interval}s")
        time.sleep(interval)
