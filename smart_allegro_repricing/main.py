"""Entry point for initializing DB and starting Flask dashboard."""

from db import init_db
from app import create_app

init_db()
app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
