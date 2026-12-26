"""Verify the public observations of private runs. No private code is invoked."""

import argparse
import json
from pathlib import Path

from verdict import errors

DATA = Path(__file__).parent / "evidence"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def load(name):
    with (DATA / (name + ".json")).open(encoding="ascii") as file:
        return json.load(file)


def canonical(word):
    # A new letter names a new approval in order of first appearance.
    if not isinstance(word, str) or len(word) != 8:
        return False
    return "".join(dict.fromkeys(word)) == "ABCDEFGH"[:len(set(word))]


def partitions(n):
    """Count partitions by splitting off the block containing item one."""
    from math import comb

    counts = [1]
    for size in range(1, n + 1):
        counts.append(sum(comb(size - 1, k) * counts[k] for k in range(size)))
    return counts[n]


def check_case(case):
    for row in case["rows"]:
        require(isinstance(row, list) and len(row) == 2, "Malformed receiver row")
        require(isinstance(row[0], str) and type(row[1]) is int, "Invalid fields")
    # The worker exits after committing the first call, before any later call.
    require(
        case["calls"] and case["rows"] and case["rows"][0][0] == case["calls"][0],
        "First commit must match the first call",
    )
    require(all(type(i) is int for i in case["receipts"].values()), "Invalid receipt")
    require(all(n == 1200 for _, n in case["rows"]), "Wrong charge amount")
    require(set(case["receipts"]) == set(case["calls"]), "Wrong receipt set")
    return errors(case)


def check_grid(records):
    seen = set()
    approvals = calls = commits = extra = missing = wrong = 0
    for case in records:
        word = case["calls"]
        require(canonical(word), "Not a canonical eight-call input")
        require(word not in seen, "Repeated approval pattern")
        seen.add(word)
        x, m, w = check_case(case)
        extra += x
        missing += m
        wrong += w
        calls += len(word)
        approvals += len(set(word))
        commits += len(case["rows"])
    require(len(seen) == partitions(8), "Missing approval pattern")
    require((extra, missing, wrong) == (0, 0, 0), f"Errors: {extra}, {missing}, {wrong}")
    return len(seen), calls, approvals, commits, extra, missing, wrong


def check_pairs(pairs):
    require([c["calls"] for c in pairs] == ["AA", "AB", "ABA"], "Restart controls")
    for case in pairs:
        require(check_case(case) == (0, 0, 0), "Restart mismatch")
        require(case["blind"] == [[label, 1200] for label in case["calls"]], "Baseline")


def check_limits(pending, covered):
    require(pending == [
        dict(first_loss="before", rows=[], status="unknown"),
        dict(first_loss="after", rows=[["A", 1200]], status="unknown"),
    ], "Ambiguous delivery")
    require(covered == [
        dict(first_loss=loss, rows=[["A", 1200]], status="applied")
        for loss in ("request", "reply")
    ], "Protected delivery")


def money(rows):
    return "$" + str(sum(n for _, n in rows) // 100)


def show_pairs(pairs):
    check_pairs(pairs)
    print("OneSend / private run / mock checkout\n")
    print("Worker exits after the first commit.")
    print("Restart. Every write reply is lost.\n")
    print(f"{'calls':<14}{'blind retry':>14}{'OneSend':>13}")
    for case in pairs:
        events = " ".join(case["calls"])
        print(f"{events:<14}{money(case['blind']):>14}{money(case['rows']):>13}")
    print("\nA A   retry the same purchase")
    print("A B   approve a second purchase")


def summary():
    check_pairs(load("restart"))
    check_limits(load("unknown"), load("covered"))
    total, calls, approvals, rows, extra, missing, wrong = check_grid(load("sweep"))
    print("OneSend / recorded SQLite results\n")
    print("8 calls per run. One worker crash per run.\n")
    for label, n in [
        ("approval patterns passed", total),
        ("calls", calls),
        ("approved purchases", approvals),
        ("committed charges", rows),
        ("extra charges", extra),
        ("missing charges", missing),
        ("wrong receipts", wrong),
    ]:
        print(f"{label:<27}{n:>12,}")
    state = load("unknown")[0]["status"]
    print(f"\nNo receipt + no safe retry   -> {state}")


def counterexample():
    """Deliberately corrupt a copy. Both versions have the same total."""
    pairs = load("restart")
    check_pairs(pairs)
    original = pairs[1]
    changed = dict(original, rows=[["A", 1200], ["A", 1200]])
    print("Counterexample / synthetic edit / two approvals\n")
    print("stored     total    extra    missing    verdict")
    for case in (original, changed):
        labels = " ".join(label for label, _ in case["rows"])
        extra, missing, wrong = check_case(case)
        verdict = "FAIL" if extra or missing or wrong else "PASS"
        print(f"{labels:<10}{money(case['rows']):>6}{extra:>9}{missing:>11}{verdict:>11}")
    require(errors(changed) == (1, 1, 1), "Corrupted record escaped detection")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--pair", action="store_true", help="display recorded restart cases")
    modes.add_argument("--same-total", action="store_true", help="run a negative control")
    args = parser.parse_args()
    if args.pair:
        show_pairs(load("restart"))
    elif args.same_total:
        counterexample()
    else:
        summary()
