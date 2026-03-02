"""Allegro API integration helpers (OAuth2 + offers operations)."""

from __future__ import annotations

from datetime import datetime, timedelta

import requests

from config import load_config


class AllegroClient:
    """Simple Allegro API client for reading offers and updating prices."""

    def __init__(self) -> None:
        self.cfg = load_config()
        self.allegro_cfg = self.cfg["allegro"]
        self._token = None
        self._token_expiry = datetime.utcnow()

    def _headers(self) -> dict:
        """Build standard API headers with bearer token."""
        return {
            "Authorization": f"Bearer {self._get_access_token()}",
            "Accept": "application/vnd.allegro.public.v1+json",
            "Content-Type": "application/vnd.allegro.public.v1+json",
        }

    def _get_access_token(self) -> str:
        """Refresh OAuth2 token when missing or expired."""
        if self._token and datetime.utcnow() < self._token_expiry:
            return self._token

        token_url = f"{self.allegro_cfg['base_url']}/auth/oauth/token"
        response = requests.post(
            token_url,
            params={
                "grant_type": "refresh_token",
                "refresh_token": self.allegro_cfg["refresh_token"],
            },
            auth=(self.allegro_cfg["client_id"], self.allegro_cfg["client_secret"]),
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        self._token = data["access_token"]
        self._token_expiry = datetime.utcnow() + timedelta(seconds=int(data.get("expires_in", 3600)) - 30)
        return self._token

    def get_my_offers(self, limit: int = 100, offset: int = 0) -> dict:
        """Return a page of own offers from Allegro."""
        url = f"{self.allegro_cfg['base_url']}/sale/offers"
        response = requests.get(
            url,
            headers=self._headers(),
            params={"limit": limit, "offset": offset},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def get_competitor_prices(self, product_id: str, exclude_offer_id: str | None = None) -> list[float]:
        """Find offer prices for matching Allegro product and return list of floats."""
        url = f"{self.allegro_cfg['base_url']}/sale/products/{product_id}/offers"
        response = requests.get(url, headers=self._headers(), timeout=30)
        response.raise_for_status()
        data = response.json()

        prices: list[float] = []
        for item in data.get("offers", []):
            if exclude_offer_id and item.get("id") == exclude_offer_id:
                continue
            amount = item.get("sellingMode", {}).get("price", {}).get("amount")
            if amount is not None:
                prices.append(float(amount))
        return prices

    def update_offer_price(self, offer_id: str, new_price: float, currency: str = "PLN") -> None:
        """Update offer price in Allegro."""
        url = f"{self.allegro_cfg['base_url']}/sale/offers/{offer_id}/change-price-commands/{offer_id}-repricer"
        payload = {
            "modification": {
                "price": {
                    "amount": f"{new_price:.2f}",
                    "currency": currency,
                }
            },
            "offerCriteria": [{"type": "CONTAINS_OFFERS", "offers": [{"id": offer_id}]}],
        }
        response = requests.put(url, headers=self._headers(), json=payload, timeout=30)
        response.raise_for_status()
