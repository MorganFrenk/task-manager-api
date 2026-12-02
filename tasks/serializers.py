from rest_framework import serializers

from accounts.models import User
from accounts.serializers import UserSerializer
from tasks.models import Comment, Task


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
    is_completed = serializers.BooleanField(read_only=True)
    comments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "author",
            "assignee",
            "assignee_id",
            "is_completed",
            "completed_at",
            "comments_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["completed_at", "created_at", "updated_at"]

    def validate(self, attrs: dict) -> dict:
        # DRF silently drops read-only fields from input. An attempt to change
        # completion state here is a likely client mistake, so it is rejected
        # explicitly; echoing the current state back (GET, then PUT) is fine.
        if "is_completed" in self.initial_data:
            try:
                requested = serializers.BooleanField().to_internal_value(
                    self.initial_data["is_completed"]
                )
            except serializers.ValidationError as exc:
                raise serializers.ValidationError({"is_completed": exc.detail}) from exc
            current = self.instance is not None and self.instance.is_completed
            if requested != current:
                raise serializers.ValidationError(
                    {"is_completed": "Use the complete/reopen actions to change completion state."}
                )
        return attrs


class CommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "task", "author", "text", "created_at", "updated_at"]
        read_only_fields = ["task", "created_at", "updated_at"]
