from django.urls import path

from apps.susu.views.voting_views import (
    CycleVotingHistoryView,
    MyVoteView,
    RoundRecipientView,
    RoundVotingView,
    SubmitVoteView,
    VotingResultView,
)

urlpatterns = [
    path("rounds/<uuid:round_id>/voting/", RoundVotingView.as_view(), name="round-voting"),
    path("voting-sessions/<uuid:session_id>/vote/", SubmitVoteView.as_view(), name="vote-submit"),
    path("voting-sessions/<uuid:session_id>/my-vote/", MyVoteView.as_view(), name="my-vote"),
    path("voting-sessions/<uuid:session_id>/results/", VotingResultView.as_view(), name="voting-results"),
    path("cycles/<uuid:cycle_id>/voting-history/", CycleVotingHistoryView.as_view(), name="cycle-voting-history"),
    path("rounds/<uuid:round_id>/recipient/", RoundRecipientView.as_view(), name="round-recipient"),
]
