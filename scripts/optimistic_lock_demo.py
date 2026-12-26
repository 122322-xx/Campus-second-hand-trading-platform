"""S21: two tabs read the same version, then submit different prices."""
from demo_support import api_server, fixtures, login, publish, race, transaction


def run(client):
    seller = login(client, 4)
    with fixtures() as tag:
        lid = publish(client, seller, tag)
        path = f"listings/{lid}"
        versions = [client.get(path).json()["version"] for _ in range(2)]
        print(f"listing={lid}, versions read={versions}")
        assert versions == [0, 0]
        prices = ["28.00", "29.50"]
        results = race(client, [
            ("PATCH", path, seller, {"version": v, "sale_price": price}) for v, price in zip(versions, prices)
        ], lid)
        assert sorted(r.status_code for r in results) == [200, 409]
        winner = next(i for i, r in enumerate(results) if r.status_code == 200)
        assert results[1 - winner].json()["code"] == "VERSION_CONFLICT"
        with transaction() as db:
            row = db.one("SELECT version,sale_price FROM listing WHERE listing_id=%s", (lid,))
            audits = db.all("""SELECT user_id,detail_json FROM operation_audit
                          WHERE object_type='LISTING' AND object_id=%s AND action='PRICE_CHANGE'""", (lid,))
        print("Committed:", row, "audit:", audits)
        assert row["version"] == 1 and str(row["sale_price"]) == prices[winner]
        assert len(audits) == 1 and audits[0]["user_id"] == 4


if __name__ == "__main__":
    with api_server() as client:
        run(client)
    print("PASS: optimistic locking and price audit")
