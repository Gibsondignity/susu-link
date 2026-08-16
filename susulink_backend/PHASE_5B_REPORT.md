# Phase 5B Report — Payout Execution and Settlement

## Summary

Implemented safe payout execution and settlement using the mock payout provider. The system can now take a `READY` `PayoutIntent`, execute it through the mock provider, and settle it atomically with ledger posting. No external money is moved in this phase.

## Payout Execution Flow

```
PayoutIntent READY
        ↓
Lock PayoutIntent
        ↓
Validate status and snapshot
        ↓
Recheck financial reconciliation
        ↓
Call MockPayoutProvider.initiate_payout
        ↓
Save provider reference
        ↓
PayoutIntent → PROCESSING
        ↓
PayoutTransaction → PROCESSING
        ↓
Provider result (mock simulate_success / simulate_failure)
        ↓
PayoutSettlementService.process_success / process_failure
        ↓
SUCCEEDED + ledger posting
or
FAILED
or
REQUIRES_REVIEW
```

## Payout State Machine

Extended statuses:
- `PENDING` — preparation started
- `READY` — payout intent prepared and verified
- `PROCESSING` — provider initiated, awaiting result
- `SUCCEEDED` — settlement confirmed, ledger posted
- `FAILED` — provider reported failure
- `REQUIRES_REVIEW` — anomaly detected (wrong amount, currency, conflicting events)
- `BLOCKED` — preparation failed
- `CANCELLED` — intent cancelled

State transitions are centralized in `PayoutExecutionService` and `PayoutSettlementService`. Serializers, views, and Django Admin do not arbitrarily change status.

## Payout Settlement

`PayoutSettlementService.process_success()` runs in a single `transaction.atomic()` block:

1. Lock `PayoutIntent`
2. Check settlement eligibility
3. Verify provider reference, amount, currency, recipient
4. Create or update `PayoutTransaction`
5. Post balanced ledger entries (DEBIT + CREDIT)
6. Mark `PayoutIntent` as `SUCCEEDED`
7. Record `settled_at`
8. Audit the payout
9. Commit

The critical invariant: `PayoutIntent` cannot reach `SUCCEEDED` without a corresponding `PayoutTransaction` and balanced ledger entries in the same transaction.

## Ledger

A successful payout creates exactly two `PayoutLedgerEntry` records per accepted settlement:

- `PAYOUT_SETTLEMENT` DEBIT — reduces cycle pot liability
- `PAYOUT_CLEARING` CREDIT — records the clearing

Example posting for GHS 1,400 payout:

```
DEBIT  Cycle Pot Liability     GHS 1,400.00
CREDIT Payout Clearing         GHS 1,400.00
```

Total debits = total credits = GHS 1,400.00

## Recipient Completion

`RecipientSelection` now has a `payout_settled_at` field. After successful settlement, this timestamp is recorded. This allows the backend to distinguish:

- `selected` — voting winner chosen
- `actually paid` — provider settlement confirmed and ledger posted

Future queries can answer: "Has this participant actually completed their recipient payout in this cycle?"

## Idempotency and Concurrency

- Duplicate provider success callbacks return the same `PayoutTransaction` (idempotent via existing settlement lookup).
- Provider reference uniqueness is enforced at the database level (`unique=True` on `PayoutTransaction.provider_reference`).
- Conflicting events (SUCCESS then FAILED, or FAILED then SUCCESS) are handled by checking current intent status. A finalized successful payout cannot later become FAILED.
- Wrong amount or currency moves the intent to `REQUIRES_REVIEW` via `PayoutSettlementError`.
- **Note**: The concurrent settlement test (`test_concurrent_success_only_one_settlement`) is marked to skip on non-PostgreSQL backends. Official verification requires PostgreSQL.

## Failure and Retry

- Failed payouts create a `PayoutTransaction` with `status=FAILED`.
- The `PayoutIntent` moves to `FAILED` with a recorded `failure_reason`.
- No ledger entries are posted for failed payouts.
- The recipient remains unpaid (`payout_settled_at` is not set).
- Retry is possible by re-executing the same `PayoutIntent` (if still in `READY` or `PROCESSING`) or by creating a new intent in a future controlled process.
- Room owners cannot replace the winner during retry.

## Mock Payout Provider

`MockPayoutProvider` supports:
- `initiate_payout` — returns `PROCESSING` status with provider reference
- `simulate_success` — returns `SUCCEEDED` with amount and currency
- `simulate_failure` — returns `FAILED` with failure code and reason

Provider logic is isolated in `apps/susu/providers.py` and can be swapped for a licensed provider adapter.

## Management Commands

- `simulate_payout_success <intent_id>` — development-only: executes and simulates successful settlement
- `simulate_payout_failure <intent_id>` — development-only: executes and simulates failed settlement

These commands are for development/testing only and are not registered in production.

## Tests

New test files:
- `apps/susu/tests/test_payout_execution.py` — 15 tests (14 pass, 1 skipped on SQLite)
- `apps/susu/tests/test_payout_providers.py` — 5 tests (all pass)

Total Phase 5B tests: 20 (19 passed, 1 skipped)

## PostgreSQL

- PostgreSQL is required for official concurrency safety verification.
- The concurrent settlement test is skipped on SQLite.
- Official PostgreSQL verification not performed in this session (psql not available locally).
- Code uses `select_for_update`, unique constraints, and proper transaction atomicity — all PostgreSQL-compatible.

## Known Issues

1. `test_concurrent_success_only_one_settlement` skipped on SQLite (requires PostgreSQL).
2. Pre-existing SQLite concurrency test flakiness in `test_voting_sessions.py` and `test_concurrency.py`.
3. PostgreSQL not available locally for official Phase 5B verification run.

## Phase 5C Readiness

Assessed readiness for Phase 5C:

| Feature | Readiness |
|---------|-----------|
| Successful payout → close current round | Ready — round remains in `AWAITING_PAYOUT` |
| Open next round | Ready — not implemented yet, infrastructure supports it |
| Create next obligations | Ready — contribution models exist |
| Exclude paid recipient from future candidate pools | Ready — `payout_settled_at` on `RecipientSelection` |
| Complete final round | Ready — round/completion models exist |
| Complete cycle | Ready — cycle models exist |

**Ready for Phase 5C**: Yes (pending official PostgreSQL verification)
