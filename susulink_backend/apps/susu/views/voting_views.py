import logging

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from apps.susu.models.financial import ContributionRound
from apps.susu.models.member import RoomMember
from apps.susu.models.voting import VotingSession
from apps.susu.selectors.voting import (
    get_cycle_voting_history,
    get_round_recipient_selection,
    get_user_ballot,
    get_user_voting_session,
    get_voting_session_result,
)
from apps.susu.serializers.voting import (
    MyVoteSerializer,
    RecipientSelectionSerializer,
    VoteSubmitSerializer,
    VotingResultSerializer,
    VotingSessionResultSerializer,
    VotingSessionSerializer,
)
from apps.susu.services.vote_service import VoteSubmissionService
from apps.susu.services.voting_finalization import VotingFinalizationService

logger = logging.getLogger(__name__)


class RoundVotingView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = VotingSessionSerializer

    def get(self, request, round_id):
        round_obj = get_object_or_404(
            ContributionRound.objects.filter(
                cycle__room__memberships__user=request.user,
                cycle__room__memberships__status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING],
            ).distinct(),
            pk=round_id,
        )
        session = get_user_voting_session(round_obj, request.user)
        if not session:
            return Response(
                {"success": False, "message": "No voting session found for this round.", "errors": {}},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = self.get_serializer(session, context={"request": request})
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)


class SubmitVoteView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = VoteSubmitSerializer

    def post(self, request, session_id):
        session = get_object_or_404(
            VotingSession.objects.filter(
                round__cycle__room__memberships__user=request.user,
                round__cycle__room__memberships__status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING],
            ).distinct(),
            pk=session_id,
        )
        serializer = self.get_serializer(data=request.data, context={"request": request, "session": session})
        serializer.is_valid(raise_exception=True)

        idempotency_key = request.headers.get("Idempotency-Key")
        try:
            vote = VoteSubmissionService.submit_vote(
                session=session,
                user=request.user,
                candidate_id=serializer.validated_data["candidate_id"],
                idempotency_key=idempotency_key,
            )
        except ValueError as exc:
            return Response(
                {"success": False, "message": str(exc), "errors": {}},
                status=status.HTTP_409_CONFLICT,
            )

        response_serializer = MyVoteSerializer(vote, context={"request": request})
        return Response(
            {"success": True, "message": "Vote submitted successfully.", "data": response_serializer.data},
            status=status.HTTP_201_CREATED,
        )


class VotingResultView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = VotingSessionResultSerializer

    def get(self, request, session_id):
        session = get_object_or_404(
            VotingSession.objects.filter(
                round__cycle__room__memberships__user=request.user,
                round__cycle__room__memberships__status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING],
            ).distinct(),
            pk=session_id,
        )

        now = timezone.now()
        if session.status == VotingSession.Status.OPEN and session.closes_at and session.closes_at <= now:
            try:
                VotingFinalizationService.finalize_session(session.id)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Deadline finalization failed for session %s: %s", session.id, exc)
            session.refresh_from_db()

        result = get_voting_session_result(session)
        if not result:
            return Response(
                {
                    "success": True,
                    "data": {
                        "status": session.status,
                        "finalized": False,
                        "closes_at": session.closes_at,
                        "eligible_voters": session.eligible_voter_count,
                        "ballots_cast": session.ballots_cast,
                    },
                },
                status=status.HTTP_200_OK,
            )

        serializer = VotingResultSerializer(result, context={"request": request})
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)


class MyVoteView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = MyVoteSerializer

    def get(self, request, session_id):
        session = get_object_or_404(
            VotingSession.objects.filter(
                round__cycle__room__memberships__user=request.user,
                round__cycle__room__memberships__status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING],
            ).distinct(),
            pk=session_id,
        )
        ballot = get_user_ballot(session, request.user)
        if not ballot:
            return Response(
                {"success": True, "data": None},
                status=status.HTTP_200_OK,
            )
        serializer = self.get_serializer(ballot, context={"request": request})
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)


class CycleVotingHistoryView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = VotingSessionSerializer

    def get(self, request, cycle_id):
        from apps.susu.models.cycle import SusuCycle
        cycle = get_object_or_404(
            SusuCycle.objects.filter(
                room__memberships__user=request.user,
                room__memberships__status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING],
            ).distinct(),
            pk=cycle_id,
        )
        sessions = get_cycle_voting_history(cycle)
        serializer = VotingSessionSerializer(sessions, many=True, context={"request": request})
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)


class RoundRecipientView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = RecipientSelectionSerializer

    def get(self, request, round_id):
        round_obj = get_object_or_404(
            ContributionRound.objects.filter(
                cycle__room__memberships__user=request.user,
                cycle__room__memberships__status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING],
            ).distinct(),
            pk=round_id,
        )
        selection = get_round_recipient_selection(round_obj)
        if not selection:
            return Response(
                {"success": True, "data": None},
                status=status.HTTP_200_OK,
            )
        serializer = self.get_serializer(selection)
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)



