from rest_framework import generics, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.request import Request
from rest_framework.response import Response

from accounts.models import User
from accounts.serializers import (
    CurrentUserSerializer,
    RegistrationSerializer,
    UserSerializer,
)


class RegistrationView(generics.CreateAPIView):
    """Create an account. Obtain a JWT pair afterwards at `/api/auth/token/`."""

    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    """Active users, for choosing a task assignee."""

    queryset = User.objects.filter(is_active=True).order_by("username")
    serializer_class = UserSerializer
    filter_backends = [SearchFilter]
    search_fields = ["username"]

    @action(detail=False, serializer_class=CurrentUserSerializer)
    def me(self, request: Request) -> Response:
        """The authenticated user's profile."""
        return Response(self.get_serializer(request.user).data)
