"""OneSend. A local counterexample using a deliberately naive mock store."""

import argparse
import json
import sqlite3
from contextlib import closing
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from store import charge

BODY = b'{"cents":1200}'
READ = "SELECT rowid, cents FROM charges ORDER BY rowid"
LOSSES = ("request", "reply")


def run(plan):
    """Each inner tuple is a separate approval. Its entries are attempts."""
    calls = []
    with TemporaryDirectory() as work:
        path = Path(work) / "mock.db"
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE charges (cents INTEGER NOT NULL)")
            for attempts in plan:
                for lost in attempts:
                    if lost not in (*LOSSES, "none"):
                        raise ValueError(f"Unknown loss point: {lost}")
                    try:
                        result = charge(db, BODY, lost)
                    except TimeoutError as error:
                        result = type(error).__name__
                    calls.append((BODY.decode("ascii"), result))
                    if result == "OK":
                        break

        # A fresh reader only sees rows that survived closing the writer.
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as reader:
            rows = reader.execute(READ).fetchall()

    return {"plan": plan, "calls": calls, "rows": rows}


def experiment():
    cases = [run((pair,)) for pair in product(LOSSES, repeat=2)]
    cases.append(run((("reply",), ("reply",))))
    cases.append(run((("none",),)))
    return cases


def verify(cases):
    """Check observations, independent of how Python optimizes assertions."""
    expected = [[], [(1, 1200)], [(1, 1200)], [(1, 1200), (2, 1200)]]
    expected.extend([expected[-1], [(1, 1200)]])
    if [case["rows"] for case in cases] != expected:
        raise RuntimeError("Unexpected rows in the reopened ledger")
    if [len(case["plan"]) for case in cases] != [1, 1, 1, 1, 2, 1]:
        raise RuntimeError("Unexpected approval counts")
    for case in cases[:-1]:
        if case["calls"] != [(BODY.decode("ascii"), "TimeoutError")] * 2:
            raise RuntimeError("Client traces diverged")
    if cases[-1]["calls"] != [(BODY.decode("ascii"), "OK")]:
        raise RuntimeError("The no-loss control failed")


def trace(case):
    print("OneSend / mock checkout / SQLite")
    price = json.loads(BODY)["cents"]
    print(f"\nApproved      {len(case['plan'])} x USD {price / 100:.2f}\n")
    for name, (body, result) in zip(("send", "retry"), case["calls"]):
        print(f"{name:<14}{body:<20}{result}")
    print(f"\n{READ}")
    for receipt, cents in case["rows"]:
        print(f"{receipt:<8}{cents}")
    total = sum(cents for _, cents in case["rows"])
    print(f"\nRecorded      USD {total / 100:.2f}")


def matrix(cases):
    print("OneSend / one approval / one retry\n")
    print("lost #1     lost #2     timeouts    charges")
    for case in cases[:4]:
        first, second = case["plan"][0]
        errors = sum(status == "TimeoutError" for _, status in case["calls"])
        print(f"{first:<12}{second:<12}{errors:>8}{len(case['rows']):>11}")
    print("\nrequest     lost before INSERT")
    print("reply       lost after COMMIT")
    print("\nControl     two approvals, two lost replies")
    separate = cases[4]
    count = len(separate["rows"])
    print(f"            {count} charges, {count - len(separate['plan'])} duplicates")


def control(retried, separate):
    print("OneSend / both replies lost\n")
    print(f"{'':17}{'retry':>10}{'buy again':>15}")
    for label, fn in [
        ("approvals", lambda c: len(c["plan"])),
        ("calls", lambda c: len(c["calls"])),
        ("timeouts", lambda c: sum(r == "TimeoutError" for _, r in c["calls"])),
        ("charges", lambda c: len(c["rows"])),
        ("extra charges", lambda c: len(c["rows"]) - len(c["plan"])),
    ]:
        print(f"{label:<17}{fn(retried):>10}{fn(separate):>15}")
    print("\nSame request bytes. Same ledger rows.")
    print("Only the first case has a duplicate.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--trace", action="store_true", help="show the double commit")
    modes.add_argument("--control", action="store_true", help="compare two approvals")
    modes.add_argument("--json", action="store_true", help="print all six observations")
    args = parser.parse_args()
    cases = experiment()
    verify(cases)
    if args.json:
        print(json.dumps(cases, indent=2))
    elif args.trace:
        trace(cases[3])
    elif args.control:
        control(cases[3], cases[4])
    else:
        matrix(cases)


if __name__ == "__main__":
    main()
