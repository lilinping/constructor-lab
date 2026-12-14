"""Two fictional project workflows using the same offline ledger. No input or network."""

from lab.store import Store


def record(store, task, outcome, checks=None):
    run = store.start_run(task)
    store.finish_run(run, status="completed", result={"synthetic_result": outcome})
    if checks is not None:
        store.review(
            run, verdict="pass" if all(checks) else "fail",
            checks=checks, note=outcome, reviewer="scripted-example",
        )
    saved = store.run(run)
    review = saved["review"]
    return review["verdict"] if review else "unreviewed"


def main():
    with Store() as store:
        software = store.add_task(
            "software", "Resume practice", "Pick up in a fresh session",
            ["correct next exercise", "no duplicate write"],
        )
        game = store.add_task(
            "game", "Predict the water path", "Observe an effect of changing the gate",
            ["make a prediction before release", "see where the leaf lands"],
        )
        first = record(store, software, "guest progress resumed at the wrong question", [False, True])
        second = record(store, software, "extra attempt preserves the correct question", [True, True])
        third = record(store, game, "playable build exists, no review has been submitted")
        (totals,) = store.summary()
        assert (first, second, third) == ("fail", "pass", "unreviewed")
        assert totals["attempts"] == 3 and totals["qualified_tasks"] == 1
        assert totals["full_cost_per_qualified_task_usd"] is None
        print("software: fail -> pass (2 attempts / 1 qualified)")
        print("game: completed -> unreviewed (1 attempt / 0 qualified)")
        print("combined: 3 attempts, 1 qualified task, cost per qualified task: unknown")


if __name__ == "__main__":
    main()
