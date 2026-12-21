# Test contract

**OS-02 · 21 December 2026**
Local Python 3.12.16 and SQLite 3.55.0 on Linux. An existing private OneSend
approved-operation prototype was connected to a synthetic checkout through
a new test adapter. No live payment, SDK or model was used.

## What the public checker can establish

The exports contain test inputs, receiver rows and the final receipts
reported by the private run. The checker verifies their contents and
coverage. It cannot independently establish provenance or re-execute the
closed implementation.

- `calls` lists the trusted approval attached to each application invocation.
  Every invocation requests the same amount. A call may result in no write.
- `rows` contains the approval label observed at the receiver and the amount
  in cents, ordered by SQLite row ID. IDs start at 1 in each fresh store.
  The store inserts every write. Its audit labels are for scoring only.
- `receipts` maps each approval to the observed receipt number returned for
  it after receipts become available. Every number must point to a matching
  receiver row in that run.
- `blind` contains the rows from a separate run which forwards every call.

The [scorer](../verdict.py) compares multiplicities per approval. The
[checker](../check.py) also validates amounts, receipt labels, the two
additional control pairs, uniqueness and coverage. Tests flip receipt
numbers and change charge labels while keeping the total constant.

## Crash and evidence timing

For each restart comparison and each eight-call run, a disposable worker
writes to the mock store. It exits abruptly after SQLite commits the
first charge, before acknowledging it to the caller. The parent checks
the exit code and the committed row, then continues the remaining calls
with the same durable state. The mock drops every subsequent write reply.
No verification receipt is provided until all calls have been submitted.

The observer compares the audit rows with the charge table in a new
read-only connection. The fixture then makes the store's receipts available.
The observer checks the rows again to ensure the final readout added no
charges. The test covers process failure with storage intact. The calls run sequentially.

## Scope of the counts

Only `sweep.json` contributes to the headline counts. It covers the 4,140
partitions of eight calls. New approvals are named A, B, C and so on in order
of first appearance. The checker validates this naming rule and counts
partitions independently. The three short examples and the additional
controls are separate.

| Distinct approvals | Patterns |
| ---: | ---: |
| 1 | 1 |
| 2 | 127 |
| 3 | 966 |
| 4 | 1,701 |
| 5 | 1,050 |
| 6 | 266 |
| 7 | 28 |
| 8 | 1 |

## Two boundary checks

In `unknown.json` the caller repeats A with no receipt available and no
safe retry guarantee. `before` means the request was lost before insert.
`after` means it was accepted and the reply was lost.
The receiver count is observable to the test harness only.

In `covered.json` a different mock endpoint guarantees safe replay of a
single operation, and a second transmission receives a reply. This fixture
has no worker crash. Its guarantee is absent from the eight-call sweep.
The two tests measure different provider contracts.
