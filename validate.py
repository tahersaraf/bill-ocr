import math
import sys

from models import Bill


def check(bill: Bill) -> list[str]:
    """Return a list of problems. An empty list means all checks passed."""
    problems = []

    # Check 1: on every line, quantity x rate should equal the amount
    for i, item in enumerate(bill.items, start=1):
        if item.rate is None:
            continue  # no rate on this bill, so we can't check quantity x rate
        expected = item.quantity * item.rate
        if not math.isclose(item.amount, expected, abs_tol=0.01):
            problems.append(
                f"Line {i} ({item.name}): {item.quantity} x {item.rate} "
                f"= {expected}, but the amount says {item.amount}"
            )

    # Check 2: the line amounts should add up to the total
    if bill.total is not None:
        items_sum = sum(item.amount for item in bill.items)
        if not math.isclose(items_sum, bill.total, abs_tol=0.01):
            problems.append(
                f"Line amounts add up to {items_sum}, but the total says {bill.total}"
            )

    return problems


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        bill = Bill.model_validate_json(f.read())

    problems = check(bill)
    if problems:
        print("NEEDS REVIEW:")
        for p in problems:
            print(" -", p)
    else:
        print("OK: all checks passed")