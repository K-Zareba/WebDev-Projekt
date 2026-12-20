from django.contrib.auth import authenticate
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, permissions, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .errors import ExternalServiceError
from .models import FavoriteLocation, Location
from .permissions import IsAdminOrReadOnly
from .serializers import (FavoriteSerializer, LocationSerializer, LoginSerializer, RegisterSerializer,
                          UserSerializer)


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = ser.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response({"user": UserSerializer(user).data, "token": token.key}, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=LoginSerializer, responses=OpenApiTypes.OBJECT, summary="Logowanie (zwraca token)")
    def post(self, request):
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = authenticate(username=ser.validated_data["username"], password=ser.validated_data["password"])
        if user is None:
            return Response({"error": {"code": 401, "message": "Nieprawidłowy login lub hasło.", "details": None}},
                            status=status.HTTP_401_UNAUTHORIZED)
        token, _ = Token.objects.get_or_create(user=user)
        return Response({"user": UserSerializer(user).data, "token": token.key})


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class LocationViewSet(viewsets.ModelViewSet):
    """Lokalizacje: odczyt dla wszystkich; tworzenie/edycja/usuwanie tylko administrator."""
    queryset = Location.objects.all()
    serializer_class = LocationSerializer
    permission_classes = [IsAdminOrReadOnly]


class LocationSearchView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(parameters=[OpenApiParameter("q", str, required=True)],
                   responses=LocationSerializer(many=True), summary="Wyszukiwanie miejscowości (geokodowanie)")
    def get(self, request):
        from apps.weather.services import weather_provider
        q = request.query_params.get("q", "").strip()
        if len(q) < 2:
            raise ValidationError({"q": "Podaj co najmniej 2 znaki."})
        try:
            found = weather_provider.geocode(q)
        except ExternalServiceError as exc:
            return Response({"error": {"code": 502, "message": str(exc), "details": None}}, status=502)
        result = []
        for item in found:
            loc, _ = Location.objects.get_or_create(
                name=item["name"], latitude=round(item["latitude"], 5), longitude=round(item["longitude"], 5),
                defaults={"country": item["country"]})
            result.append(loc)
        return Response(LocationSerializer(result, many=True).data)


class FavoriteViewSet(viewsets.GenericViewSet, generics.ListAPIView, generics.CreateAPIView,
                      generics.DestroyAPIView):
    serializer_class = FavoriteSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return FavoriteLocation.objects.filter(user=self.request.user).select_related("location")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
