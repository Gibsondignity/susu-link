import logging

from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from apps.susu.models.financial import ContributionRound
from apps.susu.models.member import RoomMember
from apps.susu.models.payout import PayoutIntent
from apps.susu.models.voting import RecipientSelection
from apps.susu.selectors.payout import get_round_payout_intent
from apps.susu.serializers.payout import PayoutIntentDetailSerializer, PayoutIntentSerializer

logger = logging.getLogger(__name__)


class RoundPayoutStatusView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PayoutIntentSerializer

    def get(self, request, round_id):
        round_obj = get_object_or_404(
            ContributionRound.objects.filter(
                cycle__room__memberships__user=request.user,
                cycle__room__memberships__status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING],
            ).distinct(),
            pk=round_id,
        )
        payout_intent = get_round_payout_intent(round_obj)
        if not payout_intent:
            return Response(
                {"success": True, "data": None, "message": "No payout prepared for this round."},
                status=status.HTTP_200_OK,
            )

        is_recipient = payout_intent.recipient_id == request.user.id
        if is_recipient:
            serializer = PayoutIntentDetailSerializer(payout_intent, context={"request": request})
        else:
            serializer = self.get_serializer(payout_intent, context={"request": request})

        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)


class MyPayoutStatusView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PayoutIntentDetailSerializer

    def get(self, request):
        selections = RecipientSelection.objects.filter(
            user=request.user,
            status=RecipientSelection.Status.SELECTED,
        ).select_related("round", "cycle")
        round_ids = [s.round_id for s in selections]
        payout_intent = (
            PayoutIntent.objects.filter(round_id__in=round_ids, recipient=request.user)
            .select_related("round", "cycle", "payout_account", "recipient_selection")
            .first()
        )
        if not payout_intent:
            return Response(
                {"success": True, "data": None, "message": "No payout prepared for your selections."},
                status=status.HTTP_200_OK,
            )
        serializer = self.get_serializer(payout_intent, context={"request": request})
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)
