"""CLI entry point for continuous repricing worker."""

from db import init_db
from worker import sync_offers_from_allegro, worker_loop


if __name__ == "__main__":
    init_db()
    imported = sync_offers_from_allegro()
    print(f"Synced offers: {imported}")
    worker_loop()
