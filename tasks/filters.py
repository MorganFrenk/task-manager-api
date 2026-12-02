import django_filters
from rest_framework.filters import OrderingFilter

from tasks.models import Task, TaskQuerySet


class TaskFilter(django_filters.FilterSet):
    is_completed = django_filters.BooleanFilter(
        method="filter_is_completed",
        label="Completed (true) or open (false) tasks.",
    )

    class Meta:
        model = Task
        fields = ["author", "assignee"]

    def filter_is_completed(self, queryset: TaskQuerySet, name: str, value: bool) -> TaskQuerySet:
        return queryset.filter(completed_at__isnull=not value)


class StableOrderingFilter(OrderingFilter):
    """Ordering by client fields with the primary key as a tie-breaker.

    Without a unique last key, rows with equal values may change places
    between queries, and pagination repeats or skips them.
    """

    def get_ordering(self, request, queryset, view) -> list[str] | None:
        ordering = super().get_ordering(request, queryset, view)
        return [*ordering, "-id"] if ordering else ordering
