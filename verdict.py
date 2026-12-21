from collections import Counter


def errors(case):
    rows = case["rows"]
    want = Counter(set(case["calls"]))
    paid = Counter(a for a, _ in rows)
    ids = case["receipts"]
    extra = (paid - want).total()
    missing = (want - paid).total()
    wrong = sum(ids.get(a) != i for i, (a, _)
                in enumerate(rows, 1))
    return extra, missing, wrong
