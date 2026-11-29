"""Trusted behavioral tests — live outside student repositories."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _student_app_dir() -> Path:
    root = os.environ.get("SKILLRIVET_STUDENT_ROOT", "")
    if not root:
        raise RuntimeError("SKILLRIVET_STUDENT_ROOT not set")
    base = Path(root)
    if (base / "app").is_dir():
        return base / "app"
    return base


def test_negative_stock_out_blocked():
    app_dir = _student_app_dir()
    sys.path.insert(0, str(app_dir))
    from inventory.app import create_app
    from inventory.config import TestConfig
    from inventory.db import db_conn
    from inventory import services

    import tempfile

    db_path = Path(tempfile.mkdtemp()) / "t.db"
    app = create_app(type("TC", (TestConfig,), {"DATABASE_PATH": db_path}))
    with app.app_context():
        app.init_db()
        with db_conn(db_path) as conn:
            services.create_product(conn, "Widget", 5, "W-1")
            pid = conn.execute("SELECT prod_id FROM products WHERE prod_name = 'Widget'").fetchone()[0]
            ok, msg = services.stock_adjust(conn, pid, "out", 10, "", None)
            assert not ok
            assert "below zero" in msg.lower()