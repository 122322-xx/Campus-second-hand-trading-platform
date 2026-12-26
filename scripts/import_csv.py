#!/usr/bin/env python3
"""Validate the demo CSVs and import them into local BookCycle (S2).

The script uses the MySQL command-line client and a configured login path, so
no database password is stored in the repository. It uses LOAD DATA LOCAL for
this local seed job; the server's global local_infile value is restored after
the run. The target schema must be built first (db/01..05).
"""

from __future__ import annotations

import argparse
import csv
import os
import shutil
import subprocess
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "data"
DEFAULT_SQL = ROOT / "db" / "07_seed.sql"
ACTIVE_ORDER_STATUSES = {"RESERVED", "CONFIRMED", "COMPLETED"}

EXPECTED_HEADERS = {
    "categories.csv": ["category_id", "category_name", "description", "sort_order"],
    "courses.csv": ["course_id", "course_code", "course_name"],
    "students.csv": [
        "user_id", "student_no", "nickname", "password_hash", "phone_cipher",
        "phone_fingerprint", "phone_tail", "campus", "status",
    ],
    "user_roles.csv": ["user_id", "role_code"],
    "books.csv": ["book_id", "isbn", "title", "author", "category_id", "course_id"],
    "listings.csv": [
        "listing_id", "book_id", "seller_id", "condition_grade", "original_price",
        "sale_price", "campus", "description", "status", "version", "created_at", "updated_at",
    ],
    "listing_photos.csv": ["photo_id", "listing_id", "photo_url", "sort_order"],
    "favorites.csv": ["user_id", "listing_id"],
    "orders.csv": [
        "order_id", "order_no", "listing_id", "buyer_id", "seller_id", "amount",
        "status", "idempotency_key", "expires_at", "version", "created_at", "updated_at",
    ],
    "reviews.csv": [
        "review_id", "order_id", "reviewer_id", "reviewee_id", "rating", "content", "created_at",
    ],
}


def load_csv(path: Path, expected_header: list[str]) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != expected_header:
            raise ValueError(f"{path.name}: unexpected header {reader.fieldnames!r}")
        return list(reader)


def validate_csv_data(data_dir: Path) -> dict[str, Any]:
    tables: dict[str, list[dict[str, str]]] = {}
    for filename, header in EXPECTED_HEADERS.items():
        path = data_dir / filename
        if not path.is_file():
            raise ValueError(f"missing CSV: {path}")
        tables[filename] = load_csv(path, header)

    students = tables["students.csv"]
    listings = tables["listings.csv"]
    orders = tables["orders.csv"]
    reviews = tables["reviews.csv"]
    books = tables["books.csv"]
    favorites = tables["favorites.csv"]
    if len(students) < 200:
        raise ValueError(f"need at least 200 students, found {len(students)}")
    if len(listings) < 800:
        raise ValueError(f"need at least 800 listings, found {len(listings)}")
    if "active_listing_id" in EXPECTED_HEADERS["orders.csv"]:
        raise ValueError("generated column must not be present in orders.csv")

    user_ids = {row["user_id"] for row in students}
    if len(user_ids) != len(students):
        raise ValueError("duplicate user_id in students.csv")
    if len({row["student_no"] for row in students}) != len(students):
        raise ValueError("duplicate student_no in students.csv")
    if len({row["phone_fingerprint"] for row in students}) != len(students):
        raise ValueError("duplicate phone_fingerprint in students.csv")
    if len({row["order_id"] for row in orders}) != len(orders):
        raise ValueError("duplicate order_id")
    if len({row["order_no"] for row in orders}) != len(orders):
        raise ValueError("duplicate order_no")
    if len({row["idempotency_key"] for row in orders}) != len(orders):
        raise ValueError("duplicate idempotency_key")
    if len({row["isbn"] for row in books}) != len(books):
        raise ValueError("duplicate ISBN")
    if len({(row["user_id"], row["listing_id"]) for row in favorites}) != len(favorites):
        raise ValueError("duplicate favorite pair")
    if len({row["order_id"] for row in reviews}) != len(reviews):
        raise ValueError("more than one review for an order")

    listing_by_id = {row["listing_id"]: row for row in listings}
    active_by_listing: dict[str, list[dict[str, str]]] = {}
    order_counts = Counter(row["status"] for row in orders)
    for order in orders:
        listing = listing_by_id.get(order["listing_id"])
        if listing is None:
            raise ValueError(f"order {order['order_id']} references a missing listing")
        if order["buyer_id"] == order["seller_id"]:
            raise ValueError(f"order {order['order_id']} has buyer == seller")
        if order["seller_id"] != listing["seller_id"]:
            raise ValueError(f"order {order['order_id']} seller does not match listing")
        if Decimal(order["amount"]) != Decimal(listing["sale_price"]):
            raise ValueError(f"order {order['order_id']} amount does not match listing")
        if order["status"] in ACTIVE_ORDER_STATUSES:
            active_by_listing.setdefault(order["listing_id"], []).append(order)

    for listing_id, active_orders in active_by_listing.items():
        if len(active_orders) != 1:
            raise ValueError(f"listing {listing_id} has multiple active orders")
        listing = listing_by_id[listing_id]
        if listing["status"] != active_orders[0]["status"]:
            raise ValueError(f"listing {listing_id} status does not match active order")
    for listing in listings:
        active_orders = active_by_listing.get(listing["listing_id"], [])
        if listing["status"] in ACTIVE_ORDER_STATUSES:
            if len(active_orders) != 1:
                raise ValueError(f"listing {listing['listing_id']} lacks an active order")
        elif active_orders:
            raise ValueError(f"listing {listing['listing_id']} has an active order while not active")

    order_by_id = {row["order_id"]: row for row in orders}
    for review in reviews:
        order = order_by_id.get(review["order_id"])
        if order is None or order["status"] != "COMPLETED":
            raise ValueError(f"review {review['review_id']} is not tied to a completed order")
        if review["reviewer_id"] != order["buyer_id"] or review["reviewee_id"] != order["seller_id"]:
            raise ValueError(f"review {review['review_id']} participants do not match order")
        if not (1 <= int(review["rating"]) <= 5):
            raise ValueError(f"review {review['review_id']} rating out of range")

    counts = {name: len(rows) for name, rows in tables.items()}
    return {
        "counts": counts,
        "listing_status_counts": Counter(row["status"] for row in listings),
        "order_status_counts": order_counts,
        "tables": tables,
    }


def resolve_mysql(explicit: str | None) -> str:
    if explicit:
        return explicit
    env_path = os.environ.get("MYSQL_BIN")
    if env_path:
        return env_path
    on_path = shutil.which("mysql")
    if on_path:
        return on_path
    candidates = [
        Path(r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"),
        Path("/usr/bin/mysql"),
        Path("/usr/local/bin/mysql"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    raise FileNotFoundError("mysql client not found; pass --mysql or set MYSQL_BIN")


class MysqlClient:
    def __init__(self, mysql: str, login_path: str, cwd: Path = ROOT) -> None:
        self.mysql = mysql
        self.login_path = login_path
        self.cwd = cwd

    def _base(self, local_infile: bool = False) -> list[str]:
        args = [self.mysql, f"--login-path={self.login_path}", "--default-character-set=utf8mb4"]
        if local_infile:
            args.append("--local-infile=1")
        return args

    def scalar(self, sql: str, database: str | None = None) -> str:
        args = self._base() + ["-N", "-B"]
        if database:
            args.append(database)
        args += ["-e", sql]
        process = subprocess.run(
            args, cwd=self.cwd, capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
        if process.returncode != 0:
            raise RuntimeError(process.stderr.strip() or process.stdout.strip() or "mysql command failed")
        return process.stdout.strip()

    def execute_file(self, sql_path: Path, database: str) -> str:
        args = self._base(local_infile=True) + [database]
        sql = sql_path.read_text(encoding="utf-8")
        process = subprocess.run(
            args,
            input=sql,
            cwd=self.cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if process.returncode != 0:
            raise RuntimeError(process.stderr.strip() or process.stdout.strip() or "seed import failed")
        return process.stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--sql", type=Path, default=DEFAULT_SQL)
    parser.add_argument("--database", default="bookcycle")
    parser.add_argument("--login-path", default="local")
    parser.add_argument("--mysql", default=None)
    args = parser.parse_args(argv)

    data_dir = args.data_dir.resolve()
    sql_path = args.sql.resolve()
    mysql = resolve_mysql(args.mysql)
    if not sql_path.is_file():
        raise SystemExit(f"SQL file not found: {sql_path}")

    summary = validate_csv_data(data_dir)
    print("CSV validation passed.")
    for name in sorted(summary["counts"]):
        print(f"  {name}: {summary['counts'][name]}")
    print("Listing statuses:", dict(sorted(summary["listing_status_counts"].items())))
    print("Order statuses:", dict(sorted(summary["order_status_counts"].items())))

    client = MysqlClient(mysql, args.login_path)
    db_exists = client.scalar(
        f"SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = '{args.database}'"
    )
    if db_exists != "1":
        raise SystemExit(f"database {args.database} does not exist; run db/01_tables.sql first")

    previous_local_infile = client.scalar("SELECT @@global.local_infile")
    changed_global = False
    try:
        if previous_local_infile == "0":
            client.scalar("SET GLOBAL local_infile = ON")
            changed_global = True
        print(f"local_infile was {previous_local_infile}; importing with LOAD DATA LOCAL ...")
        output = client.execute_file(sql_path, args.database)
        print(output.strip())
    finally:
        if changed_global:
            client.scalar(f"SET GLOBAL local_infile = {previous_local_infile}")
            print(f"local_infile restored to {previous_local_infile}")

    expected_tables = {
        "category": summary["counts"]["categories.csv"],
        "course": summary["counts"]["courses.csv"],
        "student_user": summary["counts"]["students.csv"],
        "user_role": summary["counts"]["user_roles.csv"],
        "book": summary["counts"]["books.csv"],
        "listing": summary["counts"]["listings.csv"],
        "listing_photo": summary["counts"]["listing_photos.csv"],
        "favorite": summary["counts"]["favorites.csv"],
        "trade_order": summary["counts"]["orders.csv"],
        "review": summary["counts"]["reviews.csv"],
    }
    actual = {}
    for table, expected in expected_tables.items():
        count = int(client.scalar(f"SELECT COUNT(*) FROM {table}", args.database))
        actual[table] = count
        if count != expected:
            raise RuntimeError(f"{table}: imported {count}, expected {expected}")
    print("Post-import row counts match the CSVs:")
    for table in expected_tables:
        print(f"  {table}: {actual[table]}")
    print("Import completed.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001 - CLI-friendly message
        print(f"IMPORT FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
