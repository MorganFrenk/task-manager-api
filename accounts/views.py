from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.models import User
from accounts.serializers import (
    CurrentUserSerializer,
    RegistrationSerializer,
    UserSerializer,
)


@extend_schema_view(post=extend_schema(summary="Register"))
class RegistrationView(generics.CreateAPIView):
    """Create an account. Obtain a JWT pair afterwards at `/api/auth/token/`."""

    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]


@extend_schema_view(
    post=extend_schema(
        summary="Obtain a JWT pair",
        description="Returns `access` and `refresh` tokens; wrong credentials give 401.",
    )
)
class TokenObtainView(TokenObtainPairView):
    pass


@extend_schema_view(
    post=extend_schema(
        summary="Refresh the access token",
        description="Exchanges a valid `refresh` token for a new `access` token; "
        "an invalid or expired one gives 401.",
    )
)
class TokenRefreshAccessView(TokenRefreshView):
    pass


@extend_schema_view(
    list=extend_schema(summary="List active users"),
    retrieve=extend_schema(summary="Get a user"),
    me=extend_schema(summary="Current user profile"),
)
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
