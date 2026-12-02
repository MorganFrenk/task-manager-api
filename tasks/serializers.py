from rest_framework import serializers

from accounts.models import User
from accounts.serializers import UserSerializer
from tasks.models import Task


class TaskSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    assignee = UserSerializer(read_only=True)
    assignee_id = serializers.PrimaryKeyRelatedField(
        source="assignee",
        queryset=User.objects.filter(is_active=True),
        write_only=True,
        required=False,
        allow_null=True,
        help_text="ID of the user to assign the task to; null unassigns it.",
    )

    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "author",
            "assignee",
            "assignee_id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]
