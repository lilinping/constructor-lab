"""Real CLI processes and throwaway synthetic SQLite; no observer, network or project database."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
STREAM = [
    {"id":100, "kind":"CLAIM", "contract":1},
    {"id":101, "kind":"BLOCKED", "contract":1, "claim":100, "proof":70},
    {"id":102, "kind":"CLAIM", "contract":2},
    {"id":103, "kind":"SUCCEEDED", "contract":2, "claim":102, "proof":71},
    {"id":104, "kind":"BLOCKED", "contract":1, "claim":100, "proof":70, "amends":101, "supplement":80},
    {"id":105, "kind":"CLAIM", "contract":3},
    {"id":106, "kind":"SUCCEEDED", "contract":3, "claim":105, "proof":72},
    {"id":107, "kind":"BLOCKED", "contract":3, "claim":105, "proof":73},
    {"id":108, "kind":"CLAIM", "contract":4},
    {"id":109, "kind":"SUCCEEDED", "contract":4, "claim":108, "proof":74},
]


@unittest.skipUnless(os.name == "posix", "POSIX scratch sandbox")
class ReceiptReplay(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="lab-replay-", dir="/tmp")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "synthetic.sqlite3"

    def command(self, events, rid=4, *, lose=False, prefix=(), digest=None, flag=True):
        raw = json.dumps(events, separators=(",", ":")).encode()
        args = [sys.executable, "-BEsS", "-m", "lab", *prefix, "replay-receipts",
                "--scratch", str(self.root), "--request-id", str(rid),
                "--sha256", digest or hashlib.sha256(raw).hexdigest()]
        if flag:
            args.append("--synthetic")
        sink = subprocess.PIPE
        if lose:
            reader, sink = os.pipe()
            os.close(reader)
        try:
            proc = subprocess.Popen(args, cwd=ROOT, stdin=subprocess.PIPE, stdout=sink, stderr=subprocess.PIPE,
                                    env={"PATH":"/usr/bin:/bin", "HOME":str(self.root), "LC_ALL":"C"})
        finally:
            if lose:
                os.close(sink)
        stdout, stderr = proc.communicate(raw, timeout=10)
        return proc, stdout, stderr

    def invoke(self, events, rid=4, *, lose=False, expected=0, **options):
        proc, stdout, stderr = self.command(events, rid, lose=lose, **options)
        if lose:
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn(b"BrokenPipe", stderr)
            return proc.pid
        self.assertEqual(proc.returncode, expected, stderr.decode())
        if not expected:
            return proc.pid, json.loads(stdout)
        self.assertNotIn(b"Traceback", stderr)

    def snapshot(self):
        db = sqlite3.connect(self.db.as_uri()+"?mode=ro", uri=True)
        try:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertFalse(db.execute("PRAGMA foreign_key_check").fetchall())
            return (hashlib.sha256(self.db.read_bytes()).hexdigest(),
                    db.execute("SELECT count(*) FROM intake_polls").fetchone()[0],
                    db.execute("SELECT claim,terminal,outcome FROM intake_attempts ORDER BY claim").fetchall())
        finally:
            db.close()

    def test_ack_loss_and_two_process_replays(self):
        _, first = self.invoke(STREAM[:2], 1)
        _, supplemented = self.invoke(STREAM[:5], 2)
        _, before = self.invoke(STREAM[:7], 3)
        self.assertEqual(first["claims"][0], supplemented["claims"][0])
        self.assertEqual(supplemented["supplement_events"], [104])
        self.assertEqual(before["settled_claim_prefix"], 106)
        lost = self.invoke(STREAM, lose=True)
        disk = self.snapshot()
        self.assertEqual(disk[1:], (4, [(100,101,"BLOCKED"), (102,103,"SUCCEEDED"),
                                        (105,106,"SUCCEEDED"), (108,109,"SUCCEEDED")]))
        p1, ack = self.invoke(STREAM)
        self.assertEqual(self.snapshot(), disk)
        p2, again = self.invoke(STREAM)
        self.assertEqual(len({lost, p1, p2}), 3)
        self.assertEqual(self.snapshot(), disk)
        self.assertEqual(ack, again)
        self.assertEqual((ack["poll"], ack["read_cursor"], ack["settled_claim_prefix"]), (4,109,104))
        self.assertEqual(ack["held"], [105])
        self.assertEqual([r["status"] for r in ack["claims"]], ["BLOCKED","SUCCEEDED","held","SUCCEEDED"])
        self.assertFalse(ack["grants_execution"])
        self.assertEqual(self.invoke(STREAM[:2], 1)[1], first)
        self.assertEqual(self.snapshot(), disk)

    def race(self, other):
        """Let two real CLI processes queue behind the same short-lived writer."""
        import fcntl
        from concurrent.futures import ThreadPoolExecutor, wait
        with ThreadPoolExecutor(max_workers=2) as pool:
            gate = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                fcntl.flock(gate, fcntl.LOCK_EX)
                jobs = [pool.submit(self.command, events) for events in (STREAM, other)]
                wait(jobs, timeout=0.3)
            finally:
                os.close(gate)
            return [job.result() for job in jobs]

    def test_concurrent_identical_requests_share_one_ack(self):
        first, second = self.race(STREAM)
        self.assertNotEqual(first[0].pid, second[0].pid)
        for proc, out, err in (first, second):
            self.assertEqual(proc.returncode, 0, err.decode())
            self.assertEqual(json.loads(out)["poll"], 1)
        self.assertEqual(first[1], second[1])
        _, polls, attempts = self.snapshot()
        self.assertEqual((polls, len(attempts)), (1, 4))

    def test_concurrent_request_id_mismatch_is_not_a_busy_error(self):
        other = STREAM[:-1] + [dict(STREAM[-1], proof=75)]
        pair = self.race(other)
        self.assertEqual(sorted(p.returncode for p, _, _ in pair), [0, 2])
        before = self.snapshot()
        self.assertEqual(before[1], 1)
        for events, (proc, out, err) in zip((STREAM, other), pair):
            if proc.returncode:
                self.assertIn(b"Request ID already bound to different bytes", err)
            else:
                self.assertEqual(json.loads(out), self.invoke(events)[1])
        self.assertEqual(self.snapshot(), before)

    def test_contended_directory_times_out_without_creating_files(self):
        import fcntl
        gate = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(gate, fcntl.LOCK_EX)
            proc, _, err = self.command(STREAM)
            self.assertEqual(proc.returncode, 2)
            self.assertIn(b"Replay directory busy", err)
            self.assertEqual(list(self.root.iterdir()), [])
        finally:
            os.close(gate)

    def test_same_id_different_input_or_rewritten_prefix(self):
        self.invoke(STREAM[:2], 1)
        before = self.snapshot()
        self.invoke(STREAM, 1, expected=2)
        self.invoke(STREAM[:2], 2, expected=2)
        self.invoke([STREAM[0], dict(STREAM[1], proof=75)] + STREAM[2:], 2, expected=2)
        self.invoke(STREAM, 2, digest="0"*64, expected=2)
        self.assertEqual(self.snapshot(), before)

    def test_open_then_closed_and_exact_duplicate(self):
        self.assertEqual(self.invoke(STREAM[:1], 1)[1]["settled_claim_prefix"], 99)
        _, ack = self.invoke(STREAM[:2]+[dict(STREAM[1], id=119)], 2)
        self.assertEqual(ack["duplicate_events"], [119])
        self.assertEqual(self.snapshot()[2], [(100,101,"BLOCKED")])

    def test_reject_unbound_and_non_synthetic_inputs(self):
        for item in [dict(STREAM[4], proof=90), dict(STREAM[4], amends=102), dict(STREAM[4], contract=3),
                     dict(STREAM[4], id=True), dict(STREAM[4], path="no-file")]:
            self.invoke(STREAM[:2]+[item], expected=2)
        self.invoke(STREAM, flag=False, expected=2)
        self.invoke(STREAM, prefix=["--db", str(self.root/"other.sqlite3")], expected=2)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_foreign_storage_is_not_a_target(self):
        self.db.write_bytes(b"unrelated")
        self.db.chmod(0o600)
        self.invoke(STREAM, expected=2)
        self.assertEqual(self.db.read_bytes(), b"unrelated")
        self.db.unlink()
        self.db.symlink_to(self.root/"missing")
        self.invoke(STREAM, expected=2)
        self.assertFalse((self.root/"missing").exists())

    def test_mutated_terminal_is_not_success(self):
        self.invoke(STREAM)
        db = sqlite3.connect(self.db)
        try:
            db.execute("UPDATE intake_attempts SET outcome='SUCCEEDED' WHERE claim=100")
            db.commit()
        finally:
            db.close()
        prior = self.snapshot()
        self.invoke(STREAM, expected=2)
        self.assertEqual(self.snapshot(), prior)

    def test_checkpoint_corruption_is_not_success(self):
        self.invoke(STREAM)
        db = sqlite3.connect(self.db)
        try:
            db.execute("UPDATE intake_polls SET digest='wrong' WHERE id=1")
            db.commit()
        finally:
            db.close()
        prior = self.snapshot()
        self.invoke(STREAM, expected=2)
        self.assertEqual(self.snapshot(), prior)


if __name__ == "__main__":
    unittest.main()
