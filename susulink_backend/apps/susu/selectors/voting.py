from apps.susu.models.voting import (
    RecipientSelection,
    Vote,
    VotingCandidate,
    VotingResult,
    VotingSession,
    VotingVoter,
)


def get_user_voting_session(round_obj, user):
    return VotingSession.objects.filter(round=round_obj).order_by("session_number").first()


def get_voting_session_candidates(session):
    return VotingCandidate.objects.filter(session=session).select_related("user")


def get_user_ballot(session, user):
    try:
        voter = VotingVoter.objects.get(session=session, user=user)
        return Vote.objects.filter(session=session, voter=voter).first()
    except VotingVoter.DoesNotExist:
        return None


def get_voting_session_result(session):
    try:
        return VotingResult.objects.get(session=session)
    except VotingResult.DoesNotExist:
        return None


def get_round_recipient_selection(round_obj):
    return RecipientSelection.objects.filter(round=round_obj, status=RecipientSelection.Status.SELECTED).first()


def get_cycle_voting_history(cycle):
    sessions = VotingSession.objects.filter(round__cycle=cycle).select_related("round", "result").order_by("-round__round_number", "-session_number")
    return sessions
