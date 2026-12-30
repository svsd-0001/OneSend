# Checkout replay

**Two charges. One approval or two?**

Both requests time out. SQLite records two $12 charges. Change just the number of approvals.

[![Retrying one approval records one extra charge. Buying twice records none. Both totals are 24 dollars.](assets/checkout-control.svg)](demo.py)

[Run offline](#run-offline) · [Mock store](store.py) · [Tests](test_demo.py) · [CI](https://github.com/svsd-0001/checkout-replay/actions/workflows/test.yml)

## One different input

```sh
python3 demo.py --control
```

The request body is always `{"cents":1200}`. Two sends can mean one purchase retried or two separate purchases. The bytes, timeouts and rows match in both runs. The approval history decides which charge is extra.

## Where the answer stays unknown

Lose a request before the insert. Lose a reply after the commit. The caller sees the same exception.

| First loss | Second loss | Timeouts | Committed rows |
| --- | --- | ---: | ---: |
| request | request | 2 | 0 |
| request | reply | 2 | 1 |
| reply | request | 2 | 1 |
| reply | reply | 2 | 2 |

[The demo](demo.py) closes the writer and opens a new read-only connection to count committed rows. The no-loss control stops at one successful call.

## A test the total cannot pass

Give A and B one approval each. Keep both amounts. Change B to A on a copy of the log. The total stays the same. A has an extra charge. B has none.

```sh
python3 check.py --same-total
```

The modified copy must print `FAIL`. The command succeeds when the checker catches it.

### What if the receipts also match?

Reverse the two charges and renumber both receipts. The total still matches. If A committed before B could start, a log starting with B is impossible. [Regression tests](test_evidence.py)

## Eight calls

One letter per approval. `AA` retries A. `AB` buys twice. `ABA` retries A after B. Renaming A and B does not change the pattern.

[Pattern generator](check.py) · [Test contract](evidence/README.md#scope-of-the-counts) · [Scoring](verdict.py)

## Run offline

Python 3.10+ and SQLite. No accounts, payment service or API keys.

```sh
python3 demo.py           # four loss combinations
python3 demo.py --trace   # read back both commits
python3 demo.py --control # separate a retry from a new purchase
python3 demo.py --json    # six synthetic cases
python3 check.py          # verify the bundled records
python3 -m unittest -v
```

The demo runs the mock store. The checker reads saved records. Its counts describe those fixtures only.

[Request a checkout review](https://github.com/svsd-0001/checkout-replay/issues/new?title=Checkout%20review&body=Public%20issue.%20Synthetic%20examples%20only.%20No%20credentials%2C%20customer%20data%20or%20production%20logs.%0A%0AExpected%20result%0A%0AObserved%20result%0A%0AMinimal%20example%0A) · Public issue. Synthetic examples only.
