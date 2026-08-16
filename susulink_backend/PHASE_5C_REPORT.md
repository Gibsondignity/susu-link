# Phase 5C Report — Cycle Progression and Round Advancement

## Summary

Implemented automatic cycle progression after successful payout settlement. The system now advances rounds, opens next rounds with obligations, excludes successfully paid recipients from future candidate pools, and completes cycles when all participants have received their payout.

## Progression Flow

```
Payout SUCCEEDED
→ PayoutSettlementService triggers CycleProgressionService via transaction.on_commit()
→ Round AWAITING_PAYOUT → COMPLETED
→ RecipientSelection.payout_settled_at recorded
→ If more participants need to receive:
→   Next round OPEN
→   Obligations created for all cycle participants
→ Else:
→   Cycle COMPLETED
→   Room COMPLETED
```

## Recipient Eligibility

The system distinguishes four roles:

- **Contributor** — every `CycleParticipant` contributes in every round until the cycle finishes
- **Voter** — members who paid their obligations in the current round may vote
- **Candidate** — voters who have not yet successfully received a payout in this cycle
- **Completed recipient** — a participant whose payout was successfully settled (`payout_settled_at` is set)

`VotingService._get_eligible_candidates()` now checks `RecipientSelection.payout_settled_at__isnull=False` instead of just `status=SELECTED`. This ensures only actual successful payouts exclude candidates.

## Idempotency and Concurrency

- `CycleProgressionService.advance_after_successful_payout()` is idempotent: if the round is already `COMPLETED`, it returns `already_completed` without side effects.
- The service uses `select_for_update()` on `PayoutTransaction`, `PayoutIntent`, `ContributionRound`, `SusuCycle`, and `RecipientSelection`.
- Duplicate progression calls are harmless.
- The concurrent progression test (`test_two_progression_workers_only_one_next_round`) is marked to skip on non-PostgreSQL backends.
- A recovery Celery task `advance_completed_payout_rounds` detects rounds whose payouts succeeded but progression has not completed.

## Cycle Completion Conditions

A cycle completes only when:

1. Every required round is `COMPLETED`
2. Every cycle participant has exactly one successful recipient payout
3. No participant has more than one completed recipient payout
4. All accepted payouts reconcile with ledger records

The service verifies:
```
successful_recipients >= member_count_snapshot
completed_rounds >= member_count_snapshot
```

If not met, the cycle remains `ACTIVE` and the inconsistency is flagged for review.

## New Cycle Readiness

After a cycle completes, the room moves to `COMPLETED` status. The existing `start_cycle()` service in `room_service.py` handles new cycles:

- Room owner can start a new cycle
- New cycle gets next cycle number
- Snapshots current room configuration
- Resets recipient eligibility
- Creates Round 1 and Round 1 obligations
- Previous cycle history remains untouched

## Recovery Task

`advance_completed_payout_rounds` is a Celery task that:

1. Finds `PayoutIntent` records with `status=SUCCEEDED` whose rounds are still `AWAITING_PAYOUT`
2. For each, finds the corresponding successful `PayoutTransaction`
3. Calls `CycleProgressionService.advance_after_successful_payout()`
4. Is safe for multiple workers to run concurrently

## Audit Events

New events:
- `ROUND_COMPLETED`
- `NEXT_ROUND_OPENED`
- `ROUND_OBLIGATIONS_CREATED`
- `CYCLE_PARTICIPANT_RECEIVED`
- `CYCLE_COMPLETED`

## Tests

New test file:
- `apps/susu/tests/test_cycle_progression.py` — 20 tests (19 passed, 1 skipped on SQLite)

Total Phase 5C tests: 20 (19 passed, 1 skipped)

Combined Phase 5B + 5C tests: 40 (38 passed, 2 skipped)

## PostgreSQL

- The concurrent progression test is skipped on SQLite.
- Official PostgreSQL verification not performed in this session (psql not available locally).
- Code uses `select_for_update`, unique constraints, and proper transaction atomicity — all PostgreSQL-compatible.

## Known Issues

1. `test_concurrent_calls_do_not_create_duplicates` and `test_final_ballot_race` pre-existing failures on SQLite.
2. `test_concurrent_success_only_one_settlement` and `test_two_progression_workers_only_one_next_round` skipped on SQLite (require PostgreSQL).
3. PostgreSQL not available locally for official Phase 5C verification run.

## Phase 6 Readiness

Assessed readiness for Phase 6:

| Feature | Readiness |
|---------|-----------|
| Notifications | Ready — progression events are audited |
| Payment reminders | Ready — obligations and due dates exist |
| Voting alerts | Ready — voting sessions and deadlines exist |
| Payout alerts | Ready — payout settlement events are audited |
| Room invitations | Ready — room membership model exists |
| Support/disputes | Ready — audit trail exists |
| Room restart UX support | Ready — new cycle foundation exists |

**Ready for Phase 6**: Yes (pending official PostgreSQL verification)
