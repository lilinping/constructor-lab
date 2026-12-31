<a id="constructor-lab-an-evidence-ledger-for-ai-assisted-delivery"></a>

# Constructor Lab

**Constructor Lab compares AI workflows by the quality and cost of the work they deliver.** Can a less expensive model match a stronger one with better instructions, tools and feedback? The lab gives you a way to test that question on the same tasks.

[简体中文](README.zh-CN.md) · [Run a lesson example](example.py) · [Compare two projects](cross_project.py) · [Python ledger](lab/store.py) · [CLI](lab/__main__.py) · [MIT license](LICENSE)

| What you need to know | How Lab helps |
| --- | --- |
| Did the new method improve quality? | Record each attempt and independent review against the same acceptance criteria. Compare how many tasks passed. |
| Are the savings real after retries? | Include failed attempts, rework and review in the cost of each accepted result. Missing costs stay unknown. |
| Did a task pass twice or did someone resend the same review? | Count an accepted task once. Flag conflicting reviews for a decision. |

The included examples use fictional records. A controlled comparison between models is still open.

## When does a lesson count?

In one real classroom handoff, the teacher and student views agreed on all 18 fields. That confirmed the handoff. There was no independent evidence of learning. Replaying the anonymized result with learning as the goal left **one task awaiting review**. Counting a completed run as a pass would have credited it too soon.

[See the lesson demo and output](#review-a-lesson) · [Open the scoring code](example.py#L22-L39)

The demo uses fictional receipts for two edits of one lesson. Both columns use the same five-second rule.

| What arrives | Count every passing receipt | Count accepted lessons with Lab |
| --- | ---: | ---: |
| The same passing review arrives twice | 2 | 1 |
| The second review contradicts the first | 1 | 0 (on hold) |

This catches one duplicate in the first case and prevents one premature pass in the second. Neither comparison measures student progress or model performance.

## Review a lesson

Save [example.py](example.py) and run it with Python 3.9 or later. It needs only the standard library and uses fictional review data.

```sh
python3 -IBS example.py
python3 -IBS example.py --conflict
```

The first command prints the result below. The lesson must play to the end, show the correct captions and leave **at least five seconds** for an answer. The full question appears at second 8. Edit A reveals the answer at second 11 and B at second 14. Both meet the first two checks.

```text
A: 3s | 2/3
B: 6s | 3/3
回执 / receipts: 3
尝试 / attempts: 2
合格交付 / accepted lessons: 1
```

The second command changes only the last receipt. It places B’s answer at second 10 instead of second 14. Look for `B: 待核 / HOLD` and `accepted lessons: 0`. The attempt count stays at two. The example scores supplied observations. It cannot inspect a video or measure learning.

## Try the ledger

From the complete repository, run these commands at the root. The first two use an in-memory ledger. No account or network connection is needed.

```sh
python3 -BEsS cross_project.py
python3 -BEsS -m lab lesson
python3 -BEsS -m unittest discover -s tests -p test_ledger.py -v
```

| Entry point | Input | What to look for |
| --- | --- | --- |
| [Two projects](cross_project.py) | A software fix and a game build | The fix passes on attempt two. The game still awaits review. Three attempts yield one qualified task |
| [Lesson command](lab/__main__.py) | The three lesson receipts | `reviews` shows A failing and B passing. `qualified_tasks` is 1 |
| [Ledger tests](tests/test_ledger.py) | Synthetic criteria, evidence and costs | Check the acceptance boundary and how incomplete records affect totals |

### When is a cost comparison valid?

Compare tasks held to the same criteria. Count failures, rework, review, supervision and maintenance. A task can qualify only once, even when more than one attempt passes. Missing cost data leaves `full_cost_per_qualified_task_usd` at `null`.

Suppose two lessons cost $6 in total. One passed and one is awaiting review. The second decision determines the denominator. If both pass, each qualified lesson costs $3. If only one passes, it costs $6. Until then, `tasks_awaiting_qualification` includes the second lesson and the unit cost stays unknown.

## Apply it to another project

1. Define the goal and ordered criteria with [`Store.add_task`](lab/store.py). Give each attempt its own `start_run` and `finish_run` record. Preserve the exact artifact version and the failed attempts.
2. Record effort with `log_cost`. Ask a separate reviewer to check each rule in order with `review`. The ledger stores the named reviewer and basis for the decision. Identity verification remains the team's responsibility.
3. Read `summary` for attempts, qualified tasks and missing cost categories. Decide whether the method is worth repeating only after comparable tasks have been reviewed.

### What the artifact proves

`store.artifact_coverage(run_id)` checks the rules for that attempted version. A clip might decode while its motion remains unreviewed. The states are then `verified` and `unknown`. A versioned artifact observation can look like this.

```python
{"schema": "artifact-check/v1", "observation": "20 frames decoded", "frames": 20}
```

Delivery receipts, other versions and similarly named rules cannot fill that gap. Missing, pending, malformed, conflicting or unversioned evidence leaves the affected rule unknown. The original measurements stay on their receipts. A database read failure raises an error. Even `all_verified=True` still requires an independent review using Boolean checks.

### Verify a retry

[Receipt replay](lab/receipt_replay.py) accepts synthetic events in a private scratch directory under `/tmp`. It requires POSIX directory locks and SQLite JSON functions. The [transaction code](lab/longitudinal.py) and [replay tests](tests/test_receipt_replay.py) cover repeated requests and conflicts.

<details>
<summary>Send the same snapshot twice from a POSIX shell</summary>

```sh
python3 -IBS - <<'PY'
import hashlib, json, subprocess, sys, tempfile

events = [
    {"id": 1, "kind": "CLAIM", "contract": 7},
    {"id": 2, "kind": "SUCCEEDED", "contract": 7, "claim": 1, "proof": 9},
    {"id": 3, "kind": "SUCCEEDED", "contract": 7, "claim": 1, "proof": 9}
]
data = json.dumps(events).encode()
with tempfile.TemporaryDirectory(prefix="lab-replay-", dir="/tmp") as scratch:
    cmd = [sys.executable, "-BEsS", "-m", "lab", "replay-receipts", "--synthetic",
           "--scratch", scratch, "--request-id", "1", "--sha256", hashlib.sha256(data).hexdigest()]
    first = json.loads(subprocess.check_output(cmd, input=data))
    again = json.loads(subprocess.check_output(cmd, input=data))
    assert first == again and first["poll"] == 1
    assert len(first["claims"]) == 1 and first["duplicate_events"] == [3]
    assert first["grants_execution"] is False
    print(first["poll"], first["duplicate_events"], first["grants_execution"])
PY
```

Expect `1 [3] False`. Event 3 repeats event 2. Reusing a request ID requires identical bytes. Conflicting outcomes are marked `held`. Acknowledgment grants no permission to execute and does not qualify a task. The temporary directory is removed on exit.

</details>

Run the complete suite on a supported system with `python3 -BEsS -m unittest discover -s tests -v`. Examples use scripted reviews and synthetic data. Live productivity and cost savings remain unmeasured.

## A question for a controlled study

**Can a better way of working help an ordinary model close the gap with a stronger model on the same task?** Give both models the same lesson footage, tools and budget. Allow learners at least five seconds to answer. First run both models with the usual workflow. Then ask the ordinary model to make a checklist, inspect its cut and revise it within the same budget. Have reviewers score every cut against the same rules without knowing its source. Compare the gap in pass rates across tasks before and after the change, along with the full cost per accepted delivery.

The examples use scripted reviews. A model comparison and real-world cost measurements are still pending.

## Citation

Use [CITATION.cff](CITATION.cff) and include the tag or `git rev-parse HEAD`. When reporting a comparison, give the criteria, attempts, qualified count and cost coverage. Link the [example](cross_project.py) at the revision you ran.
