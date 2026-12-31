<a id="constructor-lab-an-evidence-ledger-for-ai-assisted-delivery"></a>

# Constructor Lab

**We built Constructor Lab to find out whether a smaller model can approach a stronger model’s results on similar tasks with better planning, tools and review.** A cheaper call can mean more rework. Developers need to compare the full cost of delivering work to the same standard.

**Today, this offline Python tool compares pass rates and cost per accepted result.** Run both methods on the same tasks with your own tools. Lab matches reviews to the exact versions tested and counts failed attempts and retries. Incomplete costs stay unknown.

[简体中文](README.zh-CN.md) · [Compare two projects](cross_project.py) · [Python ledger](lab/store.py) · [CLI](lab/__main__.py) · [MIT license](LICENSE) · [See the results](#what-changed-in-two-projects)

## What changed in two projects?

| Project | What Lab compared | Result on the same tasks |
| --- | --- | --- |
| [Video Skill Studio](https://video.morain.xin/) | Could the [intake workflow](https://github.com/lilinping/auto-video-website) recognize a request to avoid batch work? | In a local replay of seven briefs, a rule change cut single-film mistakes from **2/6 to 0/6**. Both versions classified the batch request correctly. |
| [Codex Doctor](https://github.com/lilinping/codex-latency-doctor) | [Dec 30 comparison](https://github.com/lilinping/codex-latency-doctor/blob/main/GUIDE.md#measurements) of a full brief versus an update. | Over 16 turns, each method passed **4/4** deliveries. Sending only the change cut uncached input by **5.69%** and **5.97%** in two batches. |

These comparisons tested a classification rule and an input strategy. Measuring whether a smaller model closes the quality gap or lowers actual charges requires a separate head-to-head study.

| What you need to know | How Lab helps |
| --- | --- |
| Which workflow delivered better work? | Give both workflows the same tasks. Have an independent reviewer check each version against the same rules, then compare the share of tasks that passed. |
| Are the savings real after retries? | Include failed attempts, rework and review in the cost of each accepted result. Missing costs stay unknown. |
| Did a task pass twice or did someone resend the same review? | Count an accepted task once. Flag conflicting reviews for a decision. |

### How the Codex Doctor comparison was measured

Each cell below averages two accepted deliveries, including the request to check six records and the follow-up narrowing the scope to five.

| Uncached input tokens per accepted delivery | Resend the brief | Send just the change | Reduction |
| --- | ---: | ---: | ---: |
| First batch | 3,981.5 | 3,755 | 5.69% |
| Repeat | 3,935 | 3,700 | 5.97% |

With the original rules still in context, sending just the change used less uncached input. It was faster in two of four pairs and slower in the other two. Charges were unavailable. If the rules are missing, send the full brief.

## Try the ledger

Run the [cross-project check](cross_project.py) from the repository root with Python 3.9 or later. It uses only the standard library.

```sh
python3 -BEsS cross_project.py
```

The included test data checks the calculation. The last line should contain `3 attempts, 1 qualified task, cost per qualified task: unknown`.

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

Fix the tasks, tools, budget, retry limit and acceptable quality gap up front. Run both models with the usual method, then give the smaller model a second run with the improved method. Hide the method and model from reviewers. Compare pass rates over all assigned tasks and cost per accepted result. Report failures, unstarted tasks and pending reviews separately.

## Citation

Use [CITATION.cff](CITATION.cff) and include the tag or `git rev-parse HEAD`. When reporting a comparison, give the criteria, attempts, qualified count and cost coverage. Link the [example](cross_project.py) at the revision you ran.
