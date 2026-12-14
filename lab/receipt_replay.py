"""Offline receipt replay for synthetic event streams. No observer or production configuration."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import time

from .longitudinal import last_poll, record_poll
from .store import _unique_json_object

_SOURCE = "synthetic-replay-v1"
_APP = 0x4C525031  # LRP1, dedicated scratch files only
_LIMIT = 128 * 1024


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _number(value):
    if type(value) is not int or not 0 < value < 2**63:
        raise ValueError("Synthetic identifiers must be positive integers")
    return value


def _project(events, request_id, digest):
    """Reconstruct from a complete ordered snapshot, retaining each first terminal."""
    if not isinstance(events, list) or not 1 <= len(events) <= 1000:
        raise ValueError("Expected 1 to 1000 synthetic events")
    claims, contracts = {}, set()
    held, added, duplicates = set(), [], []
    high = 0
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("Invalid synthetic event")
        eid, contract = _number(event.get("id")), _number(event.get("contract"))
        if eid <= high:
            raise ValueError("Event IDs must be strictly increasing")
        high = eid
        kind = event.get("kind")
        if kind == "CLAIM":
            if set(event) != {"id", "kind", "contract"} or contract in contracts:
                raise ValueError("Invalid or reused contract")
            contracts.add(contract)
            claims[eid] = dict(claim=eid, unit="synthetic", step=str(eid), contract=str(contract),
                               claim_digest=_hash(event), terminal=None, outcome=None, result=None,
                               cost={"reconciled": False})
            continue
        fields = {"id", "kind", "contract", "claim", "proof"}
        cid, proof = _number(event.get("claim")), _number(event.get("proof"))
        row = claims.get(cid)
        if (kind not in ("BLOCKED", "SUCCEEDED", "FAILED") or row is None
                or row["contract"] != str(contract)):
            raise ValueError("Unknown state or unbound receipt")
        result = _hash([row["claim_digest"], kind, proof])
        if set(event) == fields | {"amends", "supplement"}:
            _number(event["supplement"])
            if (kind != "BLOCKED" or _number(event["amends"]) != row["terminal"]
                    or result != row["result"] or cid in held):
                raise ValueError("Supplement must bind the original blocked receipt")
            added.append(eid)
        elif set(event) != fields:
            raise ValueError("Unexpected receipt fields")
        elif row["terminal"] is None:
            row.update(terminal=eid, outcome=kind, result=result)
        elif row["result"] == result:
            duplicates.append(eid)
        else:
            held.add(cid)
    pending = [c for c, row in claims.items() if c in held or row["terminal"] is None]
    summary = dict(request_id=request_id, sha256=digest, read_cursor=high,
                   settled_claim_prefix=min(pending)-1 if pending else high, held=sorted(held),
                   supplement_events=added, duplicate_events=duplicates,
                   claims=[dict(id=c, first_terminal=row["terminal"],
                                status="held" if c in held else row["outcome"] or "open")
                           for c, row in claims.items()])
    return summary, list(claims.values())


def _check(db, stored, events, summary, rows, current):
    high = summary["read_cursor"]
    anchor = _hash(events[-1])
    if (stored["cursor"] != high or stored["cursor_digest"] != anchor
            or json.loads(stored["inventory"]) != events or json.loads(stored["summary"]) != summary
            or stored["digest"] != _hash([high, anchor, events, summary, rows])):
        raise ValueError("Persisted replay checkpoint mismatch")
    if current:
        saved = db.execute("SELECT * FROM intake_attempts WHERE source=? ORDER BY claim", (_SOURCE,)).fetchall()
        fields = ("claim", "unit", "step", "contract", "terminal", "outcome")
        if len(saved) != len(rows) or any(json.loads(x["evidence"]) != row or any(x[k] != row[k] for k in fields)
                                         for x, row in zip(saved, rows)):
            raise ValueError("Persisted claims differ from the checkpoint")


def _commit(db, events, summary, rows, authorize):
    latest = last_poll(db, _SOURCE)
    if latest:
        prior = db.execute("SELECT * FROM intake_polls WHERE source=? AND "
                           "json_extract(summary,'$.request_id')=?", (_SOURCE, summary["request_id"])).fetchone()
        if prior:
            if json.loads(prior["summary"])["sha256"] != summary["sha256"]:
                raise ValueError("Request ID already bound to different bytes")
            _check(db, prior, events, summary, rows, prior["id"] == latest["id"])
            return prior["id"]  # immutable acknowledgement as of this request, not current state
        old = json.loads(latest["inventory"])
        if len(old) >= len(events) or events[:len(old)] != old:
            raise ValueError("New requests must extend, never replace, the previous snapshot")
        prev = json.loads(latest["summary"])
        _check(db, latest, old, *_project(old, prev["request_id"], prev["sha256"]), True)
    return record_poll(db, _SOURCE, latest["id"] if latest else None, "synthetic", summary["read_cursor"],
                       _hash(events[-1]), events, summary, rows, authorize)


def replay(directory, request_id, expected, stream):
    """Only accept a private /tmp/lab-replay-* directory and typed synthetic stdin."""
    import fcntl

    raw = stream.read(_LIMIT+1)
    if len(raw) > _LIMIT or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Missing, oversized or mismatched input")
    try:
        events = json.loads(raw, object_pairs_hook=_unique_json_object)
    except RecursionError:
        raise ValueError("Input nesting too deep") from None
    summary, rows = _project(events, _number(request_id), expected)
    base = directory.resolve(strict=True)
    if (directory.is_symlink() or base.parent != Path("/tmp").resolve()
            or not base.name.startswith("lab-replay-") or not base.is_dir()
            or base.stat().st_uid != os.getuid() or base.stat().st_mode & 0o077):
        raise ValueError("Use a private directory from mktemp -d /tmp/lab-replay-XXXXXXXX")
    target = base / "synthetic.sqlite3"
    lock = os.open(base, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        # Wait only for this scratch writer, never retry a partially executed commit.
        deadline = time.monotonic() + 2
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("Replay directory busy; retry the same request") from None
                time.sleep(min(0.025, remaining))
        locked = os.fstat(lock)
        if (not os.path.samestat(base.lstat(), locked) or locked.st_uid != os.getuid()
                or locked.st_mode & 0o077):
            raise ValueError("Replay directory changed while waiting")
        if set(base.iterdir()) - {target}:
            raise ValueError("Not a dedicated replay directory")
        new = not target.exists()
        if new:
            os.close(os.open(target, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600))
        info = target.lstat()

        def authorize():
            current = target.lstat()
            if (not stat.S_ISREG(current.st_mode) or current.st_nlink != 1 or current.st_mode & 0o077
                    or current.st_uid != os.getuid() or not os.path.samestat(info, current)
                    or not os.path.samestat(base.stat(), os.fstat(lock))):
                raise ValueError("Unsafe replay storage")

        authorize()
        if not new:
            with target.open("rb") as handle:
                header = handle.read(72)
            if header[:16] != b"SQLite format 3\0" or header[68:72] != _APP.to_bytes(4, "big"):
                raise ValueError("Not an isolated replay database")
        with closing(sqlite3.connect(target.as_uri()+"?mode=rw", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA synchronous=FULL")
            if new:
                db.execute(f"PRAGMA application_id={_APP}")
            pid = _commit(db, events, summary, rows, authorize)
            return dict(mode=_SOURCE, grants_execution=False, poll=pid, **summary)
    finally:
        os.close(lock)
