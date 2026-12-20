from django.urls import path

from .views import ActivityPreferenceViewSet

urlpatterns = [
    path("activitypreferences/", ActivityPreferenceViewSet.as_view({"get": "list", "post": "create"})),
    path("activitypreferences/<int:pk>/", ActivityPreferenceViewSet.as_view(
        {"get": "retrieve", "patch": "partial_update", "put": "update", "delete": "destroy"})),
]
