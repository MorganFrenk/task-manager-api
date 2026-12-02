from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from tasks.models import Task
from tasks.permissions import IsAuthor
from tasks.serializers import TaskSerializer


class TaskViewSet(viewsets.ModelViewSet):
    """Tasks visible to the current user: the ones they created or are assigned to.

    Anyone who can see a task can read it and change its completion state;
    only its author can edit or delete it. Tasks of other users are reported
    as 404, so their existence is not disclosed.
    """

    serializer_class = TaskSerializer

    def get_queryset(self):
        return Task.objects.visible_to(self.request.user).select_related("author", "assignee")

    def get_permissions(self):
        if self.action in {"update", "partial_update", "destroy"}:
            return [IsAuthenticated(), IsAuthor()]
        return super().get_permissions()

    def perform_create(self, serializer: TaskSerializer) -> None:
        serializer.save(author=self.request.user)

    @action(detail=True, methods=["post"])
    def complete(self, request: Request, pk: str | None = None) -> Response:
        """Mark the task as completed. Repeated calls keep the first completion time."""
        task = self.get_object()
        task.mark_completed()
        return Response(self.get_serializer(task).data)

    @action(detail=True, methods=["post"])
    def reopen(self, request: Request, pk: str | None = None) -> Response:
        """Return a completed task to the open state."""
        task = self.get_object()
        task.reopen()
        return Response(self.get_serializer(task).data)
