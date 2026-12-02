from django.urls import path
from rest_framework.routers import SimpleRouter

from accounts.views import (
    RegistrationView,
    TokenObtainView,
    TokenRefreshAccessView,
    UserViewSet,
)

router = SimpleRouter()
router.register("users", UserViewSet, basename="user")

urlpatterns = [
    path("auth/register/", RegistrationView.as_view(), name="register"),
    path("auth/token/", TokenObtainView.as_view(), name="token-obtain"),
    path("auth/token/refresh/", TokenRefreshAccessView.as_view(), name="token-refresh"),
    *router.urls,
]
