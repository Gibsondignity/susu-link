import pytest
import uuid
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import IdentityVerification, PayoutAccount, User
from apps.susu.models.member import RoomMember
from apps.susu.models.room import SusuRoom
from apps.susu.models.cycle import SusuCycle
from apps.susu.models.participant import CycleParticipant
from apps.susu.models.financial import ContributionRound, ContributionObligation, PaymentTransaction
from apps.susu.models.voting import VotingSession, VotingCandidate, VotingVoter, Vote, VotingResult, RecipientSelection


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def verified_user(db):
    user = User.objects.create_user(
        phone_number="+233241234501",
        email="ama@example.com",
        first_name="Ama",
        last_name="Mensah",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def second_user(db):
    user = User.objects.create_user(
        phone_number="+233241234601",
        email="akosua@example.com",
        first_name="Akosua",
        last_name="Owusu",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def third_user(db):
    user = User.objects.create_user(
        phone_number="+233241234701",
        email="kwame@example.com",
        first_name="Kwame",
        last_name="Asante",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def fourth_user(db):
    user = User.objects.create_user(
        phone_number="+233241234801",
        email="kwabena@example.com",
        first_name="Kwabena",
        last_name="Mensah",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def fifth_user(db):
    user = User.objects.create_user(
        phone_number="+233241234901",
        email="efua@example.com",
        first_name="Efua",
        last_name="Boateng",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def sixth_user(db):
    user = User.objects.create_user(
        phone_number="+233241235001",
        email="yaw@example.com",
        first_name="Yaw",
        last_name="Mensah",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def seventh_user(db):
    user = User.objects.create_user(
        phone_number="+233241235101",
        email="kofi@example.com",
        first_name="Kofi",
        last_name="Appiah",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def room_with_owner(verified_user):
    room = SusuRoom.objects.create(
        owner=verified_user,
        name="Makola Traders",
        contribution_amount=200,
        frequency=SusuRoom.Frequency.WEEKLY,
        contribution_day="FRIDAY",
        maximum_members=7,
        room_code="MAK-8245",
        status=SusuRoom.Status.ACTIVE,
    )
    return room


@pytest.fixture
def room_with_members(room_with_owner, second_user, third_user, fourth_user, fifth_user, sixth_user, seventh_user):
    members = []
    for user in [room_with_owner.owner, second_user, third_user, fourth_user, fifth_user, sixth_user, seventh_user]:
        members.append(RoomMember.objects.create(
            room=room_with_owner,
            user=user,
            role=RoomMember.Role.OWNER if user == room_with_owner.owner else RoomMember.Role.MEMBER,
            status=RoomMember.Status.ACTIVE,
        ))
    return room_with_owner, members


@pytest.fixture
def active_cycle_with_round(room_with_members):
    room, members = room_with_members
    cycle = SusuCycle.objects.create(
        room=room,
        cycle_number=1,
        status=SusuCycle.Status.ACTIVE,
        contribution_amount_snapshot=room.contribution_amount,
        frequency_snapshot=room.frequency,
        contribution_day_snapshot=room.contribution_day,
        member_count_snapshot=len(members),
    )
    for member in members:
        CycleParticipant.objects.create(
            cycle=cycle,
            room_member=member,
            user=member.user,
        )
    return cycle


@pytest.fixture
def ready_round_with_paid_contributions(active_cycle_with_round):
    cycle = active_cycle_with_round
    round_obj = ContributionRound.objects.create(
        cycle=cycle,
        round_number=1,
        status=ContributionRound.Status.READY_FOR_VOTING,
        platform_fee_snapshot=0,
        platform_fee_rate_snapshot=0,
        total_pot=1400,
    )
    for participant in cycle.participants.all():
        obligation = ContributionObligation.objects.create(
            round=round_obj,
            participant=participant,
            amount_due=200,
            status=ContributionObligation.Status.PAID,
            due_date=timezone.now() - timezone.timedelta(days=1),
            paid_at=timezone.now(),
        )
        PaymentTransaction.objects.create(
            round=round_obj,
            participant=participant,
            obligation=obligation,
            amount=200,
            provider=PaymentTransaction.Provider.MOCK,
            status=PaymentTransaction.Status.SUCCESSFUL,
            idempotency_key=f"MOCK-{uuid.uuid4().hex}",
            processed_at=timezone.now(),
        )
    return round_obj


@pytest.fixture
def payout_account_verified(verified_user):
    return PayoutAccount.objects.create(
        user=verified_user,
        provider="MTN_MOMO",
        account_number="0241234567",
        account_name="Ama Mensah",
        is_verified=True,
        is_primary=True,
    )


@pytest.fixture
def payout_account_unverified(verified_user):
    return PayoutAccount.objects.create(
        user=verified_user,
        provider="MTN_MOMO",
        account_number="0241234567",
        account_name="Ama Mensah",
        is_verified=False,
        is_primary=False,
    )


@pytest.fixture
def finalized_round_with_winner(ready_round_with_paid_contributions, second_user):
    round_obj = ready_round_with_paid_contributions
    round_obj.status = ContributionRound.Status.READY_FOR_VOTING
    round_obj.save()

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

    winner = second_user
    result = VotingResult.objects.create(
        session=session,
        winner=winner,
        total_ballots=7,
        eligible_voters=7,
        quorum_required=4,
        quorum_met=True,
        finalized_at=timezone.now(),
    )
    session.status = VotingSession.Status.FINALIZED
    session.finalized_at = timezone.now()
    session.save()

    participant = CycleParticipant.objects.get(cycle=round_obj.cycle, user=winner)
    RecipientSelection.objects.create(
        round=round_obj,
        cycle=round_obj.cycle,
        cycle_participant=participant,
        user=winner,
        voting_result=result,
    )
    round_obj.status = ContributionRound.Status.AWAITING_PAYOUT
    round_obj.save()
    PayoutAccount.objects.create(
        user=winner,
        provider="MTN_MOMO",
        account_number="0241234567",
        account_name="Akosua Owusu",
        is_verified=True,
        is_primary=True,
    )
    return round_obj

