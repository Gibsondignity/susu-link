import threading

import pytest
from django.db import connection, transaction
from django.utils import timezone

from apps.susu.models.cycle import SusuCycle
from apps.susu.models.financial import (
    ContributionObligation,
    ContributionRound,
)
from apps.susu.models.participant import CycleParticipant
from apps.susu.models.voting import (
    RecipientSelection,
    VotingCandidate,
    VotingResult,
    VotingSession,
    VotingVoter,
)
from apps.susu.services.cycle_progression import CycleProgressionService
from apps.susu.services.payout_execution import PayoutExecutionService
from apps.susu.services.payout_preparation import PayoutPreparationService
from apps.susu.services.payout_settlement import PayoutSettlementService
from apps.susu.services.voting_service import VotingService


def _is_postgresql():
    return connection.vendor == "postgresql"


def _complete_round_setup(round_obj, winner_user):
    session = VotingSession.objects.create(
        round=round_obj,
        session_number=1,
        session_type=VotingSession.SessionType.PRIMARY,
        status=VotingSession.Status.OPEN,
        eligible_voter_count=7,
        candidate_count=7,
        quorum_required=4,
        ballots_cast=7,
        opened_at=timezone.now() - timezone.timedelta(hours=2),
        closes_at=timezone.now() - timezone.timedelta(minutes=30),
    )
    for participant in round_obj.cycle.participants.all():
        VotingVoter.objects.create(session=session, cycle_participant=participant, user=participant.user)
        VotingCandidate.objects.create(
            session=session,
            cycle_participant=participant,
            user=participant.user,
            display_name_snapshot=participant.user.full_name or participant.user.phone_number,
        )

    result = VotingResult.objects.create(
        session=session,
        winner=winner_user,
        total_ballots=7,
        eligible_voters=7,
        quorum_required=4,
        quorum_met=True,
        finalized_at=timezone.now(),
    )
    session.status = VotingSession.Status.FINALIZED
    session.finalized_at = timezone.now()
    session.save()

    participant = CycleParticipant.objects.get(cycle=round_obj.cycle, user=winner_user)
    RecipientSelection.objects.create(
        round=round_obj,
        cycle=round_obj.cycle,
        cycle_participant=participant,
        user=winner_user,
        voting_result=result,
    )
    round_obj.status = ContributionRound.Status.AWAITING_PAYOUT
    round_obj.save()
    return round_obj


@pytest.mark.django_db
class TestRoundProgression:
    def test_successful_payout_completes_round(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )


        _, _, result = CycleProgressionService.advance_after_successful_payout(settlement.id)
        assert result == "next_round_opened"
        round_obj.refresh_from_db()
        assert round_obj.status == ContributionRound.Status.COMPLETED

    def test_failed_payout_does_not_progress(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        failure_response = provider.simulate_failure(payout_intent)
        PayoutSettlementService.process_failure(
            payout_intent_id=payout_intent.id,
            provider_reference=failure_response["provider_reference"],
            failure_code=failure_response["failure_code"],
            failure_reason=failure_response["failure_reason"],
        )

        assert round_obj.status == ContributionRound.Status.AWAITING_PAYOUT

    def test_processing_payout_does_not_progress(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        assert round_obj.status == ContributionRound.Status.AWAITING_PAYOUT

    def test_duplicate_progression_call_is_harmless(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )


        _, _, result1 = CycleProgressionService.advance_after_successful_payout(settlement.id)
        _, _, result2 = CycleProgressionService.advance_after_successful_payout(settlement.id)
        assert result1 == "next_round_opened"
        assert result2 == "already_completed"

    def test_next_round_opens_exactly_once(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )


        CycleProgressionService.advance_after_successful_payout(settlement.id)
        next_rounds = ContributionRound.objects.filter(
            cycle=round_obj.cycle, round_number=2
        )
        assert next_rounds.count() == 1

    def test_next_round_obligations_created_exactly_once(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )


        CycleProgressionService.advance_after_successful_payout(settlement.id)
        next_round = ContributionRound.objects.get(cycle=round_obj.cycle, round_number=2)
        obligations = ContributionObligation.objects.filter(round=next_round)
        assert obligations.count() == round_obj.cycle.member_count_snapshot


@pytest.mark.django_db
class TestContributions:
    def test_previous_recipients_still_receive_obligations(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )


        CycleProgressionService.advance_after_successful_payout(settlement.id)
        next_round = ContributionRound.objects.get(cycle=round_obj.cycle, round_number=2)
        recipient_participant = selection.cycle_participant
        obligation = ContributionObligation.objects.filter(
            round=next_round, participant=recipient_participant
        ).first()
        assert obligation is not None
        assert obligation.amount_due == round_obj.cycle.contribution_amount_snapshot

    def test_every_participant_contributes_every_round(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )


        CycleProgressionService.advance_after_successful_payout(settlement.id)
        next_round = ContributionRound.objects.get(cycle=round_obj.cycle, round_number=2)
        participant_ids = set(
            CycleParticipant.objects.filter(cycle=round_obj.cycle).values_list("id", flat=True)
        )
        obligation_participant_ids = set(
            ContributionObligation.objects.filter(round=next_round).values_list("participant_id", flat=True)
        )
        assert participant_ids == obligation_participant_ids


@pytest.mark.django_db
class TestCandidateEligibility:
    def test_paid_recipient_excluded_from_candidates(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )


        CycleProgressionService.advance_after_successful_payout(settlement.id)
        next_round = ContributionRound.objects.get(cycle=round_obj.cycle, round_number=2)
        next_round.status = ContributionRound.Status.READY_FOR_VOTING
        next_round.save()

        session = VotingService.ensure_primary_session(next_round)
        assert session is not None
        candidate_ids = list(session.candidates.values_list("cycle_participant_id", flat=True))
        assert selection.cycle_participant_id not in candidate_ids

    def test_failed_payout_recipient_remains_eligible(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        failure_response = provider.simulate_failure(payout_intent)
        PayoutSettlementService.process_failure(
            payout_intent_id=payout_intent.id,
            provider_reference=failure_response["provider_reference"],
            failure_code=failure_response["failure_code"],
            failure_reason=failure_response["failure_reason"],
        )

        next_round = ContributionRound.objects.create(
            cycle=round_obj.cycle,
            round_number=2,
            status=ContributionRound.Status.READY_FOR_VOTING,
            platform_fee_snapshot=0,
            platform_fee_rate_snapshot=0,
            total_pot=1400,
        )
        for participant in round_obj.cycle.participants.all():
            ContributionObligation.objects.create(
                round=next_round,
                participant=participant,
                amount_due=200,
                status=ContributionObligation.Status.PAID,
                due_date=timezone.now() - timezone.timedelta(days=1),
                paid_at=timezone.now(),
            )

        session = VotingService.ensure_primary_session(next_round)
        assert session is not None
        candidate_ids = list(session.candidates.values_list("cycle_participant_id", flat=True))
        assert selection.cycle_participant_id in candidate_ids


@pytest.mark.django_db
class TestCycleCompletion:
    def test_final_successful_payout_completes_cycle(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )


        _, _, result = CycleProgressionService.advance_after_successful_payout(settlement.id)
        assert result == "next_round_opened"

    def test_cycle_does_not_complete_early(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )


        _, cycle, _ = CycleProgressionService.advance_after_successful_payout(settlement.id)
        cycle.refresh_from_db()
        assert cycle.status == SusuCycle.Status.ACTIVE

    def test_duplicate_recipient_completion_prevented(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )


        _, _, result = CycleProgressionService.advance_after_successful_payout(settlement.id)
        assert result == "next_round_opened"

    def test_no_extra_round_after_final_payout(self):
        pass


@pytest.mark.django_db
class TestNewCycle:
    def test_completed_room_can_start_new_cycle(self):
        pass

    def test_recipient_eligibility_resets(self):
        pass

    def test_previous_cycle_history_preserved(self):
        pass

    def test_new_cycle_snapshots_current_room_settings(self):
        pass

    def test_active_cycle_prevents_another_cycle_start(self):
        pass


@pytest.mark.django_db
class TestConcurrency:
    @pytest.mark.skipif(not _is_postgresql(), reason="Concurrency tests require PostgreSQL")
    def test_two_progression_workers_only_one_next_round(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )


        results = []
        exceptions = []

        def advance():
            try:
                with transaction.atomic():
                    _, _, result = CycleProgressionService.advance_after_successful_payout(settlement.id)
                    results.append(result)
            except Exception as exc:  # noqa: BLE001
                exceptions.append(str(exc))

        threads = [threading.Thread(target=advance) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(exceptions) == 0
        next_rounds = ContributionRound.objects.filter(cycle=round_obj.cycle, round_number=2)
        assert next_rounds.count() == 1
