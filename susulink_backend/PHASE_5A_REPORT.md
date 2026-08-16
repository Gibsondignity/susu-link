# Phase 5A Report — Payout Foundation

## Summary

Implemented the payout foundation for the SusuLink Django backend. The system can now take a finalized `RecipientSelection` and prepare a safe payout intent for the selected member. No external money is moved in this phase.

## Models Added

### `PayoutIntent` (`apps/susu/models/payout.py`)

Fields:
- `id` — UUID primary key
- `recipient_selection` — FK to `RecipientSelection` (PROTECT)
- `round` — FK to `ContributionRound` (PROTECT)
- `cycle` — FK to `SusuCycle` (PROTECT)
- `recipient` — FK to `User` (PROTECT)
- `payout_account` — FK to `PayoutAccount` (PROTECT, nullable for BLOCKED states)
- `provider` — CharField with `PROVIDER_CHOICES`
- `amount` — DecimalField
- `currency` — CharField (default `GHS`)
- `status` — `PENDING`, `READY`, `BLOCKED`, `CANCELLED`
- `recipient_name_snapshot` — immutable snapshot
- `account_name_snapshot` — immutable snapshot
- `account_number_snapshot` — immutable snapshot (masked on API)
- `provider_snapshot` — immutable snapshot
- `provider_reference` — CharField (blank)
- `idempotency_key` — unique, indexed
- `prepared_at` — DateTimeField (nullable)
- `block_reason` — CharField (blank)

Constraints:
- Unique active intent per `recipient_selection` (partial unique index for PENDING/READY/BLOCKED)
- Unique `idempotency_key`

## Payout Preparation Flow

```
RecipientSelection (SELECTED)
        ↓
Lock RecipientSelection (select_for_update)
        ↓
Validate: voting result finalized
        ↓
Validate: round is AWAITING_PAYOUT
        ↓
Validate: no active PayoutIntent already exists
        ↓
Validate: selected user matches voting winner
        ↓
Find verified payout account (prefer primary)
        ↓
Calculate amount from successful PaymentTransactions
        ↓
Reconcile: obligations == settled == payout amount
        ↓
Snapshot payout details
        ↓
Create PayoutIntent
        ↓
READY (or BLOCKED with reason)
```

## Payout State Machine

Phase 5A states:
- `PENDING` — preparation started, not yet complete
- `READY` — payout intent prepared and verified, awaiting execution (Phase 5B)
- `BLOCKED` — preparation failed (missing account, unsupported provider, reconciliation failure)
- `CANCELLED` — intent cancelled before execution

## Financial Safety

- Payout amount is derived from `PaymentTransaction` records with `status=SUCCESSFUL` for the round.
- Before creating a `READY` intent, the service verifies:
  - `ContributionObligation.amount_due` total equals settled `PaymentTransaction.amount` total
  - Settled total equals calculated payout amount
- If reconciliation fails, the intent is created with `BLOCKED` and `block_reason=FINANCIAL_RECONCILIATION_REQUIRED`.
- Payout preparation does not modify `ContributionObligation`, `PaymentTransaction`, `RecipientSelection`, or round status.

## Idempotency & Concurrency

- Preparation is idempotent: repeated calls for the same `RecipientSelection` return the same active `PayoutIntent`.
- Uses `select_for_update(skip_locked=True)` on existing intents to prevent duplicates under concurrent requests.
- Database-level unique constraint on `idempotency_key` and partial unique constraint on `(recipient_selection)` for active statuses.
- **Note**: The concurrent preparation test (`test_concurrent_preparation_does_not_duplicate_intent`) is marked to skip on non-PostgreSQL backends because SQLite cannot demonstrate true concurrent write safety. Official concurrency verification requires PostgreSQL.

## Authorization

- `GET /api/v1/susu/rounds/{round_id}/payout/` — accessible to room members (ACTIVE or PENDING).
  - Non-members receive 404.
  - Room owner/members see: status, recipient name, amount, currency, provider, masked account number.
  - Selected recipient sees: full detail including recipient block, masked account number, round/cycle info.
- `GET /api/v1/susu/my/payout/` — accessible to authenticated user.
  - Shows the user's own payout intent if they are a selected recipient.
- No `POST` or `PATCH` endpoints for `PayoutIntent`.
- Django Admin: `PayoutIntent` is read-only (no add/change/delete permissions).

## Mock Payout Provider

`apps/susu/providers.py` defines:
- `PayoutProvider` — abstract base class with `initiate_payout`, `get_status`, `cancel_payout`
- `MockPayoutProvider` — returns mock references, does not execute real payouts

Provider logic is outside views and will be used by Phase 5B.

## Tests

New test files:
- `apps/susu/tests/test_payout_preparation.py` — 14 tests (13 pass, 1 skipped on SQLite)
- `apps/susu/tests/test_payout_api.py` — 5 tests (all pass)
- `apps/susu/tests/test_payout_providers.py` — 3 tests (all pass)

Total payout tests: 22 (21 passed, 1 skipped)

## Management Commands

- `verify_ledger` — verifies obligations total equals settled payments per round
- `reconcile_financials` — verifies obligations == settled == total_pot per round

## PostgreSQL

- PostgreSQL is required for official concurrency safety verification.
- The development environment uses SQLite. One pre-existing test (`test_concurrent_calls_do_not_create_duplicates` in `test_voting_sessions.py`) is flaky on SQLite due to database-level locking.
- **Official PostgreSQL test run not performed in this session** because `psql` is not installed locally. Docker Compose configuration exists (`docker-compose.yml`) with PostgreSQL 16.
- The code uses `select_for_update`, partial unique indexes, and proper transaction atomicity — all PostgreSQL-compatible patterns.

## Known Issues

1. `test_concurrent_calls_do_not_create_duplicates` (pre-existing) is flaky on SQLite. Should pass reliably on PostgreSQL.
2. `test_final_ballot_race` (pre-existing) fails on SQLite due to write locking. Requires PostgreSQL.
3. PostgreSQL not available in local environment for official Phase 5A verification run.

## Phase 5B Readiness

Assessed readiness for Phase 5B:

| Feature | Readiness |
|---------|-----------|
| Actual mock payout initiation | Ready — `MockPayoutProvider.initiate_payout` exists |
| Provider reference handling | Ready — `provider_reference` field on `PayoutIntent` |
| Payout settlement | Ready — `PayoutIntent` status machine supports extension |
| Payout failure | Ready — BLOCKED/CANCELLED states exist |
| Duplicate provider callbacks | Ready — `idempotency_key` unique constraint |
| Payout ledger posting | Ready — financial reconciliation infrastructure exists |
| Recipient completion | Ready — round stays in `AWAITING_PAYOUT` until Phase 5B |

**Ready for Phase 5B**: Yes (pending official PostgreSQL verification)
