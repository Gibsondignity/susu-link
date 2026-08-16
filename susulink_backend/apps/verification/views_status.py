from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.verification.serializers_status import VerificationStatusSerializer


class VerificationStatusView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = VerificationStatusSerializer

    def get_object(self):
        return self.request.user
