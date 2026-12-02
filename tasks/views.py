from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from tasks.models import Task
from tasks.permissions import IsAuthor
from tasks.serializers import TaskSerializer


class TaskViewSet(viewsets.ModelViewSet):
    """Tasks visible to the current user: the ones they created or are assigned to.

    Anyone who can see a task can read it; only its author can edit or delete it.
    Tasks of other users are reported as 404, so their existence is not disclosed.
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
