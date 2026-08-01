"""Idempotent initializer for the central control database.

Run once per deployment:  python -m scripts.init_control_db
"""
from app.db.control_db import init_control_db

if __name__ == "__main__":
    init_control_db()
    print("Control database initialized.")
