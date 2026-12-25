# Constructor Lab: an evidence ledger for AI-assisted delivery

[简体中文](README.zh-CN.md)


**Did the result pass, and what did it cost to get there?** Record goals, versions, attempts and review decisions in a local ledger. Teams can keep their own tools and compare results only when the acceptance standard is the same. A completed build is not necessarily an accepted delivery.

| Question | What the ledger can show |
| --- | --- |
| Did the same request count twice? | A duplicate receipt does not become a new attempt; when two receipts conflict, hold the result for review. |
| Is the result good enough to ship? | Separate a completed attempt from a version that passed the declared criteria. |
| Was it cheaper? | Include failures, rework and review; missing costs or pending qualification block the comparison. |

## Try the ledger

Run the following commands at the repository root with Python 3.12. The examples use fictional projects and need no account.

```sh
python3.12 -BEsS cross_project.py
python3.12 -BEsS example.py
python3.12 -B -m unittest discover -s tests
```

The [two-project example](cross_project.py) accepts the software task on its second attempt. The game build still needs review. Three attempts yield one accepted task. Cost per accepted task stays unknown until comparable costs are available.

## Review a lesson

A learner needs at least five seconds to answer a question. Both cuts play to the end and display the right captions. In [the lesson example](example.py), cut A reveals the answer after three seconds and cut B after six. A second copy of B’s review arrives later.

| What arrived | What the ledger should count |
| --- | --- |
| Cut A | One attempt that failed the timing check |
| Cut B | A second attempt and the first accepted result |
| The same review of B again | No additional attempt or accepted result |

Passing the timing check establishes that the learner had time to respond. A learning outcome would require a separate assessment.

## Apply it to another project

1. Pick one target, define its acceptance criteria and identify the exact artifact version. Start with the [local implementation](lab) and [command entry point](lab/__main__.py).
2. Retain the failed attempts. Check [receipt replay](lab/receipt_replay.py) and its [tests](tests/test_receipt_replay.py) for duplicates and conflicting outcomes.
3. Use `store.artifact_coverage(run_id)` to read evidence against the declared criteria. A decoded file can still have unreviewed motion. An independent review determines acceptance.
4. Include rework and review when comparing costs. Keep cost unknown if inputs or equivalent criteria are missing.

The offline core and synthetic tests are runnable. They do not establish productivity gains on live projects. The [bilingual guide](README.zh-CN.md) includes the replay commands and evidence example.

## Citation

Use [CITATION.cff](CITATION.cff) or GitHub’s **Cite this repository**. Include the release tag or the commit printed by `git rev-parse HEAD`. Link the specific [replay example](cross_project.py) at that revision when discussing its results.
