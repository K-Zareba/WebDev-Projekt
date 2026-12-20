from django.urls import path

from . import views

urlpatterns = [
    path("locations/<int:pk>/weather/current/", views.CurrentWeatherView.as_view()),
    path("locations/<int:pk>/weather/forecast/", views.ForecastView.as_view()),
    path("locations/<int:pk>/measurements/", views.MeasurementListCreateView.as_view()),
    path("measurements/<int:pk>/", views.MeasurementDeleteView.as_view()),
    path("weather/history/", views.HistoryView.as_view()),
]
