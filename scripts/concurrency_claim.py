"""S21: real simultaneous HTTP claims, using different buyers and duplicate retries."""
from uuid import uuid4

from demo_support import api_server, fixtures, login, publish, race, transaction


def run(client):
    seller, buyer, other = (login(client, uid) for uid in (4, 5, 6))
    with fixtures() as tag:
        for replay in (False, True):
            listing_id = publish(client, seller, tag)
            print("Same-key retry" if replay else "Different buyers", f"listing={listing_id}")
            key = str(uuid4())
            second = buyer if replay else other
            responses = race(client, [
                ("POST", "orders", {**buyer, "Idempotency-Key": key}, {"listing_id": listing_id}),
                ("POST", "orders", {**second, "Idempotency-Key": key if replay else str(uuid4())},
                 {"listing_id": listing_id}),
            ], listing_id)
            if replay:
                assert [r.status_code for r in responses] == [200, 200]
                assert sorted(r.json()["replayed"] for r in responses) == [False, True]
                assert responses[0].json()["order_id"] == responses[1].json()["order_id"]
            else:
                assert sorted(r.status_code for r in responses) == [200, 409]
                assert next(r for r in responses if r.status_code == 409).json()["code"] == "LISTING_NOT_AVAILABLE"
            with transaction() as db:
                state = db.one("""SELECT l.status,COUNT(DISTINCT o.order_id) AS orders,COUNT(e.event_id) AS events
                    FROM listing l JOIN trade_order o USING(listing_id) JOIN order_event e USING(order_id)
                    WHERE l.listing_id=%s GROUP BY l.status""", (listing_id,))
            print("Committed state:", state)
            assert state == {"status": "RESERVED", "orders": 1, "events": 1}


if __name__ == "__main__":
    with api_server() as client:
        run(client)
    print("PASS: concurrent claims and idempotency")
