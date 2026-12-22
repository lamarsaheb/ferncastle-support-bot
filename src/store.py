"""Only fixed, parameterized reads. Customer identity belongs to the application."""
import csv
import sqlite3
from pathlib import Path
from contextlib import contextmanager
from .config import ROOT

TABLES = ("customers", "products", "orders", "order_items")
EXPECTED = dict(zip(TABLES, (15, 30, 42, 64)))
SQL = """
SELECT o.order_id, o.order_date, o.status, o.delivery_method, o.delivery_slot,
       o.delivered_date, o.delivery_fee, o.payment_method, o.customer_note,
       c.club_member, i.line_no, i.sku, i.quantity, i.unit_price, i.clearance,
       i.assembly_fee, p.name, p.category, p.made_to_order, p.current_price
FROM {schema}orders o
JOIN {schema}customers c ON c.customer_id=o.customer_id
JOIN {schema}order_items i ON i.order_id=o.order_id
JOIN {schema}products p ON p.sku=i.sku
WHERE o.customer_id={param}
"""
class OrderStore:
    def __init__(self, db_url=None):
        self.db_url = db_url
        self.mode = "Supabase PostgreSQL" if db_url else "local SQLite CSV replica"
        if not db_url:
            self.local = sqlite3.connect(":memory:")
            self.local.row_factory = sqlite3.Row
            for table in TABLES:
                with (ROOT/"data"/f"{table}.csv").open(newline="", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    cols = reader.fieldnames
                    self.local.execute(f'CREATE TABLE {table} (' + ','.join(cols) + ')')
                    self.local.executemany(f'INSERT INTO {table} VALUES ('+','.join('?' for _ in cols)+')', [tuple(r[k] or None for k in cols) for r in reader])
            self.local.commit()
            self.local.execute("PRAGMA query_only=ON")
    @contextmanager
    def connection(self):
        if self.db_url:
            import psycopg
            from psycopg.rows import dict_row
            with psycopg.connect(self.db_url, row_factory=dict_row, connect_timeout=20, options="-c default_transaction_read_only=on") as conn:
                conn.execute("SET TRANSACTION READ ONLY")
                yield conn
        else:
            yield self.local
    def counts(self):
        schema = "ferncastle." if self.db_url else ""
        with self.connection() as conn:
            return {t: dict(conn.execute(f"SELECT count(*) AS n FROM {schema}{t}").fetchone())["n"] for t in TABLES}
    def orders(self, customer_id, order_id=None):
        schema, param = ("ferncastle.", "%s") if self.db_url else ("", "?")
        q = SQL.format(schema=schema, param=param)
        args = [customer_id]
        if order_id:
            q += f" AND o.order_id={param}"
            args.append(order_id)
        q += " ORDER BY o.order_date DESC, o.order_id DESC, i.line_no"
        with self.connection() as c:
            rows = [dict(r) for r in c.execute(q, args).fetchall()]
        for r in rows:
            for k in ("club_member", "clearance", "made_to_order"):
                r[k] = str(r[k]).lower() in ("true", "1", "t")
            for k in ("order_date","delivery_slot","delivered_date"):
                r[k] = str(r[k]) if r[k] else None
            r["quantity"], r["line_no"] = int(r["quantity"]), int(r["line_no"])
            for k in ("unit_price", "assembly_fee","delivery_fee","current_price"):
                r[k] = str(r[k])
        return rows
