"""Isolated receipt transactions."""

_SCHEMA = """
CREATE TABLE IF NOT EXISTS intake_polls (
    id INTEGER PRIMARY KEY, source TEXT NOT NULL, observed_at TEXT NOT NULL,
    cursor INTEGER NOT NULL, cursor_digest TEXT NOT NULL, digest TEXT NOT NULL,
    inventory TEXT NOT NULL, summary TEXT NOT NULL, UNIQUE(source,digest)
);
CREATE TABLE IF NOT EXISTS intake_attempts (
    source TEXT NOT NULL, claim INTEGER NOT NULL, unit TEXT NOT NULL, step TEXT NOT NULL,
    contract TEXT NOT NULL, terminal INTEGER, outcome TEXT, evidence TEXT NOT NULL,
    first_poll INTEGER NOT NULL REFERENCES intake_polls(id),
    last_poll INTEGER NOT NULL REFERENCES intake_polls(id),
    PRIMARY KEY(source,claim), UNIQUE(source,contract), UNIQUE(source,terminal)
);
"""


def last_poll(db, source):
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='intake_polls'").fetchone():
        return db.execute("SELECT * FROM intake_polls WHERE source=? ORDER BY id DESC LIMIT 1",
                          (source,)).fetchone()


def record_poll(db, source, previous, observed_at, cursor, anchor, inventory, summary, attempts, authorize):
    """One local transaction. No assignments. Multiple polls of an open claim cost one attempt."""
    import hashlib
    import json

    def encode(value):
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

    authorize()
    db.executescript(_SCHEMA)
    digest = hashlib.sha256(encode([cursor, anchor, inventory, summary, attempts]).encode()).hexdigest()
    with db:
        db.execute("BEGIN IMMEDIATE")
        last = last_poll(db, source)
        if (last["id"] if last else None) != previous or (last and cursor < last["cursor"]):
            raise ValueError("Stale poll or queue reset")
        if last and last["digest"] == digest:
            return last["id"]
        pid = db.execute("INSERT INTO intake_polls(source,observed_at,cursor,cursor_digest,digest,inventory,summary) "
                         "VALUES (?,?,?,?,?,?,?)", (source, observed_at, cursor, anchor, digest,
                                                   encode(inventory), encode(summary))).lastrowid
        for item in attempts:
            cid = item["claim"]
            identity = (item["unit"], item["step"], item["contract"])
            row = db.execute("SELECT * FROM intake_attempts WHERE source=? AND claim=?",
                             (source, cid)).fetchone()
            terminal, outcome = item["terminal"], item["outcome"]
            if row is None:
                db.execute("INSERT INTO intake_attempts VALUES (?,?,?,?,?,?,?,?,?,?)",
                           (source, cid, *identity, terminal, outcome, encode(item), pid, pid))
                continue
            prior = json.loads(row["evidence"])
            waits = item.get("wait_receipts", [])
            old_waits = prior.get("wait_receipts", [])
            # Older snapshots treated WAITING as terminal. Retain the exact receipt on transition.
            waiting = row["outcome"] == "WAITING"
            if (waits[:len(old_waits)] != old_waits or
                    (waiting and row["terminal"] is not None and not any(
                        w["event"] == row["terminal"] and w["result"] == prior["result"] for w in waits))):
                raise ValueError("Waiting receipt lost or changed")
            if (tuple(row[k] for k in ("unit", "step", "contract")) != identity
                    or prior["claim_digest"] != item["claim_digest"]
                    or (row["terminal"] is not None and not waiting and
                        (row["terminal"], row["outcome"], prior["result"]) !=
                        (terminal, outcome, item["result"]))):
                raise ValueError("Inconsistent claim or terminal receipt")
            if row["evidence"] != encode(item):
                db.execute("UPDATE intake_attempts SET terminal=?,outcome=?,evidence=?,last_poll=? "
                           "WHERE source=? AND claim=?", (terminal, outcome, encode(item), pid, source, cid))
        authorize()
    return pid
