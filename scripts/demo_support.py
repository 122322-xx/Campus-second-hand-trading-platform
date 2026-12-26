"""Shared fixtures for the local HTTP and two-session experiments. Uses cx_app."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
import secrets
import socket
import sys
import threading
import time

import httpx
import uvicorn
from fastapi import Request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.config import db_options
from app.db import transaction, request_db
from app.main import app
from generate_demo_data import DEMO_PASSWORD


def local_only():
    if db_options()["host"] != "127.0.0.1":
        raise RuntimeError("Experiments require the local demo database")
    with transaction() as db:
        accounts = db.all("""SELECT user_id FROM student_user WHERE user_id IN (1,3,4,5,6)
                          AND student_no=CONCAT('2026',LPAD(user_id,6,'0'))""")
        if len(accounts) != 5:
            raise RuntimeError("Expected the project's synthetic accounts")


@contextmanager
def api_server(*, measure=True):
    """Start a temporary real HTTP server. Record only connection IDs on the test instance."""
    local_only()
    observed = {}

    def measured(request: Request):
        with transaction() as db:
            label = request.headers.get("X-Test-Session")
            if label:
                observed[label] = db.one("SELECT CONNECTION_ID() AS id")["id"]
            yield db

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        if measure:
            app.dependency_overrides[request_db] = measured
        thread.start()
        try:
            deadline = time.monotonic() + 8
            while not server.started:
                if not thread.is_alive() or time.monotonic() >= deadline:
                    raise RuntimeError("Local test server did not start")
                time.sleep(.02)
            with httpx.Client(base_url=f"http://127.0.0.1:{port}/api/", trust_env=False,
                              timeout=12) as client:
                client.observed = observed
                yield client
        finally:
            server.should_exit = True
            thread.join(8)
            if measure:
                app.dependency_overrides.pop(request_db, None)
            if thread.is_alive():
                raise RuntimeError("Local server still running")


def login(client, user_id):
    result = client.post("auth/login", json={
        "student_no": f"2026{user_id:06d}", "password": DEMO_PASSWORD,
    })
    assert result.status_code == 200, f"Demo login failed with {result.status_code}"
    return {"Authorization": "Bearer " + result.json()["access_token"]}


@contextmanager
def fixtures():
    """Delete only rows belonging to our fresh, randomly marked demo listings."""
    local_only()
    tag = "B-" + secrets.token_hex(10)
    try:
        yield tag
    finally:
        with transaction() as db:
            ids = db.all("SELECT listing_id FROM listing WHERE campus=%s AND seller_id=4 FOR UPDATE", (tag,))
            for row in ids:
                params = (row["listing_id"],)
                for table in ("review", "order_event"):
                    db.execute(f"""DELETE FROM {table} WHERE order_id IN
                               (SELECT order_id FROM trade_order WHERE listing_id=%s)""", params)
                db.execute("DELETE FROM trade_order WHERE listing_id=%s", params)
                db.execute("DELETE FROM operation_audit WHERE object_type='LISTING' AND object_id=%s", params)
                db.execute("DELETE FROM listing WHERE listing_id=%s AND campus=%s AND seller_id=4",
                           (*params, tag))


def publish(client, seller, tag):
    response = client.post("listings", headers=seller, json={
        "book_id": 1, "condition_grade": "GOOD", "original_price": "88.50",
        "sale_price": "32.50", "campus": tag, "description": "并发实验",
        "photos": ["https://example.com/demo.jpg"],
    })
    assert response.status_code == 201, response.text
    return response.json()["listing_id"]


def race(client, requests, listing_id):
    """Hold just this test listing until both HTTP handlers have opened independent connections."""
    barrier = threading.Barrier(2, timeout=5)
    client.observed.clear()

    def submit(i):
        method, url, headers, body = requests[i]
        label = "AB"[i]
        barrier.wait()
        start = time.perf_counter()
        response = client.request(method, url, headers={**headers, "X-Test-Session": label}, json=body)
        return response, round((time.perf_counter() - start) * 1000)

    with ThreadPoolExecutor(max_workers=2) as pool:
        with transaction() as holder:
            holder.one("SELECT listing_id FROM listing WHERE listing_id=%s FOR UPDATE", (listing_id,))
            jobs = [pool.submit(submit, i) for i in range(2)]
            deadline = time.monotonic() + 4
            while len(client.observed) != 2 and time.monotonic() < deadline:
                time.sleep(.01)
            assert len(set(client.observed.values())) == 2
            time.sleep(.15)
            # Optional read-only observation by an external lab administrator.
            if hasattr(client, "observe_waits"):
                client.observe_waits(dict(client.observed))
            assert all(not job.done() for job in jobs), "Expected both writes to wait for the listing lock"
        results = [job.result() for job in jobs]
    for label, (response, elapsed) in zip("AB", results):
        row = response.json()
        print(f"{label} connection={client.observed[label]} elapsed_ms={elapsed} HTTP={response.status_code}",
              {k: row[k] for k in ("order_id", "replayed", "version", "code") if k in row})
    return [r for r, _ in results]
