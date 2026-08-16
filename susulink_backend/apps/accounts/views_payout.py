from django.db import transaction
from rest_framework import generics, permissions

from apps.accounts.models import PayoutAccount
from apps.accounts.serializers_payout import (
    PayoutAccountCreateSerializer,
    PayoutAccountSerializer,
)
from apps.audit.services import record_audit


class PayoutAccountListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PayoutAccountSerializer

    def get_queryset(self):
        return PayoutAccount.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PayoutAccountCreateSerializer
        return PayoutAccountSerializer

    @transaction.atomic()
    def perform_create(self, serializer):
        is_primary = serializer.validated_data.get("is_primary", False)
        if is_primary:
            PayoutAccount.objects.filter(user=self.request.user, is_primary=True).update(is_primary=False)

        account = serializer.save(user=self.request.user)

        if PayoutAccount.objects.filter(user=self.request.user).count() == 1:
            account.is_primary = True
            account.save(update_fields=["is_primary"])

        record_audit(
            actor=self.request.user,
            action="PAYOUT_ACCOUNT_ADDED",
            resource_type="PayoutAccount",
            resource_id=str(account.id),
            ip_address=getattr(self.request, "_audit_ip_address", None),
            user_agent=getattr(self.request, "_audit_user_agent", ""),
        )
        return account


class PayoutAccountDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PayoutAccountSerializer

    def get_queryset(self):
        return PayoutAccount.objects.filter(user=self.request.user)

    def perform_update(self, serializer):
        instance = self.get_object()
        is_primary = serializer.validated_data.get("is_primary", instance.is_primary)
        if is_primary:
            PayoutAccount.objects.filter(user=self.request.user, is_primary=True).exclude(id=instance.id).update(is_primary=False)

        updated = serializer.save()

        record_audit(
            actor=self.request.user,
            action="PAYOUT_ACCOUNT_UPDATED",
            resource_type="PayoutAccount",
            resource_id=str(updated.id),
            ip_address=getattr(self.request, "_audit_ip_address", None),
            user_agent=getattr(self.request, "_audit_user_agent", ""),
        )
        return updated

    def perform_destroy(self, instance):
        record_audit(
            actor=self.request.user,
            action="PAYOUT_ACCOUNT_DELETED",
            resource_type="PayoutAccount",
            resource_id=str(instance.id),
            ip_address=getattr(self.request, "_audit_ip_address", None),
            user_agent=getattr(self.request, "_audit_user_agent", ""),
        )
        instance.delete()
