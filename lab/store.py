"""Local task, attempt, review and cost records."""

from collections import Counter
from contextlib import AbstractContextManager
from decimal import Decimal, InvalidOperation
import json
import sqlite3


ORIGINS = ("synthetic",)
LABOR_CATEGORIES = ("work", "rework", "supervision", "review", "learning", "setup", "cognitive", "maintenance")
COST_CATEGORIES = (*LABOR_CATEGORIES, "model", "tool", "other")
SPEC_FIELDS = ("types", "deliverables", "constraints", "capabilities", "dependencies")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY,
    domain TEXT NOT NULL,
    title TEXT NOT NULL,
    brief TEXT NOT NULL,
    criteria TEXT NOT NULL,
    origin TEXT NOT NULL,
    external_id TEXT UNIQUE,
    traits TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    task_id INTEGER NOT NULL REFERENCES tasks(id),
    arm TEXT NOT NULL,
    mode TEXT NOT NULL,
    phase TEXT NOT NULL,
    model TEXT NOT NULL,
    tool_budget INTEGER NOT NULL,
    route TEXT NOT NULL,
    pair TEXT,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'completed', 'failed')),
    result TEXT,
    error TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at TEXT
);

CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES runs(id),
    verdict TEXT NOT NULL CHECK (verdict IN ('pass', 'fail')),
    checks TEXT NOT NULL,
    note TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS costs (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES runs(id),
    category TEXT NOT NULL,
    minutes TEXT NOT NULL,
    amount TEXT,
    note TEXT NOT NULL,
    provider TEXT,
    capability TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS runs_pair_idx ON runs(phase, pair) WHERE pair IS NOT NULL;
CREATE INDEX IF NOT EXISTS reviews_run_idx ON reviews(run_id);
CREATE INDEX IF NOT EXISTS costs_run_idx ON costs(run_id);
CREATE TABLE IF NOT EXISTS run_audits (
    run_id INTEGER NOT NULL REFERENCES runs(id),
    scope TEXT NOT NULL CHECK(scope IN ('artifact','delivery')),
    ref TEXT NOT NULL, reviewer TEXT NOT NULL, rule TEXT NOT NULL,
    finding TEXT NOT NULL CHECK(finding IN ('verified','pending','failed')),
    evidence TEXT NOT NULL, recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(run_id,scope,ref)
);
CREATE TABLE IF NOT EXISTS task_specs (
    task_id INTEGER PRIMARY KEY REFERENCES tasks(id), details TEXT NOT NULL
);
"""


def _choice(value, choices, field):
    if value not in choices:
        raise ValueError(f"{field} must be one of {', '.join(choices)}")
    return value


def _text(value, field, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{field} must be nonempty text of at most {limit} characters")
    return value.strip()


def _text_list(values, field, max_items, max_length, *, allow_empty=False):
    if (
        not isinstance(values, (list, tuple))
        or len(values) > max_items
        or (not values and not allow_empty)
    ):
        raise ValueError(f"{field} must be a list with {'up to' if allow_empty else '1 to'} {max_items} items")
    return [_text(value, field, max_length) for value in values]


def _number(value, field):
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        number = Decimal("NaN")
    if not number.is_finite() or not 0 <= number <= 1_000_000_000 or number.as_tuple().exponent < -12:
        raise ValueError(f"{field} must be a nonnegative number up to 1 billion with at most 12 decimal places")
    return number


def _json(value):
    try:
        return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True)
    except (TypeError, ValueError):
        raise ValueError("record contains data that cannot be stored as JSON") from None


def _decoded(row, *fields):
    result = dict(row)
    for field in fields:
        if result[field] is not None:
            result[field] = json.loads(result[field])
    return result


def _unique_json_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


class Store(AbstractContextManager):
    """A fresh in-memory ledger. No file, project or API access."""

    def __init__(self):
        self._db = sqlite3.connect(":memory:")
        self._db.row_factory = sqlite3.Row
        try:
            self._db.execute("PRAGMA foreign_keys = ON")
            self._db.executescript(_SCHEMA)
        except BaseException:
            self._db.close()
            raise

    def __exit__(self, *exc_info):
        self._db.close()

    def _insert_task(self, domain, title, brief, criteria, origin, external_id, traits, **details):
        if set(details) - set(SPEC_FIELDS):
            raise ValueError("Unsupported task metadata")
        spec = {k: _text_list(details.get(k, ()), k, 50, 120 if k in ("types", "capabilities") else 500,
                              allow_empty=True) for k in SPEC_FIELDS}
        domain = _text(domain or "unknown", "domain", 120)
        labels = ([] if domain == "unknown" else [domain]) + spec["types"]
        spec["types"] = list(dict.fromkeys(labels)) or ["unknown"]
        domain = spec["types"][0]
        fields = (
            _text(domain, "domain", 120),
            _text(title, "title", 240),
            _text(brief, "brief", 4000),
            _json(_text_list(criteria, "criteria", 20, 500)),
            _choice(origin, ORIGINS, "origin"),
            _text(external_id, "external_id", 240) if external_id is not None else None,
            _json(_text_list(traits, "traits", 20, 80, allow_empty=True)),
        )
        previous = self._db.execute(
            "SELECT id, domain, title, brief, criteria, origin, external_id, traits "
            "FROM tasks WHERE external_id = ?",
            (fields[5],),
        ).fetchone()
        if previous is not None:
            existing = self.task(previous["id"])
            if tuple(previous)[1:] != fields or any(existing[k] != spec[k] for k in SPEC_FIELDS):
                raise ValueError("external_id already refers to a different task")
            return previous["id"], False
        cursor = self._db.execute(
            "INSERT INTO tasks (domain, title, brief, criteria, origin, external_id, traits) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            fields,
        )
        self._db.execute("INSERT INTO task_specs VALUES (?,?)", (cursor.lastrowid, _json(spec)))
        return cursor.lastrowid, True

    def add_task(self, domain, title, brief, criteria, external_id=None, traits=(), **details):
        origin = "synthetic"
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            task_id, _ = self._insert_task(domain, title, brief, criteria, origin, external_id, traits, **details)
        return task_id

    def _one(self, table, record_id):
        # Table names are chosen by this module, never by command-line input.
        row = self._db.execute(f"SELECT * FROM {table} WHERE id = ?", (record_id,)).fetchone()
        if row is None:
            raise ValueError(f"no {table.removesuffix('s')} with id {record_id}")
        return row

    def task(self, task_id):
        task = _decoded(self._one("tasks", task_id), "criteria", "traits")
        row = self._db.execute("SELECT details FROM task_specs WHERE task_id=?", (task_id,)).fetchone()
        spec = json.loads(row[0]) if row else {k: [task["domain"]] if k == "types" else [] for k in SPEC_FIELDS}
        return {**task, **spec, "goal": task["brief"]}

    def tasks(self):
        return [self.task(row[0]) for row in self._db.execute("SELECT id FROM tasks ORDER BY id")]

    def start_run(self, task_id):
        """Open a ledger entry, not an execution request."""
        arm, mode, phase = "local", "local", "baseline"
        model, tool_budget, route, pair = None, 0, {}, None
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            self._one("tasks", task_id)
            cursor = self._db.execute(
                "INSERT INTO runs (task_id, arm, mode, phase, model, tool_budget, route, pair) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (task_id, arm, mode, phase, model or "unrecorded", tool_budget, _json(route), pair),
            )
            run_id = cursor.lastrowid
        return run_id

    def finish_run(self, run_id, *, status, result=None, error=None):
        _choice(status, ("completed", "failed", "partial", "unknown", "budget_stop", "aborted"), "status")
        if result is not None and not isinstance(result, dict):
            raise ValueError("result must be a record")
        for key in ("program_ended", "artifact_exists", "passed"):
            if result and key in result and type(result[key]) is not bool:
                raise ValueError(f"{key} must be Boolean when supplied")
        if isinstance(result, dict) and "completion" in result:
            raise ValueError("Use the attempt status for partial or unknown completion")
        if status in ("partial", "unknown", "budget_stop", "aborted"):
            result = {**(result or {}), "completion": status}
            status = "completed"  # Legacy column records that the reporting attempt closed.
        if status == "failed":
            error = _text(error, "error", 3000)
        if status == "completed" and error is not None:
            raise ValueError("completed attempts cannot have a failure reason")
        with self._db:
            self._one("runs", run_id)
            cursor = self._db.execute(
                "UPDATE runs SET status = ?, result = ?, error = ?, finished_at = CURRENT_TIMESTAMP "
                "WHERE id = ? AND status = 'pending'",
                (status, _json(result) if result is not None else None, error, run_id),
            )
            if cursor.rowcount != 1:
                raise ValueError("attempt is already finished")

    def review(self, run_id, *, verdict, checks, note, reviewer):
        _choice(verdict, ("pass", "fail"), "verdict")
        note = _text(note, "review evidence", 3000)
        reviewer = _text(reviewer, "reviewer", 120)
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            run = self._one("runs", run_id)
            criteria = self.task(run["task_id"])["criteria"]
            if not isinstance(checks, (list, tuple)) or len(checks) != len(criteria) or any(
                type(value) is not bool for value in checks
            ):
                raise ValueError("provide one Boolean check per task criterion in its original order")
            if run["status"] == "pending":
                raise ValueError("finish the attempt before reviewing it")
            result = json.loads(run["result"] or "{}")
            if verdict == "pass" and (run["status"] != "completed" or not all(checks)
                                      or (isinstance(result, dict) and
                                          (result.get("completion") is not None
                                           or result.get("passed") is False
                                           or result.get("program_ended") is False
                                           or result.get("artifact_exists") is False))):
                raise ValueError("passing requires a completed attempt and all criteria met")
            cursor = self._db.execute(
                "INSERT INTO reviews (run_id, verdict, checks, note, reviewer) VALUES (?, ?, ?, ?, ?)",
                (run_id, verdict, _json(checks), note, reviewer),
            )
        return cursor.lastrowid

    def audit(self, run_id, *, scope, ref, reviewer, rule, finding, evidence):
        """Append a scoped evidence receipt. Never change the original task or verdict."""
        if not isinstance(evidence, dict) or not evidence:
            raise ValueError("Missing audit evidence")
        values = (_choice(scope, ("artifact", "delivery"), "scope"), _text(ref, "reference", 200),
                  _text(reviewer, "reviewer", 120), _text(rule, "rule", 1000),
                  _choice(finding, ("verified", "pending", "failed"), "finding"), _json(evidence))
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            if self._one("runs", run_id)["status"] == "pending":
                raise ValueError("Unfinished attempt")
            old = self._db.execute("SELECT scope,ref,reviewer,rule,finding,evidence FROM run_audits "
                                   "WHERE run_id=? AND scope=? AND ref=?", (run_id, *values[:2])).fetchone()
            if old is not None:
                if tuple(old) != values:
                    raise ValueError("Conflicting audit reference")
                return
            self._db.execute("INSERT INTO run_audits(run_id,scope,ref,reviewer,rule,finding,evidence) "
                             "VALUES(?,?,?,?,?,?,?)", (run_id, *values))

    def artifact_coverage(self, run_id):
        """Read scoped, versioned synthetic artifact evidence; never issue a verdict."""
        task_id = self._one("runs", run_id)["task_id"]
        rules = json.loads(self._one("tasks", task_id)["criteria"])
        if rules != _text_list(rules, "criteria", 20, 500):
            raise ValueError("malformed declared criteria")
        counts = Counter(rules)
        findings_by_rule = {rule: set() for rule in rules}
        unsupported = Counter()
        for row in self._db.execute(
            "SELECT rule, finding, evidence FROM run_audits WHERE run_id=? AND scope='artifact'", (run_id,)
        ):
            rule, finding, raw = row
            if rule not in findings_by_rule:
                continue
            try:
                evidence = json.loads(raw, object_pairs_hook=_unique_json_object)
                _json(evidence)  # Reject non-finite numbers, including in extra measurements.
                if not isinstance(evidence, dict) or evidence.get("schema") != "artifact-check/v1":
                    raise ValueError("unversioned artifact evidence")
                _text(evidence.get("observation"), "artifact observation", 3000)
                _choice(finding, ("verified", "pending", "failed"), "finding")
            except (TypeError, ValueError, RecursionError):
                unsupported[rule] += 1
                continue
            findings_by_rule[rule].add(finding)
        checks = []
        for rule in rules:
            findings = sorted(findings_by_rule[rule])
            state = "unknown"
            if counts[rule] == 1 and not unsupported[rule] and findings in (["verified"], ["failed"]):
                state = findings[0]
            checks.append({"rule": rule, "state": state, "findings": findings,
                           "unsupported_receipts": unsupported[rule]})
        return {"checks": checks, "all_verified": all(c["state"] == "verified" for c in checks)}

    def log_cost(self, run_id, *, category, minutes=0, amount=None, note="", provider=None, capability=None):
        _choice(category, COST_CATEGORIES, "cost category")
        minutes = _number(minutes, "minutes")
        amount = _number(amount, "USD amount") if amount is not None else None
        if category not in LABOR_CATEGORIES and minutes:
            raise ValueError("record human time using a labor category")
        if not isinstance(note, str) or len(note) > 3000:
            raise ValueError("cost note must be text of at most 3000 characters")
        provider = _text(provider, "provider", 120) if provider is not None else None
        capability = _text(capability, "capability", 240) if capability is not None else None
        with self._db:
            self._one("runs", run_id)
            cursor = self._db.execute(
                "INSERT INTO costs (run_id, category, minutes, amount, note, provider, capability) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (run_id, category, str(minutes), str(amount) if amount is not None else None, note, provider, capability),
            )
        return cursor.lastrowid

    def price_cost(self, cost_id, amount):
        """Resolve a previously unknown direct fee with its reconciled USD amount."""
        amount = _number(amount, "USD amount")
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            cost = self._one("costs", cost_id)
            if cost["category"] in LABOR_CATEGORIES:
                raise ValueError("use a labor rate to price recorded labor")
            if cost["amount"] is not None:
                if Decimal(cost["amount"]) == amount:
                    return
                raise ValueError("fee already has a different recorded amount")
            self._db.execute("UPDATE costs SET amount = ? WHERE id = ?", (str(amount), cost_id))

    def run(self, run_id):
        run = _decoded(self._one("runs", run_id), "route", "result")
        run["attempt"] = self._db.execute("SELECT count(*) FROM runs WHERE task_id=? AND id<=?",
                                         (run["task_id"], run_id)).fetchone()[0]
        run["audits"] = [_decoded(r, "evidence") for r in self._db.execute(
            "SELECT * FROM run_audits WHERE run_id=? ORDER BY recorded_at,scope", (run_id,))]
        run["estimates"] = []
        run["reviews"] = [
            _decoded(row, "checks")
            for row in self._db.execute("SELECT * FROM reviews WHERE run_id = ? ORDER BY id", (run_id,))
        ]
        run["review"] = run["reviews"][-1] if run["reviews"] else None
        run["costs"] = [
            dict(row) for row in self._db.execute("SELECT * FROM costs WHERE run_id = ? ORDER BY id", (run_id,))
        ]
        result = run["result"] if isinstance(run["result"], dict) else {}
        if result.get("completion") in ("partial", "unknown", "budget_stop", "aborted"):
            run["status"] = result["completion"]
        run["evidence"] = {
            "program_ended": result.get("program_ended"),
            "artifact_exists": result.get("artifact_exists"),
            "checks_passed": result.get("passed"),
            "acceptance": run["review"]["verdict"] if run["review"] else
                ("pending" if run["status"] == "completed" else "unreviewed"),
        }
        if run["review"]:
            run["review"]["rule"] = self.task(run["task_id"])["criteria"]
        return run

    def runs(self):
        return [self.run(row["id"]) for row in self._db.execute("SELECT id FROM runs ORDER BY id")]

    def summary(self, *, labor_per_hour=None):
        """Include retries and failures in cost, and count qualified tasks only once per arm."""
        labor_rate = _number(labor_per_hour, "labor rate") if labor_per_hour is not None else None
        groups = {}
        for run in self.runs():
            origin = self.task(run["task_id"])["origin"]
            key = (origin, run["phase"], run["arm"], "dry" if run["mode"] == "dry" else "activity")
            groups.setdefault(key, []).append(run)
        return [
            _summarize_group(origin, phase, arm, exposure, runs, labor_rate)
            for (origin, phase, arm, exposure), runs in sorted(groups.items())
        ]


def _summarize_group(origin, phase, arm, exposure, runs, labor_rate):
    cash = Decimal(0)
    minutes = Counter()
    states = Counter()
    verdicts = Counter()
    missing_categories = Counter()
    unpriced_entries = 0
    qualified = set()
    pending_review = set()
    cash_recorded = False
    estimated = []
    for run in runs:
        states[run["status"]] += 1
        review = run["review"]
        verdict = review["verdict"] if review else "unreviewed"
        verdicts[verdict] += 1
        if verdict == "pass":
            qualified.add(run["task_id"])
        elif run["evidence"]["acceptance"] == "pending":
            pending_review.add(run["task_id"])
        seen = set()
        estimated.extend(Decimal(row["amount"]) for row in run["estimates"])
        for cost in run["costs"]:
            category = cost["category"]
            seen.add(category)
            minutes[category] += Decimal(cost["minutes"])
            if cost["amount"] is not None:
                cash_recorded = True
                cash += Decimal(cost["amount"])
            elif category not in LABOR_CATEGORIES:
                unpriced_entries += 1
        missing_categories.update(set(COST_CATEGORIES) - seen)
    labor_minutes = sum(minutes.values(), start=Decimal(0))
    has_labor = any(k in minutes for k in LABOR_CATEGORIES)
    unpriced_labor = labor_rate is None and labor_minutes > 0
    if labor_rate is None:
        labor_cost = None if unpriced_labor else Decimal(0)
    else:
        labor_cost = labor_minutes * labor_rate / 60
    known_total = cash + (labor_cost if labor_cost is not None else 0)
    fully_priced = not (missing_categories or unpriced_entries or unpriced_labor or states["pending"])
    enrolled = len({run["task_id"] for run in runs})
    # Another review of an already qualified task cannot add a second delivery.
    awaiting = pending_review - qualified
    unit_cost = known_total / len(qualified) if fully_priced and qualified and not awaiting else None
    return {
        "origin": origin,
        "phase": phase,
        "arm": arm,
        "exposure": exposure,
        "attempts": len(runs),
        "distinct_tasks": enrolled,
        "denominator": "observed tasks only",
        "review_pass_fraction_of_observed_tasks": len(qualified) / enrolled,
        "qualified_tasks": len(qualified),
        "tasks_awaiting_qualification": len(awaiting),
        "attempt_statuses": dict(states),
        "review_verdicts": dict(verdicts),
        "minutes_by_category": {key: str(minutes[key]) if key in minutes else None for key in LABOR_CATEGORIES},
        "recorded_cash_usd": str(cash) if cash_recorded else None,
        "priced_labor_usd": str(labor_cost) if has_labor and labor_cost is not None else None,
        "known_cost_usd": str(known_total) if cash_recorded or (has_labor and labor_cost is not None) else None,
        "estimates_usd": str(sum(estimated)) if estimated else None,
        "full_cost_missing_reason": None if fully_priced else "unconfirmed categories, prices or open attempts",
        "missing_categories_by_attempt": dict(sorted(missing_categories.items())),
        "unpriced_cash_entries": unpriced_entries,
        "unpriced_labor": unpriced_labor,
        "full_cost_usd": str(known_total) if fully_priced else None,
        "full_cost_per_qualified_task_usd": str(unit_cost) if unit_cost is not None else None,
    }
