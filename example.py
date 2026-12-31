"""A fictional lesson review. Run with Python 3.9+; no files or network needed."""

from typing import NamedTuple


class Review(NamedTuple):
    cut: str
    plays_to_end: bool
    captions_match: bool
    prompt_second: int
    answer_second: int


# One lesson, two edits. Each edit has one review in this example.
# 同一课的两个版本，每个版本应有一份复核结果。
A = Review("A", True, True, 8, 11)
B = Review("B", True, True, 8, 14)
INBOX = (A, B, B)
MIN_WAIT = 5


def evaluate(inbox):
    """Group by cut before scoring, so an unresolved conflict cannot pass."""
    by_cut = {}
    for review in inbox:
        by_cut.setdefault(review.cut, set()).add(review)

    scores = {}
    for cut, reports in sorted(by_cut.items()):
        if len(reports) != 1:
            scores[cut] = None  # Conflicting reports: hold for review / 矛盾待核
            continue

        (review,) = reports
        wait = review.answer_second - review.prompt_second
        checks = (review.plays_to_end, review.captions_match, wait >= MIN_WAIT)
        scores[cut] = (wait, sum(checks))
    return scores


def show(inbox):
    scores = evaluate(inbox)
    accepted = False
    for cut, score in scores.items():
        if score is None:
            print(f"{cut}: 待核 / HOLD")
            continue
        wait, passed = score
        accepted |= passed == 3
        print(f"{cut}: {wait}s | {passed}/3")
    print(f"回执 / receipts: {len(inbox)}")
    print(f"尝试 / attempts: {len(scores)}")
    print(f"合格交付 / accepted lessons: {int(accepted)}")


if __name__ == "__main__":
    from argparse import ArgumentParser

    cli = ArgumentParser(description="Compare fictional reviews of the same lesson.")
    cli.add_argument("--conflict", action="store_true", help="Make the two reports for B disagree.")
    args = cli.parse_args()
    show((A, B, B._replace(answer_second=10)) if args.conflict else INBOX)
