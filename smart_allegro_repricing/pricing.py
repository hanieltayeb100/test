"""Core pricing calculation logic."""

from __future__ import annotations

import random

from config import load_config


def calculate_new_price(
    competitor_price: float | None,
    min_price: float,
    current_price: float,
    strategy: str,
) -> tuple[float, str]:
    """Calculate a new price and return (price, reason).

    Strategy behavior:
    - aggressive: undercut competitor
    - conservative: maintain safe margin
    - high-margin: optimize for higher margin
    """
    cfg = load_config()["pricing"]
    undercut = cfg["undercut_amount"]
    conservative_markup = cfg["conservative_markup"]
    high_margin_markup = cfg["high_margin_markup"]

    if competitor_price is None:
        base = current_price
        reason = "No competitor data, keeping current baseline"
    elif strategy == "aggressive":
        base = competitor_price - undercut
        reason = f"Aggressive undercut of {undercut:.2f} below competitor"
    elif strategy == "high-margin":
        base = max(current_price, competitor_price + high_margin_markup)
        reason = f"High-margin markup of {high_margin_markup:.2f} above competitor"
    else:
        base = competitor_price + conservative_markup
        reason = f"Conservative markup of {conservative_markup:.2f} above competitor"

    randomized_delta = random.uniform(cfg["random_delta_min"], cfg["random_delta_max"])
    proposed = base + randomized_delta
    final = max(min_price, round(proposed, 2))

    if final <= min_price:
        reason = f"{reason}; clipped to minimum price"

    return final, f"{reason}; random delta={randomized_delta:.3f}"
