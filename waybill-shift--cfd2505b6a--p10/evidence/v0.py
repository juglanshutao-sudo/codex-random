"""One-car experiment: retry a receipt while a second car remains on the train."""
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE cards(id PRIMARY KEY, face, location);
CREATE TABLE receipts(run, id, PRIMARY KEY(run,id));
INSERT INTO cards VALUES('W-11',4,'ON TRAIN'), ('W-23',1,'ON TRAIN');
""")
for attempt in range(2):
    with db:
        inserted = db.execute("INSERT OR IGNORE INTO receipts VALUES(1,'W-11')").rowcount
        if inserted:
            db.execute("UPDATE cards SET face=face%4+1,location='PIER' WHERE id='W-11'")
    print("attempt", attempt + 1, "inserted", inserted, list(db.execute("SELECT * FROM cards ORDER BY id")))
assert list(db.execute("SELECT face FROM cards ORDER BY id")) == [(1,), (1,)]
assert db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0] == 1
