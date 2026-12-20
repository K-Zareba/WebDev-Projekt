from django.urls import path

from . import views

urlpatterns = [
    path("locations/search/", views.LocationSearchView.as_view()),
    path("locations/", views.LocationViewSet.as_view({"get": "list", "post": "create"})),
    path("locations/<int:pk>/", views.LocationViewSet.as_view(
        {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"})),
    path("favorites/", views.FavoriteViewSet.as_view({"get": "list", "post": "create"})),
    path("favorites/<int:pk>/", views.FavoriteViewSet.as_view({"delete": "destroy"})),
]
