# OneSend

**`idempotency`** · **`payments`** · **`retry`** · **`checkout`**

**The store commits $12. The worker dies before the reply.**
After restart, the caller submits `{"cents":1200}` again. Should the total be $12 or $24?

[![Store totals for A, B and a late retry of A. A blind retry reaches $36. OneSend stays at $24.](restart.svg?v=f0442e)](assets/OneSend-Restart.mp4)

Reproductions. Failure analysis. Private integration. [Open a public issue](https://github.com/svsd-0001/OneSend/issues/new?title=OneSend%20inquiry&body=This%20issue%20is%20public.%20Use%20synthetic%20examples%20only.%20Omit%20credentials%2C%20production%20logs%20and%20customer%20data.%0A%0A)

```sh
python3 check.py
```

[30-second video](assets/OneSend-Restart.mp4) · [Animated preview](assets/terminal.gif) · [Terminal recording](assets/terminal.cast) · [Restart cases](evidence/restart.json) · [All 4,140 runs](evidence/sweep.json) · [Scoring code](verdict.py)

## One different input

The merchant supplies the approval for each call. A repeated letter refers to
the same purchase. A new letter authorizes another one. The amount is always
1,200 cents. The store accepts every write it receives.

| Calls | Customer intent | Blind retry | OneSend |
| --- | --- | ---: | ---: |
| `AA` | One purchase, retried | $24 | $12 |
| `AB` | Two purchases | $24 | $24 |
| `ABA` | Two purchases, then a late retry of A | $36 | $24 |

Both paths use the same local [store](store.py). The worker process exits
immediately after the first commit. A separate process continues with the
durable files. All write replies are lost. The observer reopens SQLite and
counts what the receiver actually recorded.

## A test the total cannot pass

Approve A and B. Change the second label on a **copy** of the charge log
from B to A. The sum stays at $24. One approval is now missing, and another
has been charged twice.

```sh
python3 check.py --same-total
```

The deliberately altered row must produce `FAIL`. The command exits
successfully only when the check catches the error.

### What if the receipts also match?

Keep both purchases, reverse their rows, and renumber both receipts.
The total and every receipt still agree. But in this fixture the worker
commits A and exits before B can start. A log beginning with B contradicts
the recorded crash schedule. The [regression tests](test_evidence.py)
check this on copies of a restart case and an eight-call run.

## Eight calls

There are 4,140 ways to group eight calls into purchases, ignoring changes
in the spelling of approval names. The private run exercised each pattern
once with the same crash point. Across 33,120 calls, the mock store recorded
17,007 charges for 17,007 approvals. Each approval had one matching receipt.
The checker counts extra and missing charges separately.

The eight-call sweep covers approval patterns under **one fault schedule**.
It does not estimate a production failure rate. The exercise assumes trusted
approval context, durable local state and correct receipts available later.
The body alone cannot distinguish a retry from a new approval.

## Where the answer stays unknown

With no receipt and no guarantee of safe replay, the private run reported
`unknown` both when the first request disappeared and when only its reply
disappeared. The receiver had zero rows in the first case and one in the
second. In a separate fixture with a guaranteed safe retry and a delivered
second reply, both cases produced one confirmed charge.

[Unresolved cases](evidence/unknown.json) · [Protected retry controls](evidence/covered.json) · [Test contract](evidence/README.md)

## Run offline

Python 3.10+ with SQLite. Use an ANSI terminal of at least 50 columns by 16
rows for the paced replay. No packages, network, payment service or credentials.

```sh
python3 replay.py       # 30-second walkthrough
python3 demo.py         # run all four unprotected loss combinations
python3 demo.py --trace # run the double charge locally
python3 check.py --pair # read the three recorded restart comparisons
python3 check.py        # audit all four evidence files
python3 -m unittest -v
```

The public code runs the baseline and verifies exported observations. The
private OneSend module and its adapter stay outside this repository.
The recording shows the private command for the three restart cases.
The public replay substitutes `python3 check.py --pair` and checks the same
output against the recording. The 4,140-case sweep was run separately.

Only synthetic events belong in public issues. Please omit production logs
and customer data.
