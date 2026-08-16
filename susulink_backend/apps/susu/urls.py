from django.urls import path

from apps.susu.views import cycle_views, room_views
from apps.susu.views.payout_views import MyPayoutStatusView, RoundPayoutStatusView
from apps.susu.views.voting_views import (
    CycleVotingHistoryView,
    MyVoteView,
    RoundRecipientView,
    RoundVotingView,
    SubmitVoteView,
    VotingResultView,
)

urlpatterns = [
    path("rooms/", room_views.RoomListCreateView.as_view(), name="room-list"),
    path("rooms/preview/<str:room_code>/", room_views.RoomPreviewView.as_view(), name="room-preview"),
    path("rooms/<uuid:pk>/", room_views.RoomDetailView.as_view(), name="room-detail"),
    path("rooms/join/", room_views.join_room_view, name="room-join"),
    path("rooms/<uuid:room_id>/members/", room_views.get_room_members_view, name="room-members"),
    path("rooms/<uuid:room_id>/join-requests/", room_views.get_room_join_requests_view, name="room-join-requests"),
    path("rooms/<uuid:room_id>/members/<uuid:membership_id>/approve/", room_views.approve_member_view, name="member-approve"),
    path("rooms/<uuid:room_id>/members/<uuid:membership_id>/reject/", room_views.reject_member_view, name="member-reject"),
    path("rooms/<uuid:room_id>/members/<uuid:membership_id>/remove/", room_views.remove_member_view, name="member-remove"),
    path("rooms/<uuid:room_id>/leave/", room_views.leave_room_view, name="room-leave"),
    path("rooms/<uuid:room_id>/dissolve/", room_views.dissolve_room_view, name="room-dissolve"),
    path("rooms/<uuid:room_id>/cycles/", cycle_views.RoomCycleListView.as_view(), name="room-cycle-list"),
    path("cycles/<uuid:pk>/", cycle_views.CycleDetailView.as_view(), name="cycle-detail"),
    path("rooms/<uuid:room_id>/cycles/start/", cycle_views.start_cycle_view, name="cycle-start"),
    path("rounds/<uuid:round_id>/voting/", RoundVotingView.as_view(), name="round-voting"),
    path("voting-sessions/<uuid:session_id>/vote/", SubmitVoteView.as_view(), name="vote-submit"),
    path("voting-sessions/<uuid:session_id>/my-vote/", MyVoteView.as_view(), name="my-vote"),
    path("voting-sessions/<uuid:session_id>/results/", VotingResultView.as_view(), name="voting-results"),
    path("cycles/<uuid:cycle_id>/voting-history/", CycleVotingHistoryView.as_view(), name="cycle-voting-history"),
    path("rounds/<uuid:round_id>/recipient/", RoundRecipientView.as_view(), name="round-recipient"),
    path("rounds/<uuid:round_id>/payout/", RoundPayoutStatusView.as_view(), name="round-payout-status"),
    path("my/payout/", MyPayoutStatusView.as_view(), name="my-payout-status"),
]
