# Smart Allegro Repricing System

A standalone Python project that runs on a Linux VPS, connects directly to Allegro API, stores pricing history in SQL database, and provides a Flask dashboard.

## Features
- OAuth2 Allegro API integration.
- Product sync + competitor price checks.
- Pricing strategies: aggressive, conservative, high-margin.
- Randomized micro-adjustments to avoid predictable pricing patterns.
- Price update logs and minimum-price alerts.
- Flask dashboard for products and logs.
- Manual repricing button per product.

## Quick start
1. Create virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Create runtime config:
   ```bash
   cp config.example.json config.json
   ```
3. Fill Allegro credentials in `config.json`.
4. Start dashboard:
   ```bash
   python main.py
   ```
5. Run background worker (another shell):
   ```bash
   python run_worker.py
   ```

## Scheduling options
- Continuous process via `run_worker.py` (recommended with systemd).
- Cron mode by invoking a small script that calls `run_repricing_cycle()`.

## Suggested systemd unit
```ini
[Unit]
Description=Smart Allegro Repricer Worker
After=network.target

[Service]
WorkingDirectory=/opt/smart_allegro_repricing
ExecStart=/opt/smart_allegro_repricing/.venv/bin/python run_worker.py
Restart=always
User=www-data

[Install]
WantedBy=multi-user.target
```
