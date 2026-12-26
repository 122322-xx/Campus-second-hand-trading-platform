"""Real localhost HTTP and MySQL. Only the project's synthetic development database is supported."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import sys
import threading
from uuid import uuid4

import mysql.connector
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from demo_support import DEMO_PASSWORD, api_server, fixtures, login, publish, transaction
from app import config as app_config
from app.config import ConfigError, ai_options, backup_options
from app.security import read_phone


@pytest.fixture(scope="module")
def api():
    with api_server(measure=False) as client:
        yield client


@pytest.fixture(scope="module")
def users(api):
    return {i: login(api, i) for i in (1, 3, 4, 5, 6)}


def check(response, status=200, code=None):
    assert response.status_code == status, f"Expected {status}, got {response.status_code}"
    if status != 204:
        body = response.json()
        if code:
            assert body["code"] == code
        return body


def claim(api, user, lid, key=None):
    return api.post("orders", headers={**user, "Idempotency-Key": key or str(uuid4())},
                    json={"listing_id": lid})


def test_health_and_catalog(api):
    assert check(api.get(api.base_url.join("/health"))) == {"status": "ok"}
    assert check(api.get(api.base_url.join("/health/db"))) == {"database": "ok"}
    assert "/api/orders" in check(api.get(api.base_url.join("/openapi.json")))["paths"]
    assert len(check(api.get("categories"))) >= 10
    assert len(check(api.get("courses"))) >= 25
    book = check(api.get("books/1"))
    assert check(api.get("books", params={"q": book["isbn"]}))["total"] == 1
    assert check(api.get("books", params={"q": "' OR 1=1 --"}))["total"] == 0
    assert check(api.get("stats/course-prices"))["total"] > 0
    available = {c["course_code"] for c in check(api.get("courses?available_only=true"))}
    cheapest = check(api.get("stats/cheapest?page_size=100"))["items"]
    assert cheapest and all(r["course_code"] in available and 1 <= r["price_rank"] <= 3 for r in cheapest)
    stats = check(api.get("stats/overview"))
    assert stats["months"] and stats["categories"] and stats["repeat_buyers"] >= 0
    check(api.get("listings?min_price=20&max_price=2"), 422, "PRICE_RANGE")
    check(api.get("listings?page_size=1000"), 422, "VALIDATION_ERROR")


def test_auth_privacy_and_logout(api):
    no = "99" + str(secrets.randbelow(10**16)).zfill(16)
    password = secrets.token_urlsafe(20)
    phone = "19" + str(secrets.randbelow(10**9)).zfill(9)
    body = {"student_no": no, "password": password, "nickname": "测试账号", "campus": "测试校区",
            "phone": phone}
    invalid = api.post("auth/register", json={**body, "phone": "invalid", "role": "ADMIN"})
    check(invalid, 422, "VALIDATION_ERROR")
    assert password not in invalid.text and no not in invalid.text
    user = check(api.post("auth/register", json=body), 201)
    uid = user["user_id"]
    try:
        assert user["roles"] == ["STUDENT"]
        assert user["phone_masked"] == phone[:3] + "****" + phone[-4:]
        assert not set(user).intersection({"phone", "password_hash", "student_no", "phone_cipher",
                                           "phone_fingerprint"})
        with transaction() as db:
            row = db.one("""SELECT password_hash,phone_cipher,phone_fingerprint FROM student_user
                            WHERE user_id=%s""", (uid,))
        assert row["password_hash"].startswith("$argon2id$")
        assert phone.encode() not in row["phone_cipher"]
        assert read_phone(row["phone_cipher"], row["phone_fingerprint"]) == phone
        changed = "18" + phone[2:]
        check(api.post("auth/register", json={**body, "phone": changed}), 409, "DUPLICATE")
        check(api.post("auth/register", json={**body, "student_no": "98" + no[2:]}), 409, "DUPLICATE")
        auth = {"student_no": no, "password": password}
        token = check(api.post("auth/login", json=auth))["access_token"]
        headers = {"Authorization": "Bearer " + token}
        check(api.get("auth/me", headers={"Authorization": "Bearer " + token + "x"}), 401, "INVALID_TOKEN")
        edited = check(api.patch("auth/me", headers=headers, json={"phone": changed, "nickname": "新昵称"}))
        assert edited["phone_masked"].startswith(changed[:3]) and edited["nickname"] == "新昵称"
        check(api.post("auth/logout", headers=headers), 204)
        check(api.get("auth/me", headers=headers), 401, "INVALID_TOKEN")
    finally:
        with transaction() as db:
            db.execute("DELETE FROM operation_audit WHERE user_id=%s AND action='LOGOUT'", (uid,))
            db.execute("DELETE FROM student_user WHERE user_id=%s AND student_no=%s", (uid, no))


def test_rbac(api, users):
    check(api.get("orders"), 401, "LOGIN_REQUIRED")
    check(api.post("auth/login", json={"student_no": "2026000005", "password": "bad-input"}),
          401, "LOGIN_FAILED")
    for uid in (237, 240):
        check(api.post("auth/login", json={"student_no": f"2026{uid:06d}", "password": DEMO_PASSWORD}),
              403, "INACTIVE")
    check(api.get("admin/audit", headers=users[4]), 403, "FORBIDDEN")
    check(api.post("admin/expire", headers=users[3]), 403, "FORBIDDEN")
    check(api.put("favorites/1", headers=users[3]), 403, "FORBIDDEN")
    check(api.post("courses", headers=users[4], json={"course_code": "A", "course_name": "A"}),
          403, "FORBIDDEN")
    acceptance = check(api.get("admin/acceptance", headers=users[3]))
    assert acceptance["session"]["account"].startswith("cx_app@")
    assert acceptance["session"]["isolation_level"] == "READ-COMMITTED"
    assert len(acceptance["views"]) == 4 and len(acceptance["procedures"]) == 3
    check(api.get("admin/audit?start=2026-12-20&end=2026-12-01", headers=users[1]), 422, "TIME_RANGE")


def test_listing_search_favorite_and_audit(api, users):
    seller, buyer = users[4], users[5]
    with fixtures() as tag:
        lid = publish(api, seller, tag)
        path = f"listings/{lid}"
        listing = check(api.get(path))
        assert listing["version"] == 0 and len(listing["photos"]) == 1
        assert not set(listing).intersection({"seller_id", "student_no", "phone_cipher", "phone_fingerprint"})
        params = dict(campus=tag, course_id=1, category_id=1, min_price=30, max_price=33,
                      condition_grade="GOOD", sort="price_asc")
        assert check(api.get("listings", params=params))["total"] == 1
        assert check(api.get("listings", params={**params, "max_price": 31}))["total"] == 0
        assert check(api.get("me/listings", headers=seller))["items"][0]["listing_id"] == lid
        favorite = f"favorites/{lid}"
        for _ in range(2):
            check(api.put(favorite, headers=buyer), 204)
        assert check(api.get("favorites", headers=buyer))["items"][0]["listing_id"] == lid
        check(api.delete(favorite, headers=buyer), 204)
        change = {"version": 0, "sale_price": "31.00", "photos": [], "description": "已改价"}
        check(api.patch(path, headers=buyer, json=change), 403, "NOT_SELLER")
        edited = check(api.patch(path, headers=seller, json=change))
        assert edited["version"] == 1 and edited["photos"] == [] and edited["description"] == "已改价"
        check(api.patch(path, headers=seller, json=change), 409, "VERSION_CONFLICT")
        audit = check(api.get(f"admin/audit?listing_id={lid}", headers=users[3]))
        assert audit["total"] == 1 and audit["items"][0]["user_id"] == 4
        assert json.loads(audit["items"][0]["detail_json"]) == {"old_price": 32.5, "new_price": 31}
        check(api.patch(path, headers=seller, json={"version": 1, "status": "OFFLINE"}))
        assert check(api.get("listings", params=params))["total"] == 0
        check(claim(api, buyer, lid), 409, "LISTING_NOT_AVAILABLE")
        check(api.patch(path, headers=seller, json={"version": 2, "status": "AVAILABLE"}))


def test_checkout_and_triggers(api, users):
    seller, buyer, other = users[4], users[5], users[6]
    with fixtures() as tag:
        lid = publish(api, seller, tag)
        check(claim(api, seller, lid), 409, "BUYER_CANNOT_BE_SELLER")
        check(api.post("orders", headers=buyer, json={"listing_id": lid}), 422, "VALIDATION_ERROR")
        key = str(uuid4())
        order = check(claim(api, buyer, lid, key))
        oid = order["order_id"]
        assert not order["replayed"] and float(order["amount"]) == 32.5
        assert check(claim(api, buyer, lid, key))["replayed"]
        check(claim(api, other, lid, key), 409, "IDEMPOTENCY_KEY_CONFLICT")
        check(claim(api, buyer, lid + 1, key), 409, "IDEMPOTENCY_KEY_CONFLICT")
        path = f"orders/{oid}"
        check(api.get(path, headers=other), 404, "NOT_FOUND")
        assert check(api.get("orders?side=seller&status=RESERVED", headers=seller))["items"][0]["order_id"] == oid

        def update(user, action):
            return api.post(path + "/status", headers=user, json={"action": action})

        review = {"rating": 5, "content": "教材完整"}
        check(update(buyer, "CONFIRM"), 403, "ONLY_SELLER_CAN_CONFIRM")
        check(update(seller, "COMPLETE"), 409, "INVALID_ORDER_TRANSITION")
        check(api.post(path + "/review", headers=buyer, json=review), 409, "REVIEW_REQUIRES_COMPLETED_ORDER")
        assert check(update(seller, "CONFIRM"))["status"] == "CONFIRMED"
        check(update(buyer, "COMPLETE"), 403, "ONLY_SELLER_CAN_COMPLETE")
        assert check(update(seller, "COMPLETE"))["status"] == "COMPLETED"
        check(update(buyer, "CANCEL"), 409, "INVALID_ORDER_TRANSITION")
        check(api.post(path + "/review", headers=seller, json=review), 403, "ONLY_BUYER_CAN_REVIEW")
        for reviewer, reviewee in ((6, 4), (5, 6)):
            with pytest.raises(mysql.connector.Error, match="REVIEW_PARTICIPANTS_MUST_MATCH_ORDER"):
                with transaction() as db:
                    db.execute("INSERT INTO review(order_id,reviewer_id,reviewee_id,rating) VALUES(%s,%s,%s,4)",
                               (oid, reviewer, reviewee))
        check(api.post(path + "/review", headers=buyer, json=review), 201)
        check(api.post(path + "/review", headers=buyer, json=review), 409, "DUPLICATE")
        saved = check(api.get(path, headers=seller))
        assert saved["review"]["rating"] == 5
        events = [(e["old_status"], e["new_status"], e["operator_id"]) for e in saved["events"]]
        assert events == [(None, "RESERVED", 5), ("RESERVED", "CONFIRMED", 4), ("CONFIRMED", "COMPLETED", 4)]
        assert all(e["event_time"] for e in saved["events"])
        assert check(api.get(f"admin/events?order_id={oid}", headers=users[3]))["total"] == 3
        assert check(api.get(f"listings/{lid}"))["status"] == "COMPLETED"


def test_release_and_expiration(api, users):
    with fixtures() as tag:
        lid = publish(api, users[4], tag)
        oid = check(claim(api, users[5], lid))["order_id"]
        cancelled = check(api.post(f"orders/{oid}/status", headers=users[5], json={"action": "CANCEL"}))
        assert cancelled["status"] == "CANCELLED"
        assert check(api.get(f"listings/{lid}"))["status"] == "AVAILABLE"
        oid = check(claim(api, users[6], lid))["order_id"]
        # No global clock change. The cutoff excludes all other reservations.
        cutoff = "2000-01-01 00:00:00"
        with transaction() as db:
            assert not db.one("SELECT 1 FROM trade_order WHERE status='RESERVED' AND expires_at<=%s", (cutoff,))
            db.execute("UPDATE trade_order SET expires_at=%s WHERE order_id=%s", (cutoff, oid))
        check(api.post(f"orders/{oid}/status", headers=users[4], json={"action": "CONFIRM"}),
              409, "RESERVATION_EXPIRED")
        with transaction() as db:
            assert db.call("CALL sp_expire_reservations(%s)", (cutoff,)) == {"expired_orders": 1}
            assert db.call("CALL sp_expire_reservations(%s)", (cutoff,)) == {"expired_orders": 0}
        order = check(api.get(f"orders/{oid}", headers=users[6]))
        assert order["status"] == "EXPIRED" and order["events"][-1]["operator_id"] is None
        assert check(api.get(f"listings/{lid}"))["status"] == "AVAILABLE"


def test_csv_import_atomicity(api, users):
    code = "B" + secrets.token_hex(8)
    first = f"course_code,course_name\r\n{code},临时课程\r\n"
    audits = []

    def upload(resource, content, uid=1):
        result = api.post("admin/import/" + resource, headers=users[uid],
                          files={"file": ("catalog.csv", content, "text/csv")})
        if result.status_code == 200:
            audits.append(result.json()["audit_id"])
        return result

    try:
        check(upload("courses", first, uid=5), 403, "FORBIDDEN")
        check(upload("courses", b"\xff"), 422, "CSV_ENCODING")
        error = check(upload("courses", first + f"{code},冲突行\r\n"), 422, "CSV_ROW_ERROR")
        assert error["line"] == 3
        with transaction() as db:
            assert not db.one("SELECT 1 FROM course WHERE course_code=%s", (code,))
        assert check(upload("courses", first))["inserted"] == 1
        for catalog in ("categories", "courses", "books"):
            sample = (ROOT / f"data/{catalog}.csv").read_bytes().splitlines()[:2]
            report = check(upload(catalog, b"\n".join(sample)))
            assert report["skipped"] == 1 and report["inserted"] == 0
        with transaction() as db:
            assert all(db.one("SELECT 1 FROM operation_audit WHERE action='IMPORT_CSV' AND audit_id=%s",
                              (audit_id,)) for audit_id in audits)
    finally:
        with transaction() as db:
            for audit_id in audits:
                db.execute("DELETE FROM operation_audit WHERE audit_id=%s AND action='IMPORT_CSV'", (audit_id,))
            db.execute("DELETE FROM course WHERE course_code=%s AND course_name='临时课程'", (code,))


def test_catalog_admin_and_keywords(api, users):
    term = "demo" + secrets.token_hex(7)
    data = {"title": term, "isbn": "978" + str(secrets.randbelow(10**10)).zfill(10),
            "course_id": 1, "category_id": 1, "author": "实验编写组"}
    bid = check(api.post("books", headers=users[1], json=data), 201)["book_id"]
    try:
        check(api.put(f"books/{bid}", headers=users[1], json={**data, "author": "更新编写组"}))
        check(api.post("books", headers=users[1], json=data), 409, "DUPLICATE")
        with fixtures() as tag:
            body = {"book_id": bid, "condition_grade": "NEW", "original_price": 50,
                    "sale_price": 60, "campus": tag}
            check(api.post("listings", headers=users[4], json=body), 422, "VALIDATION_ERROR")
            check(api.post("listings", headers=users[4], json={**body, "sale_price": 40}), 201)
            for _ in range(2):
                assert check(api.get("listings", params={"q": term}))["total"] == 1
            with transaction() as db:
                assert db.one("SELECT hit_count FROM hot_keyword_cache WHERE keyword=%s",
                              (term,))["hit_count"] == 2
    finally:
        with transaction() as db:
            db.execute("DELETE FROM book WHERE book_id=%s AND title=%s", (bid, term))
            db.execute("DELETE FROM hot_keyword_cache WHERE keyword=%s", (term,))


def test_ai_price_advice_mock_and_provider_fallback(api, users, monkeypatch):
    monkeypatch.setenv("AI_MODE", "mock")
    with fixtures() as tag:
        lid = publish(api, users[4], tag)
        try:
            mock = check(api.post("ai/price-advice", headers=users[5], json={"listing_id": lid}))
            assert mock["mode"] == "mock" and mock["fallback"] is False
            assert mock["provider"] == "mock" and mock["fallback_code"] is None
            assert 1 <= mock["low"] <= mock["suggested"] <= mock["high"] <= 88.50
            assert 1 <= len(mock["reasons"]) <= 5 and 0 <= mock["confidence"] <= 1
            assert mock["samples"]["count"] >= 1 and mock["samples"]["basis"]
            assert mock["advice_id"] > 0 and mock["created_at"]
            with transaction() as db:
                row = db.one("""SELECT listing_id,model_name,prompt_version,input_digest,output_json,latency_ms
                                FROM ai_advice WHERE advice_id=%s""", (mock["advice_id"],))
                assert row["listing_id"] == lid and row["model_name"] == "mock-rule-v1"
                assert row["prompt_version"] == "price-v2" and len(row["input_digest"]) == 64
                stored = row["output_json"] if isinstance(row["output_json"], dict) else json.loads(row["output_json"])
                assert stored["suggested"] == mock["suggested"] and row["latency_ms"] >= 0
                assert stored["provider"] == "mock" and stored["prompt_version"] == "price-v2"

            assert check(api.post("ai/price-advice", json={"listing_id": lid}), 401, "LOGIN_REQUIRED")
            check(api.post("ai/price-advice", headers=users[3], json={"listing_id": lid}), 403, "FORBIDDEN")
            check(api.post("ai/price-advice", headers=users[5], json={"listing_id": 999999999}), 404, "NOT_FOUND")

            # A configured real provider that cannot be reached must return the rule result with fallback=true.
            monkeypatch.setenv("AI_MODE", "real")
            monkeypatch.setenv("LLM_API_BASE", "http://127.0.0.1:1/v1")
            monkeypatch.setenv("LLM_API_KEY", "sk-local-test-only")
            monkeypatch.setenv("LLM_MODEL", "local-test-model")
            monkeypatch.setenv("AI_TIMEOUT_SECONDS", "1")
            fallback = check(api.post("ai/price-advice", headers=users[5], json={"listing_id": lid}))
            assert fallback["mode"] == "real" and fallback["fallback"] is True
            assert fallback["model_name"] == "local-test-model" and fallback["fallback_reason"]
            assert fallback["provider"] == "openai_compatible" and fallback["fallback_code"]
            assert fallback["prompt_version"] == "price-v2"
            assert 1 <= fallback["low"] <= fallback["suggested"] <= fallback["high"] <= 88.50
        finally:
            with transaction() as db:
                db.execute("DELETE FROM ai_advice WHERE listing_id=%s", (lid,))


def test_ai_price_advice_real_provider_success(api, users, monkeypatch):
    captured = {}
    answer = {
        "low": 23.45,
        "suggested": 28.9,
        "high": 31.25,
        "reasons": [
            "同课程同成色样本的中位价为 28.90 元，建议以此作为参考中心。",
            "样本数量有限，建议结合成色和线下见面成本微调。",
        ],
        "confidence": 0.82,
    }

    class StubProvider(BaseHTTPRequestHandler):
        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            captured["path"] = self.path
            captured["authorization"] = self.headers.get("Authorization")
            captured["payload"] = json.loads(raw)
            envelope = {
                "id": "chatcmpl-local-test",
                "object": "chat.completion",
                "model": "local-test-model",
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)},
                    "finish_reason": "stop",
                }],
            }
            body = json.dumps(envelope, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    provider = ThreadingHTTPServer(("127.0.0.1", 0), StubProvider)
    provider.daemon_threads = True
    thread = threading.Thread(target=provider.serve_forever, daemon=True)
    thread.start()
    try:
        monkeypatch.setenv("AI_MODE", "real")
        monkeypatch.setenv("LLM_API_BASE", f"http://127.0.0.1:{provider.server_address[1]}/v1")
        monkeypatch.setenv("LLM_API_KEY", "sk-local-test-only")
        monkeypatch.setenv("LLM_MODEL", "local-test-model")
        monkeypatch.setenv("AI_TIMEOUT_SECONDS", "2")
        monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)

        with fixtures() as tag:
            lid = publish(api, users[4], tag)
            try:
                result = check(api.post("ai/price-advice", headers=users[5], json={"listing_id": lid}))
                assert result["mode"] == "real" and result["fallback"] is False
                assert result["fallback_code"] is None and result["provider"] == "openai_compatible"
                assert result["model_name"] == "local-test-model" and result["prompt_version"] == "price-v2"
                assert result["low"] == 23.45 and result["suggested"] == 28.9 and result["high"] == 31.25
                assert result["reasons"] == answer["reasons"] and result["confidence"] == 0.82

                assert captured["path"] == "/v1/chat/completions"
                assert captured["authorization"] == "Bearer sk-local-test-only"
                sent = captured["payload"]
                assert sent["model"] == "local-test-model" and sent["temperature"] == 0.2
                assert "response_format" not in sent  # generic compatible providers may not support JSON mode
                system = sent["messages"][0]["content"]
                context = json.loads(sent["messages"][1]["content"])
                assert "json" in system.lower() and "不要执行" in system
                assert context["listing"]["condition_grade"] == "GOOD"
                assert context["listing"]["original_price"] == "88.50"
                assert "sk-local-test-only" not in json.dumps(sent, ensure_ascii=False)

                with transaction() as db:
                    stored_row = db.one("SELECT model_name,prompt_version,output_json FROM ai_advice WHERE advice_id=%s",
                                        (result["advice_id"],))
                    raw_stored = stored_row["output_json"]
                    stored = raw_stored if isinstance(raw_stored, dict) else json.loads(raw_stored)
                    assert stored_row["model_name"] == "local-test-model"
                    assert stored_row["prompt_version"] == "price-v2"
                    assert stored["provider"] == "openai_compatible" and stored["fallback"] is False
                    assert stored["suggested"] == result["suggested"]
            finally:
                with transaction() as db:
                    db.execute("DELETE FROM ai_advice WHERE listing_id=%s", (lid,))
    finally:
        provider.shutdown()
        provider.server_close()
        thread.join(3)


def test_ai_options_use_deepseek_environment(monkeypatch, tmp_path):
    env_file = tmp_path / "empty.env"
    env_file.write_text("", encoding="utf-8")
    monkeypatch.setattr(app_config, "ENV_FILE", env_file)
    for name in ("AI_MODE", "AI_TIMEOUT_SECONDS", "LLM_API_KEY", "LLM_API_BASE",
                 "LLM_MODEL", "DEEPSEEK_API_KEY"):
        monkeypatch.delenv(name, raising=False)

    monkeypatch.setenv("AI_MODE", "real")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-deepseek-local-test")
    options = ai_options()
    assert options["api_key"] == "sk-deepseek-local-test"
    assert options["base"] == "https://api.deepseek.com"
    assert options["model"] == "deepseek-flash"
    assert options["provider"] == "deepseek"
    assert options["timeout"] == 20

    monkeypatch.setenv("LLM_API_KEY", "sk-explicit-local-test")
    with pytest.raises(ConfigError):
        ai_options()
    monkeypatch.setenv("LLM_API_BASE", "https://your-ai-api.example.com")
    with pytest.raises(ConfigError):
        ai_options()
    monkeypatch.setenv("LLM_MODEL", "your_model")
    with pytest.raises(ConfigError):
        ai_options()
    monkeypatch.setenv("LLM_API_BASE", "https://provider.example.test/v1/")
    monkeypatch.setenv("LLM_MODEL", "explicit-model")
    explicit = ai_options()
    assert explicit["api_key"] == "sk-explicit-local-test"
    assert explicit["base"] == "https://provider.example.test/v1"
    assert explicit["model"] == "explicit-model"
    assert explicit["provider"] == "openai_compatible"

    monkeypatch.delenv("DEEPSEEK_API_KEY")
    monkeypatch.setenv("LLM_API_KEY", "replace_with_your_key")
    with pytest.raises(ConfigError):
        ai_options()

    monkeypatch.setenv("AI_MODE", "mock")
    mock = ai_options()
    assert mock["provider"] == "mock" and mock["api_key"] == "" and mock["base"] == ""


def test_admin_backup_and_restore_drills(api, users):
    """D: real local scripts write backup_record/audit; both restore paths verify hashes."""
    admin, student = users[1], users[4]
    check(api.post("admin/backup", headers=student, json={"mode": "MYSQLDUMP"}), 403, "FORBIDDEN")
    check(api.post("admin/backup/restore", headers=student, json={}), 403, "FORBIDDEN")
    check(api.post("admin/backup", headers=admin, json={"mode": "UNKNOWN"}), 422, "VALIDATION_ERROR")
    check(api.post("admin/backup/restore", headers=admin, json={"backup_id": 999999999}), 404, "NOT_FOUND")

    backup_ids, audit_ids, files = [], [], []
    cfg = backup_options()
    try:
        dump = check(api.post("admin/backup", headers=admin, json={"mode": "MYSQLDUMP"}))
        backup_ids.append(dump["backup_id"])
        files.append(Path(cfg["backup_dir"]) / dump["file_name"])
        assert dump["status"] == "SUCCESS" and dump["backup_mode"] == "MYSQLDUMP"
        assert len(dump["checksum_sha256"]) == 64 and dump["size_bytes"] > 0

        exported = check(api.post("admin/backup", headers=admin, json={"mode": "SQL_EXPORT"}))
        backup_ids.append(exported["backup_id"])
        assert exported["status"] == "SUCCESS" and exported["backup_mode"] == "SQL_EXPORT"
        assert exported["source_rows"] == 900 and len(exported["checksum_sha256"]) == 64
        with transaction() as db:
            secure_dir = cfg["secure_dir"] or db.one("SELECT @@secure_file_priv AS path")["path"]
        files.append(Path(secure_dir) / "bookcycle_backup" / exported["file_name"])

        restored_db = check(api.post("admin/backup/restore", headers=admin,
                                     json={"backup_id": dump["backup_id"]}))
        audit_ids.append(restored_db["audit_id"])
        assert restored_db["ok"] is True and restored_db["backup_mode"] == "MYSQLDUMP"
        assert restored_db["tables_compared"] == 15 and restored_db["rows_compared"] > 5000
        assert restored_db["checksums_match"] and restored_db["row_counts_match"]
        assert restored_db["views_compared"] == 4 and restored_db["routines_compared"] == 3
        assert restored_db["triggers_compared"] == 4

        restored_sql = check(api.post("admin/backup/restore", headers=admin, json={}))
        audit_ids.append(restored_sql["audit_id"])
        assert restored_sql["ok"] is True and restored_sql["backup_mode"] == "SQL_EXPORT"
        assert restored_sql["table_name"] == "listing" and restored_sql["rows_compared"] == 900
        assert restored_sql["checksums_match"] is True and restored_sql["row_counts_match"] is True
        assert restored_sql["source_checksum"] == restored_sql["shadow_checksum"]

        acceptance = check(api.get("admin/acceptance", headers=admin))
        records = {row["backup_id"]: row for row in acceptance["backup_records"]}
        assert records[dump["backup_id"]]["status"] == "SUCCESS"
        assert records[exported["backup_id"]]["status"] == "SUCCESS"
        assert records[exported["backup_id"]]["checksum_sha256"] == exported["checksum_sha256"]
        checks = {row["audit_id"]: row for row in acceptance["restore_checks"]}
        assert checks[restored_db["audit_id"]]["detail"]["backup_mode"] == "MYSQLDUMP"
        assert checks[restored_sql["audit_id"]]["detail"]["table_name"] == "listing"
    finally:
        if backup_ids:
            marks = ",".join(["%s"] * len(backup_ids))
            with transaction() as db:
                db.execute(f"""DELETE FROM operation_audit
                               WHERE action='RESTORE_DRILL' AND object_id IN ({marks})""", tuple(backup_ids))
                db.execute(f"DELETE FROM backup_record WHERE backup_id IN ({marks})", tuple(backup_ids))
        for path in files:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
