<a id="constructor-lab-an-evidence-ledger-for-ai-assisted-delivery"></a>

# Constructor Lab

**Constructor Lab aims to narrow the quality gap between weaker and stronger models on the same project by helping the weaker model follow project rules, miss fewer steps and avoid repeating mistakes.** The research version turns the team’s existing methods, tools and past fixes into a plan that tells the model which constraints matter, when to use each tool and what to recheck after a fix.

**The public version shows how many more tasks in the same batch passed after a change in method and whether the change paid off once rework and review were included.** Developers and independent reviewers can compare the number of accepted tasks and the cost per accepted result in an offline Python ledger. Incomplete costs stay unknown.

In a local replay of seven briefs, [Video Skill Studio](https://video.morain.xin/) misclassified **2/6** single-film requests as batch jobs before a rule change and **0/6** after. Both versions recognized the batch request. [Codex Doctor](https://github.com/lilinping/codex-latency-doctor) compared resending the full brief with sending only the change. Each method passed review on **4/4** tasks. With the rules still in context, sending only the change cut uncached input per accepted delivery (initial turn plus follow-up) by **5.69%** and **5.97%** in two batches. Actual charges were unknown. Neither test shows that a weaker model matched a stronger one.

[简体中文](README.zh-CN.md) · [Compare two projects](cross_project.py) · [Python ledger](lab/store.py) · [CLI](lab/__main__.py) · [MIT license](LICENSE) · [See the results](#what-changed-in-two-projects)

## What the constructor gives the model

The research version uses project context supplied by the developer to support four steps.

- **Break down the task.** List inputs, constraints and deliverables. Identify the evidence needed for each acceptance criterion.
- **Choose tools and methods.** Match and combine methods by capability, identify the tools the executor needs and fall back to a fixed workflow when nothing fits.
- **Locate mistakes.** Match failed checks to the exact output version so the next attempt can target the failed step and repeat the relevant checks.
- **Reuse what worked.** Track which methods were recommended and which were used. Keep versions and failure cases so teams can test a method on fresh tasks or revert it.

### What you can use today

Only the research version builds plans, selects methods and tracks whether the executor followed the recommendation. People run the project tools and approve method changes.

## What changed in two projects?

| Project | Decision | Observed result |
| --- | --- | --- |
| [Video Skill Studio](https://video.morain.xin/) | Could the [intake workflow](https://github.com/lilinping/auto-video-website) recognize a request to avoid batch work? | In a local replay of seven briefs, a rule change cut single-film mistakes from **2/6 to 0/6**. Both versions classified the batch request correctly. |
| [Codex Doctor](https://github.com/lilinping/codex-latency-doctor) | [Dec 30 comparison](https://github.com/lilinping/codex-latency-doctor/blob/main/GUIDE.md#measurements) of a full brief versus an update. | Over 16 turns, each method passed **4/4** deliveries. Sending only the change cut uncached input by **5.69%** and **5.97%** in two batches. |

The Studio replay does not establish that a model used the proposed method or that the live site changed.

### How the Codex Doctor comparison was measured

Each cell below averages two accepted deliveries, including the request to check six records and the follow-up narrowing the scope to five.

| Uncached input tokens per accepted delivery | Resend the brief | Send just the change | Reduction |
| --- | ---: | ---: | ---: |
| First batch | 3,981.5 | 3,755 | 5.69% |
| Repeat | 3,935 | 3,700 | 5.97% |

With the original rules still in context, sending just the change used less uncached input. It was faster in two of four pairs and slower in the other two. Charges were unavailable. If the rules are missing, send the full brief.

## Try the ledger

| What you need to know | How Lab helps |
| --- | --- |
| Which workflow delivered better work? | Give both workflows the same tasks. Have an independent reviewer check each version against the same rules, then compare the share of tasks that passed. |
| Are the savings real after retries? | Include failed attempts, rework and review in the cost of each accepted result. Missing costs stay unknown. |
| Did a task pass twice or did someone resend the same review? | Count an accepted task once. Flag conflicting reviews for a decision. |

Run the [cross-project check](cross_project.py) from the repository root with Python 3.9 or later. It uses only the standard library.

```sh
python3 -BEsS cross_project.py
```

The example uses fictional records. A software fix passes on the second attempt. A game build finishes but still awaits review. The last line should contain `3 attempts, 1 qualified task, cost per qualified task: unknown`.

## Apply it to another project

1. Define the goal and ordered criteria with [`Store.add_task`](lab/store.py). Give each attempt its own `start_run` and `finish_run` record. Preserve the exact artifact version and the failed attempts.
2. Record effort with `log_cost`. Ask a separate reviewer to check each rule in order with `review`. The ledger stores the named reviewer and basis for the decision. Identity verification remains the team's responsibility.
3. Read `summary` for attempts, accepted tasks and missing costs. Its pass rate covers only tasks with a recorded run. Keep the original assignment list so you can also report tasks that never ran. Compare workflows only after applying the same review rules.

### When is a cost comparison valid?

Add up all attempts, including failures, retries, supervision, review and maintenance. Divide by the number of distinct accepted tasks. Several passing versions of one task count once.

Record model and tool charges separately from estimates. Supply a labor rate for recorded time. If a cost category or price is missing, a run is pending, no task has passed or a pending review could change the accepted count, `full_cost_per_qualified_task_usd` stays `null`.

### Verify the evidence

Use `store.artifact_coverage(run_id)` to check each requirement against the version reviewed. Missing, conflicting or mismatched evidence remains unresolved. An independent reviewer makes the final decision. See the [acceptance tests](tests/test_ledger.py), [retry handling](lab/receipt_replay.py), [transaction code](lab/longitudinal.py) and [duplicate and conflict tests](tests/test_receipt_replay.py).

## A question for a controlled study

The primary comparison is the same model on the same tasks with and without the method. The stronger model provides a reference point.

1. Freeze a fresh set of requests from one project, the starting version, acceptance rules, tools, budget, retry limit and acceptable quality gap. Start each run from a clean copy.
2. Give the same model each task twice in separate sessions. Use its usual approach in one and add the method in the other. Save first attempts, revisions and evidence of actual method use. Run a stronger model on the same tasks with its usual approach as a reference.
3. Hide the model and method from independent reviewers. Count tasks that changed from fail to pass **and** those that went the other way. Divide accepted tasks by all assigned tasks in each group. Show failures, budget stops, unstarted tasks and pending reviews separately.
4. Compare the quality gap to the reference before and after adding the method, alongside full cost per accepted result. To test a revised method library, keep the planner fixed and use another set of unseen tasks.

We do not yet have paired results with verified method use, equal budgets and independent acceptance that establish a smaller gap or lower actual charges.

## Citation

Use [CITATION.cff](CITATION.cff) and include the tag or `git rev-parse HEAD`. When reporting a comparison, give the criteria, attempts, qualified count and cost coverage. Link the [example](cross_project.py) at the revision you ran.
