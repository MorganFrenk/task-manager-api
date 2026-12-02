import django_filters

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
