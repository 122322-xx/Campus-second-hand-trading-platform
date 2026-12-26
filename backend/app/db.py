"""One short-lived connection per request. Only order procedures commit internally."""
from contextlib import contextmanager
from typing import Annotated

import mysql.connector
from fastapi import Depends

from .config import db_options


class Database:
    def __init__(self, conn):
        self.conn = conn

    def one(self, sql, params=()):
        with self.conn.cursor(dictionary=True, buffered=True) as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()

    def all(self, sql, params=()):
        with self.conn.cursor(dictionary=True, buffered=True) as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()

    def execute(self, sql, params=()):
        with self.conn.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.rowcount

    def insert(self, sql, params):
        with self.conn.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.lastrowid

    def call(self, sql, params=()):
        # Use CALL directly. The procedures in db/04 return one row plus a trailing result.
        with self.conn.cursor(dictionary=True, buffered=True) as cursor:
            cursor.execute(sql, params)
            result = cursor.fetchone()
            while cursor.nextset():
                if cursor.with_rows:
                    cursor.fetchall()
            return result


@contextmanager
def transaction():
    with mysql.connector.connect(**db_options()) as conn:
        db = Database(conn)
        try:
            db.execute("SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED")
            db.execute("SET @app_user_id = NULL")
            yield db
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def request_db():
    with transaction() as db:
        yield db


DB = Annotated[Database, Depends(request_db, scope="function")]
