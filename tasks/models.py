from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class TaskQuerySet(models.QuerySet):
    def visible_to(self, user) -> "TaskQuerySet":
        """Tasks the user may see: the ones they created or are assigned to."""
        return self.filter(Q(author=user) | Q(assignee=user))


class Task(models.Model):
    """A unit of work created by one user and optionally assigned to another.

    Completion is stored as a single timestamp: `completed_at` is null while
    the task is open, so there is no separate flag that could disagree with it.
    """

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="authored_tasks",
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tasks",
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = TaskQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return self.title

    @property
    def is_completed(self) -> bool:
        return self.completed_at is not None

    def mark_completed(self) -> None:
        """Mark the task as done; repeated calls keep the original timestamp."""
        if self.completed_at is None:
            self.completed_at = timezone.now()
            self.save(update_fields=["completed_at", "updated_at"])

    def reopen(self) -> None:
        """Return a completed task to the open state."""
        if self.completed_at is not None:
            self.completed_at = None
            self.save(update_fields=["completed_at", "updated_at"])


class Comment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"Comment #{self.pk} on task #{self.task_id}"
