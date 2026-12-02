from django.urls import path
from rest_framework.routers import DefaultRouter

from tasks.views import CommentViewSet, TaskViewSet

router = DefaultRouter()
router.register("tasks", TaskViewSet, basename="task")

# Comments are nested under their task; DRF routers do not nest, so the two
# routes are declared explicitly.
comment_list = CommentViewSet.as_view({"get": "list", "post": "create"})
comment_detail = CommentViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)

urlpatterns = [
    *router.urls,
    path("tasks/<int:task_pk>/comments/", comment_list, name="task-comment-list"),
    path(
        "tasks/<int:task_pk>/comments/<int:pk>/",
        comment_detail,
        name="task-comment-detail",
    ),
]
