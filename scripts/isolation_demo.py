"""S21. Run the same two connections through controlled interleavings on disposable rows."""
from demo_support import fixtures, transaction


def run(observe=None):
    insert = """INSERT INTO listing(book_id,seller_id,condition_grade,original_price,sale_price,campus)
                VALUES(1,4,'GOOD',90,33,%s)"""
    with fixtures() as tag:
        with transaction() as setup:
            lid = setup.insert(insert, (tag,))
        print("Fixture listing", lid, "campus", tag)
        with transaction() as a, transaction() as b:
            connections = {}
            labels = {}
            for db in (a, b):
                info = db.one("SELECT CONNECTION_ID() AS id, @@transaction_isolation AS isolation_level")
                assert info["isolation_level"] == "READ-COMMITTED"
                connections[db] = info["id"]
            assert connections[a] != connections[b]

            def step(db, sql, args=()):
                if sql.startswith("SELECT"):
                    result = next(iter(db.one(sql, args).values()))
                else:
                    result = db.execute(sql, args)
                statement = " ".join(sql.split())
                print(f"T{labels[db]} conn={connections[db]} {statement}", args or "", "=>", result)
                return result

            def begin(n):
                for db, number in ((a, n), (b, n + 1)):
                    labels[db] = number
                    step(db, "START TRANSACTION")
                    level = step(db, "SELECT @@transaction_isolation")
                    assert level == ("READ-UNCOMMITTED" if db is b and n == 9 else "READ-COMMITTED")

            def end(db, rollback=False):
                # Optional external observation for the report. The app needs no PROCESS privilege.
                if observe:
                    print(f"T{labels[db]} innodb_trx_id={observe(connections[db])}")
                step(db, "ROLLBACK" if rollback else "COMMIT")

            read = "SELECT version FROM listing WHERE listing_id=%s"
            write = "UPDATE listing SET version=%s WHERE listing_id=%s"
            print("\n1. Lost update without a version predicate")
            begin(1)
            va = step(a, read, (lid,))
            vb = step(b, read, (lid,))
            assert va == vb == 0
            step(a, write, (va + 1, lid))
            end(a)
            step(b, write, (vb + 1, lid))
            final = step(b, read, (lid,))
            end(b)
            assert final == 1
            print("Two increments based on stale values: expected 2, got 1.")

            def dirty_attempt(n, expected):
                begin(n)
                step(a, write, (99, lid))
                seen = step(b, read, (lid,))
                end(a, rollback=True)
                restored = step(b, read, (lid,))
                end(b)
                assert (seen, restored) == (expected, 1 if n == 3 else 2)

            print("\n2. Dirty read attempt at READ COMMITTED")
            dirty_attempt(3, 1)
            print("Dirty read prevented. The uncommitted 99 was invisible.")

            print("\n3. Non-repeatable read")
            begin(5)
            before = step(b, read, (lid,))
            step(a, write, (2, lid))
            end(a)
            after = step(b, read, (lid,))
            end(b)
            assert (before, after) == (1, 2)

            print("\n4. Phantom read")
            begin(7)
            count = "SELECT COUNT(*) FROM listing WHERE campus=%s AND seller_id=4"
            before = step(b, count, (tag,))
            step(a, insert, (tag,))
            end(a)
            after = step(b, count, (tag,))
            end(b)
            assert (before, after) == (1, 2)

            print("\nControl only: allow dirty reads on B, no change to global settings")
            labels[b] = "10-setup"
            step(b, "SET SESSION TRANSACTION ISOLATION LEVEL READ UNCOMMITTED")
            dirty_attempt(9, 99)
            print("Control saw uncommitted 99 followed by 2 after rollback.")
    print("PASS: four READ COMMITTED experiments and READ UNCOMMITTED control")


if __name__ == "__main__":
    run()
