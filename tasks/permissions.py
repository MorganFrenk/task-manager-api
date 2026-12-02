from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView


class IsAuthor(BasePermission):
    """Allow the action only to the user who created the object."""

    message = "Only the author can do this."

    def has_object_permission(self, request: Request, view: APIView, obj) -> bool:
        return obj.author_id == request.user.id
