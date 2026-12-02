from django.contrib import admin

from tasks.models import Comment, Task


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    raw_id_fields = ["author"]


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ["id", "title", "author", "assignee", "completed_at", "created_at"]
    list_filter = ["completed_at", "created_at"]
    search_fields = ["title", "description"]
    raw_id_fields = ["author", "assignee"]
    inlines = [CommentInline]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ["id", "task", "author", "created_at"]
    search_fields = ["text"]
    raw_id_fields = ["task", "author"]
