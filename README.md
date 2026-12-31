<a id="constructor-lab-an-evidence-ledger-for-ai-assisted-delivery"></a>

# Constructor Lab

**Constructor Lab compares the quality and cost of two ways to complete the same tasks.** You run the tasks with your own tools. Lab records every attempt, matches the reviewer’s decision to the right version and calculates what each accepted result cost, including failed attempts. It runs offline in Python.

We used it to check whether [Video Skill Studio](https://video.morain.xin/) stopped recommending batch production for single videos, and whether [Codex Doctor](https://github.com/lilinping/codex-latency-doctor) could cut repeated input without losing correct answers. [See the results](#what-changed-in-two-projects).

[简体中文](README.zh-CN.md) · [Run a lesson example](example.py) · [Compare two projects](cross_project.py) · [Python ledger](lab/store.py) · [CLI](lab/__main__.py) · [MIT license](LICENSE)

| What you need to know | How Lab helps |
| --- | --- |
| Which workflow delivered better work? | Give both workflows the same tasks. Have an independent reviewer check each version against the same rules, then compare the share of tasks that passed. |
| Are the savings real after retries? | Include failed attempts, rework and review in the cost of each accepted result. Missing costs stay unknown. |
| Did a task pass twice or did someone resend the same review? | Count an accepted task once. Flag conflicting reviews for a decision. |

## What changed in two projects?

**Video Skill Studio.** In a local test of the [studio’s intake workflow](https://github.com/lilinping/auto-video-website), a brief asking for a single coffee ad explicitly ruled out batch work. The system still suggested the batch service. We used Lab to compare the same seven briefs before and after a reviewer added a rule for negation. The wrong service was suggested for **2/6 single-video briefs before the fix and 0/6 after**. The one batch request went to the right service both times. This measured routing on those seven inputs. Sales and model quality were outside the test.

**Codex Doctor.** Should a developer resend a whole brief if only the number of records to check changes? We used Lab to score [Doctor’s Dec 30 comparison](https://github.com/lilinping/codex-latency-doctor/blob/main/GUIDE.md#measurements). Each delivery included an initial request to check six records and a follow-up narrowing the scope to five. Across 16 turns, both methods passed **4/4 deliveries**. Each cell below is the mean for two accepted deliveries, counting both turns.

| Uncached input tokens per accepted delivery | Resend the brief | Send just the change | Reduction |
| --- | ---: | ---: | ---: |
| First batch | 3,981.5 | 3,755 | 5.69% |
| Repeat | 3,935 | 3,700 | 5.97% |

With the original rules still in context, sending just the change used less uncached input. It was faster in two of four pairs and slower in the other two. Charges were unavailable. If the rules are missing, send the full brief.

## When does a lesson count?

In one classroom handoff, the teacher and student views matched on all 18 fields. That answered “Did both sides receive the same material?” To test “Did the learner understand it?” we replayed the anonymized result with that goal in the ledger. There was no independent evidence of learning, so **one task stayed open for review**. Counting a finished run as a pass would have credited it too soon.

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

Use the same acceptance criteria for both workflows. Add up the cost of **all attempts**, including failed work, retries, supervision, review and maintenance. Divide by the number of **distinct tasks accepted**. Two passing edits of one lesson still count as one delivery.

Record model and tool charges separately from estimates. Supply a labor rate for recorded time. If a cost category or price is missing, a run is pending, no task has passed or a pending review could change the accepted count, `full_cost_per_qualified_task_usd` stays `null`.

Suppose two lessons cost $6 in total. One passed and one is awaiting review. If both pass, each accepted lesson costs $3. If only one passes, it costs $6. Until the reviewer decides, the second lesson appears in `tasks_awaiting_qualification` and the unit cost stays unknown.

## Apply it to another project

1. Define the goal and ordered criteria with [`Store.add_task`](lab/store.py). Give each attempt its own `start_run` and `finish_run` record. Preserve the exact artifact version and the failed attempts.
2. Record effort with `log_cost`. Ask a separate reviewer to check each rule in order with `review`. The ledger stores the named reviewer and basis for the decision. Identity verification remains the team's responsibility.
3. Read `summary` for attempts, accepted tasks and missing costs. Its pass rate covers only tasks with a recorded run. Keep the original assignment list so you can also report tasks that never ran. Compare workflows only after applying the same review rules.

### What the artifact proves

`store.artifact_coverage(run_id)` checks the rules for that attempted version. A clip might decode while its motion remains unreviewed. The states are then `verified` and `unknown`. A versioned artifact observation can look like this.

```python
{"schema": "artifact-check/v1", "observation": "20 frames decoded", "frames": 20}
```

A receipt showing that the file arrived says nothing about motion. Evidence must match the version and the exact rule. Missing, pending, malformed, conflicting or unversioned evidence leaves that rule unknown. Receipts retain the original measurements. Database read errors are raised explicitly. Even when `all_verified=True`, an independent reviewer must still mark each criterion true or false.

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

Can a less expensive model get close to a stronger model’s work if you change how it tackles the task? This question motivated Constructor Lab. Here is how to test it on video lessons.

1. **Fix the comparison before editing.** Choose the same lessons, footage, tools, budget and retry limit for each workflow. Agree on the quality gap you would accept. Require playback to the end, accurate captions and at least five seconds to answer.
2. **Change one thing.** Run the usual workflow with both models. Give the ordinary model a separate run on the same tasks with a checklist, a timing check and a chance to revise within the same budget.
3. **Review the cuts blind.** Hide the model and workflow from reviewers. For each workflow, count each accepted lesson once and divide by all assigned lessons. Report failures, unstarted tasks and pending reviews separately. Compare each ordinary-model pass rate with the stronger model’s rate, then compare full cost per accepted lesson.

The examples use scripted reviews. A model comparison and real-world cost measurements are still pending.

## Citation

Use [CITATION.cff](CITATION.cff) and include the tag or `git rev-parse HEAD`. When reporting a comparison, give the criteria, attempts, qualified count and cost coverage. Link the [example](cross_project.py) at the revision you ran.
