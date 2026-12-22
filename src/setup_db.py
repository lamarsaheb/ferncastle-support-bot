"""Explicit administrative setup, separate from the runtime. Never auto-reset data."""
from .config import ROOT
def seed(db_url, *, confirm_reset=False):
    if not confirm_reset:
        raise ValueError("Seeding replaces the ferncastle schema; explicit confirmation required.")
    import psycopg
    with psycopg.connect(db_url, connect_timeout=20) as c:
        c.execute((ROOT/"data"/"ferncastle_seed.sql").read_text())
