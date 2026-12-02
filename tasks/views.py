from django.db.models import Count
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from tasks.filters import StableOrderingFilter, TaskFilter
from tasks.models import Comment, Task
from tasks.permissions import IsAuthor
from tasks.serializers import CommentSerializer, TaskSerializer

AUTHOR_ONLY_ACTIONS = {"update", "partial_update", "destroy"}


class TaskViewSet(viewsets.ModelViewSet):
    """Tasks visible to the current user: the ones they created or are assigned to.

    Anyone who can see a task can read it and change its completion state;
    only its author can edit or delete it. Tasks of other users are reported
    as 404, so their existence is not disclosed.
    """

    serializer_class = TaskSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_class = TaskFilter
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "updated_at", "completed_at", "title"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # schema generation, no real user
            return Task.objects.none()
        return (
            Task.objects.visible_to(self.request.user)
            .select_related("author", "assignee")
            .annotate(comments_count=Count("comments"))
            # Meta.ordering is not applied to aggregated (GROUP BY) queries.
            .order_by(*Task._meta.ordering)
        )

    def get_permissions(self):
        if self.action in AUTHOR_ONLY_ACTIONS:
            return [IsAuthenticated(), IsAuthor()]
        return super().get_permissions()

    def perform_create(self, serializer: TaskSerializer) -> None:
        task = serializer.save(author=self.request.user)
        # Re-read through the annotated queryset so the response has the
        # same shape as list and detail responses (including comments_count).
        serializer.instance = self.get_queryset().get(pk=task.pk)

    @extend_schema(request=None, responses=TaskSerializer)
    @action(detail=True, methods=["post"])
    def complete(self, request: Request, pk: str | None = None) -> Response:
        """Mark the task as completed. Repeated calls keep the first completion time."""
        task = self.get_object()
        task.mark_completed()
        return Response(self.get_serializer(task).data)

    @extend_schema(request=None, responses=TaskSerializer)
    @action(detail=True, methods=["post"])
    def reopen(self, request: Request, pk: str | None = None) -> Response:
        """Return a completed task to the open state."""
        task = self.get_object()
        task.reopen()
        return Response(self.get_serializer(task).data)


class CommentViewSet(viewsets.ModelViewSet):
    """Comments of one task.

    Available to everyone who can see the task; a hidden or missing task is
    404 for every method. Only the comment author can edit or delete it.
    """

    serializer_class = CommentSerializer

    def initial(self, request: Request, *args, **kwargs) -> None:
        super().initial(request, *args, **kwargs)
        # Resolve the parent once, after authentication, for every action.
        self.task = get_object_or_404(
            Task.objects.visible_to(request.user), pk=self.kwargs["task_pk"]
        )

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # schema generation, no parent task
            return Comment.objects.none()
        return self.task.comments.select_related("author")

    def get_permissions(self):
        if self.action in AUTHOR_ONLY_ACTIONS:
            return [IsAuthenticated(), IsAuthor()]
        return super().get_permissions()

    def perform_create(self, serializer: CommentSerializer) -> None:
        serializer.save(task=self.task, author=self.request.user)
