from rest_framework import permissions, viewsets

from .models import ActivityPreference
from .serializers import ActivityPreferenceSerializer


class ActivityPreferenceViewSet(viewsets.ModelViewSet):
    """Preferencje aktywności zalogowanego użytkownika (każdy widzi tylko własne)."""
    serializer_class = ActivityPreferenceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ActivityPreference.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
