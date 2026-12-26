#!/usr/bin/env python3
"""Generate deterministic, synthetic demo CSV files for BookCycle.

This script does not connect to MySQL. It creates the ten CSV files described in
data/README.md and a manifest containing counts and SHA-256 digests.

Security notes:
* PHONE_ENC_KEY (Base64, 32 bytes) and PHONE_HMAC_KEY (UTF-8, >= 32 bytes) are
  read from the process environment or a local, git-ignored backend/.env file.
  They are never written to a CSV or the manifest.
* Password hashes, ciphertexts and lookup fingerprints are generated from
  synthetic test values. No real student or contact information is used.
* Fixed RNG state makes the output reproducible with the same keys and seed.
  The deterministic nonces/salts here are for demo data only and must not be
  reused as a pattern for production cryptography.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import hmac
import json
import os
import random
import sys
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

from argon2 import PasswordHasher, Type
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "data"
DEFAULT_ENV_FILE = ROOT / "backend" / ".env"

SEED = 20261226
REFERENCE_TIME = datetime(2026, 12, 31, 20, 0, 0)

STUDENT_COUNT = 240
BOOK_COUNT = 320
LISTING_COUNT = 900
REVIEW_COUNT = 240
FAVORITE_COUNT = 1100

ACTIVE_ORDER_STATUSES = {"RESERVED", "CONFIRMED", "COMPLETED"}

DEMO_PASSWORD = "BookCycle@2026"
ARGON2_TIME_COST = 2
ARGON2_MEMORY_COST = 19456
ARGON2_PARALLELISM = 1
ARGON2_HASH_LEN = 32
ARGON2_SALT_LEN = 16

STUDENT_CAMPUSES = ["东校区", "西校区", "南湖校区"]

# (category_id, name, description, sort_order)
CATEGORIES = [
    (1, "计算机与数据库", "程序设计、数据库、操作系统与网络等计算机类教材", 10),
    (2, "数学基础", "高等数学、线性代数、概率统计与离散数学", 20),
    (3, "外语学习", "大学英语、学术写作与外语考试用书", 30),
    (4, "物理与电子", "大学物理、电路理论与电子技术教材", 40),
    (5, "经济管理", "管理学、经济学与会计学基础教材", 50),
    (6, "人文与写作", "人文素养、历史与写作类教材", 60),
    (7, "考研与考证", "考研公共课与资格考试复习用书", 70),
    (8, "软件工程", "软件工程、面向对象程序设计与项目实践", 80),
    (9, "人工智能与数据科学", "机器学习、数据分析与人工智能入门教材", 90),
    (10, "通识与拓展", "信息素养、学术规范与跨学科通识读物", 100),
]

# (course_id, course_code, course_name, category_id)
COURSE_DEFS = [
    (1, "CS101", "数据库系统原理", 1),
    (2, "CS102", "数据结构", 1),
    (3, "CS103", "操作系统", 1),
    (4, "CS104", "计算机网络", 1),
    (5, "MA101", "高等数学", 2),
    (6, "MA102", "线性代数", 2),
    (7, "MA103", "概率论与数理统计", 2),
    (8, "MA104", "离散数学", 2),
    (9, "EN101", "大学英语", 3),
    (10, "EN102", "学术英语写作", 3),
    (11, "PH101", "大学物理", 4),
    (12, "EE101", "电路理论", 4),
    (13, "EE102", "模拟电子技术", 4),
    (14, "MG101", "管理学原理", 5),
    (15, "EC101", "微观经济学", 5),
    (16, "AC101", "会计学基础", 5),
    (17, "HU101", "中国近现代史纲要", 6),
    (18, "HU102", "应用文写作", 6),
    (19, "PE201", "考研数学", 7),
    (20, "PE202", "英语四六级", 7),
    (21, "SE101", "软件工程", 8),
    (22, "SE102", "面向对象程序设计", 8),
    (23, "AI101", "机器学习基础", 9),
    (24, "AI102", "数据分析导论", 9),
    (25, "GE101", "信息素养与学术规范", 10),
]

BOOK_AUTHORS = [
    "课程教材编写组",
    "信息科学教学团队",
    "大学数学教研室",
    "外语教学中心",
    "工程实践编委会",
    "计算机基础教育课题组",
    "经济管理案例研究所",
    "人工智能通识课程组",
]

CONDITION_FACTORS = {
    "NEW": (Decimal("0.86"), Decimal("0.96")),
    "LIKE_NEW": (Decimal("0.72"), Decimal("0.86")),
    "GOOD": (Decimal("0.56"), Decimal("0.72")),
    "FAIR": (Decimal("0.40"), Decimal("0.56")),
    "POOR": (Decimal("0.25"), Decimal("0.40")),
}
CONDITION_LABELS = {
    "NEW": "几乎全新",
    "LIKE_NEW": "九成新",
    "GOOD": "八成新",
    "FAIR": "七成新",
    "POOR": "有使用痕迹",
}

CSV_SPECS = {
    "categories.csv": [
        "category_id",
        "category_name",
        "description",
        "sort_order",
    ],
    "courses.csv": ["course_id", "course_code", "course_name"],
    "students.csv": [
        "user_id",
        "student_no",
        "nickname",
        "password_hash",
        "phone_cipher",
        "phone_fingerprint",
        "phone_tail",
        "campus",
        "status",
    ],
    "user_roles.csv": ["user_id", "role_code"],
    "books.csv": [
        "book_id",
        "isbn",
        "title",
        "author",
        "category_id",
        "course_id",
    ],
    "listings.csv": [
        "listing_id",
        "book_id",
        "seller_id",
        "condition_grade",
        "original_price",
        "sale_price",
        "campus",
        "description",
        "status",
        "version",
        "created_at",
        "updated_at",
    ],
    "listing_photos.csv": [
        "photo_id",
        "listing_id",
        "photo_url",
        "sort_order",
    ],
    "favorites.csv": ["user_id", "listing_id"],
    "orders.csv": [
        "order_id",
        "order_no",
        "listing_id",
        "buyer_id",
        "seller_id",
        "amount",
        "status",
        "idempotency_key",
        "expires_at",
        "version",
        "created_at",
        "updated_at",
    ],
    "reviews.csv": [
        "review_id",
        "order_id",
        "reviewer_id",
        "reviewee_id",
        "rating",
        "content",
        "created_at",
    ],
}


def dt(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")


def money(value: Decimal) -> str:
    return f"{value:.2f}"


def read_env_file(path: Path) -> dict[str, str]:
    """Read simple KEY=VALUE lines without executing or interpolating them."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def resolve_keys(env_file: Path) -> tuple[bytes, bytes]:
    file_values = read_env_file(env_file)

    def get(name: str) -> str:
        value = os.environ.get(name)
        if value is None:
            value = file_values.get(name)
        return (value or "").strip()

    enc_value = get("PHONE_ENC_KEY")
    hmac_value = get("PHONE_HMAC_KEY")
    placeholders = {"", "replace_with_a_base64_32_byte_key", "replace_with_a_random_hmac_key"}
    if enc_value in placeholders or hmac_value in placeholders:
        raise SystemExit(
            "PHONE_ENC_KEY and PHONE_HMAC_KEY must be set in the environment or "
            f"in the local git-ignored file {env_file}. See backend/.env.example."
        )
    try:
        enc_key = base64.b64decode(enc_value, validate=True)
    except Exception as exc:  # noqa: BLE001 - convert to a clear configuration error
        raise SystemExit("PHONE_ENC_KEY must be valid Base64.") from exc
    if len(enc_key) != 32:
        raise SystemExit("PHONE_ENC_KEY must decode to exactly 32 bytes (AES-256).")

    hmac_key = hmac_value.encode("utf-8")
    if len(hmac_key) < 32:
        raise SystemExit("PHONE_HMAC_KEY must be at least 32 UTF-8 bytes.")
    return enc_key, hmac_key


def make_isbn13(rng: random.Random, used: set[str]) -> str:
    while True:
        first_twelve = "978" + f"{rng.randrange(1_000_000_000):09d}"
        total = sum((1 if index % 2 == 0 else 3) * int(char) for index, char in enumerate(first_twelve))
        check_digit = (10 - total % 10) % 10
        candidate = first_twelve + str(check_digit)
        if candidate not in used:
            used.add(candidate)
            return candidate


def generate_records(seed: int, enc_key: bytes, hmac_key: bytes) -> dict[str, list[dict[str, Any]]]:
    rng = random.Random(seed)
    hasher = PasswordHasher(
        time_cost=ARGON2_TIME_COST,
        memory_cost=ARGON2_MEMORY_COST,
        parallelism=ARGON2_PARALLELISM,
        hash_len=ARGON2_HASH_LEN,
        salt_len=ARGON2_SALT_LEN,
        type=Type.ID,
    )
    aesgcm = AESGCM(enc_key)

    records: dict[str, list[dict[str, Any]]] = {name: [] for name in CSV_SPECS}

    for category_id, name, description, sort_order in CATEGORIES:
        records["categories.csv"].append(
            {
                "category_id": category_id,
                "category_name": name,
                "description": description,
                "sort_order": sort_order,
            }
        )

    for course_id, course_code, course_name, _category_id in COURSE_DEFS:
        records["courses.csv"].append(
            {
                "course_id": course_id,
                "course_code": course_code,
                "course_name": course_name,
            }
        )

    active_student_count = STUDENT_COUNT - 4
    for user_id in range(1, STUDENT_COUNT + 1):
        if user_id == STUDENT_COUNT:
            status = "DELETED"
        elif user_id > active_student_count:
            status = "SUSPENDED"
        else:
            status = "ACTIVE"

        if user_id == 1:
            nickname = "演示管理员甲"
        elif user_id == 2:
            nickname = "演示管理员乙"
        elif user_id == 3:
            nickname = "演示审计员"
        else:
            nickname = f"书友{user_id:04d}"

        # Synthetic 199-prefixed test number. Never exported in plaintext.
        phone = f"199{user_id:08d}"
        salt = rng.randbytes(16)
        password_hash = hasher.hash(DEMO_PASSWORD, salt=salt)
        nonce = rng.randbytes(12)
        ciphertext = aesgcm.encrypt(nonce, phone.encode("utf-8"), None)
        phone_cipher = (nonce + ciphertext).hex()
        phone_fingerprint = hmac.new(
            hmac_key, phone.encode("utf-8"), hashlib.sha256
        ).hexdigest()

        # Round-trip check while the synthetic value is still in memory.
        decoded = aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")
        if decoded != phone:
            raise RuntimeError("AES-GCM round-trip validation failed.")

        records["students.csv"].append(
            {
                "user_id": user_id,
                "student_no": f"2026{user_id:06d}",
                "nickname": nickname,
                "password_hash": password_hash,
                "phone_cipher": phone_cipher,
                "phone_fingerprint": phone_fingerprint,
                "phone_tail": phone[-4:],
                "campus": rng.choice(STUDENT_CAMPUSES),
                "status": status,
            }
        )

        records["user_roles.csv"].append({"user_id": user_id, "role_code": "STUDENT"})
        if user_id in (1, 2):
            records["user_roles.csv"].append({"user_id": user_id, "role_code": "ADMIN"})
        elif user_id == 3:
            records["user_roles.csv"].append({"user_id": user_id, "role_code": "AUDITOR"})

    # Books: every course and category is represented; titles are synthetic.
    used_isbns: set[str] = set()
    course_count = len(COURSE_DEFS)
    for book_id in range(1, BOOK_COUNT + 1):
        course_id, _course_code, course_name, category_id = COURSE_DEFS[(book_id - 1) % course_count]
        edition = (book_id - 1) // course_count + 1
        records["books.csv"].append(
            {
                "book_id": book_id,
                "isbn": make_isbn13(rng, used_isbns),
                "title": f"{course_name}（第{edition}版）",
                "author": BOOK_AUTHORS[(book_id - 1) % len(BOOK_AUTHORS)],
                "category_id": category_id,
                "course_id": course_id,
            }
        )
    books_by_id = {row["book_id"]: row for row in records["books.csv"]}

    # Listings: all five statuses are represented.
    listing_status_pool = (
        ["AVAILABLE"] * 300
        + ["RESERVED"] * 80
        + ["CONFIRMED"] * 75
        + ["COMPLETED"] * 365
        + ["OFFLINE"] * 80
    )
    if len(listing_status_pool) != LISTING_COUNT:
        raise RuntimeError("Listing status pool does not match LISTING_COUNT.")
    rng.shuffle(listing_status_pool)

    for listing_id in range(1, LISTING_COUNT + 1):
        if listing_id <= BOOK_COUNT:
            book_id = listing_id
        else:
            book_id = rng.randint(1, BOOK_COUNT)
        book = books_by_id[book_id]
        course = next(c for c in COURSE_DEFS if c[0] == book["course_id"])
        course_name = course[2]
        seller_id = rng.randint(1, active_student_count)
        condition = rng.choices(
            ["NEW", "LIKE_NEW", "GOOD", "FAIR", "POOR"],
            weights=[4, 24, 40, 22, 10],
            k=1,
        )[0]
        original_price = Decimal(rng.randint(2500, 12800)) / Decimal("100")
        low_factor, high_factor = CONDITION_FACTORS[condition]
        factor = low_factor + (high_factor - low_factor) * Decimal(rng.random())
        sale_price = (original_price * factor).quantize(Decimal("0.01"))
        if sale_price <= 0 or sale_price > original_price:
            raise RuntimeError("Generated an invalid listing price.")
        status = listing_status_pool[listing_id - 1]
        campus = rng.choice(STUDENT_CAMPUSES)
        version = rng.randint(0, 4)

        if status == "COMPLETED":
            age_days = rng.randint(40, 340)
        elif status in {"RESERVED", "CONFIRMED"}:
            age_days = rng.randint(3, 45) if status == "RESERVED" else rng.randint(6, 45)
        else:
            age_days = rng.randint(10, 240)
        created_at = REFERENCE_TIME - timedelta(days=age_days, seconds=rng.randint(0, 86399))

        records["listings.csv"].append(
            {
                "listing_id": listing_id,
                "book_id": book_id,
                "seller_id": seller_id,
                "condition_grade": condition,
                "original_price": money(original_price),
                "sale_price": money(sale_price),
                "campus": campus,
                "description": f"{CONDITION_LABELS[condition]}，{campus}可面交，适合《{course_name}》学习。",
                "status": status,
                "version": version,
                "created_at": dt(created_at),
                "updated_at": dt(created_at),
                "_created_dt": created_at,
                "_sale_decimal": sale_price,
            }
        )

    listings = records["listings.csv"]
    order_records = records["orders.csv"]

    def add_order(listing: dict[str, Any], status: str, created_at: datetime, updated_at: datetime, expires_at: datetime) -> dict[str, Any]:
        order_id = len(order_records) + 1
        seller_id = listing["seller_id"]
        buyer_id = rng.randint(1, active_student_count)
        while buyer_id == seller_id:
            buyer_id = rng.randint(1, active_student_count)
        version = {
            "RESERVED": 0,
            "CONFIRMED": 1,
            "COMPLETED": 2,
            "CANCELLED": 1,
            "EXPIRED": 1,
        }[status]
        order = {
            "order_id": order_id,
            "order_no": f"BC{created_at:%Y%m%d}{order_id:06d}",
            "listing_id": listing["listing_id"],
            "buyer_id": buyer_id,
            "seller_id": seller_id,
            "amount": money(listing["_sale_decimal"]),
            "status": status,
            "idempotency_key": f"demo-{seed}-{order_id:06d}",
            "expires_at": dt(expires_at),
            "version": version,
            "created_at": dt(created_at),
            "updated_at": dt(updated_at),
        }
        order_records.append(order)
        return order

    def add_history(listing: dict[str, Any], status: str, previous: dict[str, Any] | None = None) -> dict[str, Any]:
        base = listing["_created_dt"] if previous is None else datetime.strptime(previous["updated_at"], "%Y-%m-%d %H:%M:%S")
        created_at = base + timedelta(hours=rng.randint(2, 48) if previous is None else rng.randint(1, 24))
        terminal_at = created_at + timedelta(hours=rng.randint(1, 48))
        latest_allowed = REFERENCE_TIME - timedelta(hours=1)
        if terminal_at > latest_allowed:
            terminal_at = latest_allowed
        if terminal_at <= created_at:
            created_at = terminal_at - timedelta(hours=1)
        if status == "EXPIRED":
            expires_at = terminal_at
        else:
            expires_at = min(created_at + timedelta(hours=24), terminal_at)
        return add_order(listing, status, created_at, terminal_at, expires_at)

    # One active/completed order for listings whose state requires it.
    for listing in listings:
        if listing["status"] == "COMPLETED":
            created_at = listing["_created_dt"] + timedelta(hours=rng.randint(6, 240))
            completed_at = created_at + timedelta(hours=rng.randint(2, 18))
            order = add_order(listing, "COMPLETED", created_at, completed_at, created_at + timedelta(hours=24))
            listing["updated_at"] = order["updated_at"]
        elif listing["status"] == "RESERVED":
            created_at = REFERENCE_TIME - timedelta(hours=rng.randint(1, 16), minutes=rng.randint(0, 59))
            order = add_order(
                listing,
                "RESERVED",
                created_at,
                created_at,
                REFERENCE_TIME + timedelta(hours=rng.randint(12, 72)),
            )
            listing["updated_at"] = order["updated_at"]
        elif listing["status"] == "CONFIRMED":
            created_at = REFERENCE_TIME - timedelta(days=rng.randint(1, 4), hours=rng.randint(0, 23))
            confirmed_at = created_at + timedelta(hours=rng.randint(1, 12))
            order = add_order(
                listing,
                "CONFIRMED",
                created_at,
                confirmed_at,
                REFERENCE_TIME + timedelta(hours=rng.randint(12, 72)),
            )
            listing["updated_at"] = order["updated_at"]

    # Historical cancelled/expired orders only on listings with no active order.
    available = [listing for listing in listings if listing["status"] == "AVAILABLE"]
    offline = [listing for listing in listings if listing["status"] == "OFFLINE"]
    for index, listing in enumerate(available):
        previous = None
        if index < 60:
            previous = add_history(listing, "CANCELLED")
        elif index < 110:
            previous = add_history(listing, "EXPIRED")
        if 110 <= index < 130:
            previous = add_history(listing, "CANCELLED")
        elif 130 <= index < 145:
            previous = add_history(listing, "EXPIRED")
        if previous is not None:
            listing["updated_at"] = previous["updated_at"]
    for index, listing in enumerate(offline):
        if index < 15:
            previous = add_history(listing, "CANCELLED")
        elif index < 25:
            previous = add_history(listing, "EXPIRED")
        else:
            previous = None
        if previous is not None:
            listing["updated_at"] = previous["updated_at"]

    # A second historical attempt on some AVAILABLE listings proves history is allowed.
    for listing in available[110:145]:
        prior_orders = [order for order in order_records if order["listing_id"] == listing["listing_id"]]
        if len(prior_orders) == 1:
            additional_status = "CANCELLED" if listing["listing_id"] % 2 else "EXPIRED"
            order = add_history(listing, additional_status, previous=prior_orders[0])
            listing["updated_at"] = order["updated_at"]

    completed_orders = [order for order in order_records if order["status"] == "COMPLETED"]
    if len(completed_orders) < REVIEW_COUNT:
        raise RuntimeError("Not enough completed orders for reviews.")
    reviewed_orders = sorted(rng.sample(completed_orders, k=REVIEW_COUNT), key=lambda row: row["order_id"])
    review_texts = {
        5: ["教材成色很好，卖家沟通顺畅。", "书本干净，重点课程资料很实用。", "描述准确，面交过程顺利。"],
        4: ["整体符合描述，交易很顺利。", "成色不错，少量笔记不影响使用。", "按时面交，教材保存得比较好。"],
        3: ["教材有笔记，整体还能正常使用。", "成色一般，价格比较合适。", "有正常使用痕迹，内容完整。"],
        2: ["成色与描述有差距，部分页面有破损。", "书内有较多书写，使用体验一般。"],
    }
    for review_id, order in enumerate(reviewed_orders, start=1):
        rating = rng.choices([5, 4, 3, 2], weights=[55, 30, 10, 5], k=1)[0]
        completed_at = datetime.strptime(order["updated_at"], "%Y-%m-%d %H:%M:%S")
        review_time = min(REFERENCE_TIME, completed_at + timedelta(hours=rng.randint(1, 36)))
        records["reviews.csv"].append(
            {
                "review_id": review_id,
                "order_id": order["order_id"],
                "reviewer_id": order["buyer_id"],
                "reviewee_id": order["seller_id"],
                "rating": rating,
                "content": rng.choice(review_texts[rating]),
                "created_at": dt(review_time),
            }
        )

    # Photos and favorites.
    photo_id = 0
    for listing in listings:
        if rng.random() < 0.42:
            count = rng.choices([1, 2, 3], weights=[70, 20, 10], k=1)[0]
            for sort_order in range(1, count + 1):
                photo_id += 1
                records["listing_photos.csv"].append(
                    {
                        "photo_id": photo_id,
                        "listing_id": listing["listing_id"],
                        "photo_url": f"/uploads/demo/listing-{listing['listing_id']}-{sort_order}.jpg",
                        "sort_order": sort_order,
                    }
                )

    favorite_pairs: set[tuple[int, int]] = set()
    while len(favorite_pairs) < FAVORITE_COUNT:
        user_id = rng.randint(1, active_student_count)
        listing = listings[rng.randrange(len(listings))]
        if listing["seller_id"] == user_id:
            continue
        favorite_pairs.add((user_id, listing["listing_id"]))
    for user_id, listing_id in sorted(favorite_pairs):
        records["favorites.csv"].append({"user_id": user_id, "listing_id": listing_id})

    # Remove helper fields before writing CSV.
    for listing in records["listings.csv"]:
        listing.pop("_created_dt", None)
        listing.pop("_sale_decimal", None)

    return records


def validate_records(records: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    students = records["students.csv"]
    listings = records["listings.csv"]
    orders = records["orders.csv"]
    reviews = records["reviews.csv"]
    books = records["books.csv"]
    favorites = records["favorites.csv"]

    assert len(students) >= 200
    assert len(listings) >= 800
    assert len(students) == STUDENT_COUNT
    assert len(listings) == LISTING_COUNT
    assert len(books) == BOOK_COUNT
    assert len(records["categories.csv"]) == len(CATEGORIES)
    assert len(records["courses.csv"]) == len(COURSE_DEFS)

    for name, rows in records.items():
        if "active_listing_id" in rows[0]:
            raise AssertionError(f"Generated column leaked into {name}")

    assert len({row["user_id"] for row in students}) == len(students)
    assert len({row["student_no"] for row in students}) == len(students)
    assert len({row["phone_fingerprint"] for row in students}) == len(students)
    assert all(len(row["phone_cipher"]) > 0 for row in students)
    assert all("$argon2id$" in row["password_hash"] for row in students)
    assert len({row["isbn"] for row in books}) == len(books)
    assert len({row["order_no"] for row in orders}) == len(orders)
    assert len({row["idempotency_key"] for row in orders}) == len(orders)
    assert len({row["order_id"] for row in orders}) == len(orders)
    assert len({(row["user_id"], row["listing_id"]) for row in favorites}) == len(favorites)

    listing_by_id = {row["listing_id"]: row for row in listings}
    active_by_listing: dict[int, list[dict[str, Any]]] = {}
    statuses = Counter(row["status"] for row in orders)
    for order in orders:
        assert order["buyer_id"] != order["seller_id"]
        listing = listing_by_id[order["listing_id"]]
        assert order["seller_id"] == listing["seller_id"]
        assert Decimal(order["amount"]) == Decimal(listing["sale_price"])
        if order["status"] in ACTIVE_ORDER_STATUSES:
            active_by_listing.setdefault(order["listing_id"], []).append(order)
        if order["status"] in {"COMPLETED", "CANCELLED", "EXPIRED"}:
            assert order["updated_at"] >= order["created_at"]

    for listing_id, active_orders in active_by_listing.items():
        assert len(active_orders) == 1, f"listing {listing_id} has multiple active orders"
        listing = listing_by_id[listing_id]
        assert listing["status"] == active_orders[0]["status"], (
            listing_id,
            listing["status"],
            active_orders[0]["status"],
        )
    for listing in listings:
        active_orders = active_by_listing.get(listing["listing_id"], [])
        if listing["status"] in ACTIVE_ORDER_STATUSES:
            assert len(active_orders) == 1
        else:
            assert not active_orders

    assert len({row["order_id"] for row in reviews}) == len(reviews)
    order_by_id = {row["order_id"]: row for row in orders}
    for review in reviews:
        order = order_by_id[review["order_id"]]
        assert order["status"] == "COMPLETED"
        assert review["reviewer_id"] == order["buyer_id"]
        assert review["reviewee_id"] == order["seller_id"]
        assert 1 <= int(review["rating"]) <= 5

    assert all(row["status"] in {"ACTIVE", "SUSPENDED", "DELETED"} for row in students)
    assert any(row["status"] == "ACTIVE" for row in students)
    assert any(row["status"] == "SUSPENDED" for row in students)
    assert any(row["status"] == "DELETED" for row in students)
    assert len({row["campus"] for row in listings}) >= 3
    assert len({row["condition_grade"] for row in listings}) == 5
    assert set(statuses) == {"RESERVED", "CONFIRMED", "COMPLETED", "CANCELLED", "EXPIRED"}
    assert set(row["status"] for row in listings) == {
        "AVAILABLE",
        "RESERVED",
        "CONFIRMED",
        "COMPLETED",
        "OFFLINE",
    }

    return {
        "counts": {name: len(rows) for name, rows in records.items()},
        "listing_status_counts": dict(sorted(Counter(row["status"] for row in listings).items())),
        "order_status_counts": dict(sorted(statuses.items())),
    }


def write_csv(path: Path, fieldnames: list[str], rows: Iterable[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    args = parser.parse_args(argv)
    output_dir: Path = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    enc_key, hmac_key = resolve_keys(args.env_file.resolve())

    records = generate_records(SEED, enc_key, hmac_key)
    summary = validate_records(records)

    for filename, fieldnames in CSV_SPECS.items():
        write_csv(output_dir / filename, fieldnames, records[filename])

    files = {}
    for filename in sorted(CSV_SPECS):
        path = output_dir / filename
        files[filename] = {
            "rows": len(records[filename]),
            "sha256": sha256_file(path),
        }
    manifest = {
        "dataset": "bookcycle synthetic demo data",
        "seed": SEED,
        "reference_time": dt(REFERENCE_TIME),
        "synthetic_only": True,
        "contains_real_personal_data": False,
        "contains_keys": False,
        "demo_password": DEMO_PASSWORD,
        "argon2id": {
            "type": "ID",
            "time_cost": ARGON2_TIME_COST,
            "memory_cost_kib": ARGON2_MEMORY_COST,
            "parallelism": ARGON2_PARALLELISM,
            "hash_len": ARGON2_HASH_LEN,
            "salt_len": ARGON2_SALT_LEN,
            "salt_source": "deterministic fixed-seed RNG",
        },
        "phone_cipher_format": "hex(nonce_12_bytes || AES-GCM ciphertext_and_tag)",
        "phone_fingerprint_format": "hex(HMAC-SHA256(UTF-8 normalized synthetic phone))",
        "phone_hmac_key_encoding": "UTF-8 bytes of PHONE_HMAC_KEY",
        "generated_columns_omitted": ["trade_order.active_listing_id"],
        "active_order_statuses": sorted(ACTIVE_ORDER_STATUSES),
        "files": files,
        **summary,
    }
    manifest_path = output_dir / "demo_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    print(f"Generated {len(CSV_SPECS)} CSV files in {output_dir}")
    for name in sorted(CSV_SPECS):
        print(f"  {name}: {len(records[name])} rows")
    print(f"Demo password: {DEMO_PASSWORD} (synthetic accounts only)")
    print(f"Manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
