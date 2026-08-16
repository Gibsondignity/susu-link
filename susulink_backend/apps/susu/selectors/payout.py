from apps.susu.models.payout import PayoutIntent


def get_payout_intent_for_selection(recipient_selection):
    return PayoutIntent.objects.filter(recipient_selection=recipient_selection).first()


def get_round_payout_intent(round_obj):
    return PayoutIntent.objects.filter(round=round_obj).select_related(
        "recipient", "payout_account", "recipient_selection"
    ).first()


def get_cycle_payout_intents(cycle):
    return PayoutIntent.objects.filter(cycle=cycle).select_related(
        "recipient", "payout_account", "round"
    ).order_by("-created_at")
