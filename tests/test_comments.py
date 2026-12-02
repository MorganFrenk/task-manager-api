import pytest
from django.urls import reverse
from rest_framework import status

from tasks.models import Comment, Task


def list_url(task: Task) -> str:
    return reverse("task-comment-list", args=[task.pk])


def detail_url(comment: Comment) -> str:
    return reverse("task-comment-detail", args=[comment.task_id, comment.pk])


@pytest.mark.parametrize("user_fixture", ["author", "assignee"])
def test_participants_can_comment(request, client_for, task, user_fixture):
    user = request.getfixturevalue(user_fixture)

    response = client_for(user).post(list_url(task), {"text": "Looks good"}, format="json")

    assert response.status_code == status.HTTP_201_CREATED
    assert response.data["task"] == task.pk
    assert response.data["author"] == {"id": user.pk, "username": user.username}
    assert task.comments.get().text == "Looks good"


def test_comment_requires_text(client_for, task, author):
    response = client_for(author).post(list_url(task), {"text": ""}, format="json")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "text" in response.data


def test_list_returns_task_comments_in_creation_order(client_for, task, author, assignee):
    Comment.objects.create(task=task, author=author, text="first")
    Comment.objects.create(task=task, author=assignee, text="second")
    other_task = Task.objects.create(title="Other", author=author)
    Comment.objects.create(task=other_task, author=author, text="elsewhere")

    response = client_for(author).get(list_url(task))

    assert response.status_code == status.HTTP_200_OK
    assert [item["text"] for item in response.data["results"]] == ["first", "second"]


def test_stranger_gets_404_on_every_method(client_for, task, comment, stranger):
    client = client_for(stranger)

    assert client.get(list_url(task)).status_code == status.HTTP_404_NOT_FOUND
    assert client.post(list_url(task), {"text": "x"}).status_code == status.HTTP_404_NOT_FOUND
    assert client.get(detail_url(comment)).status_code == status.HTTP_404_NOT_FOUND
    assert client.delete(detail_url(comment)).status_code == status.HTTP_404_NOT_FOUND
    assert not task.comments.filter(author=stranger).exists()


def test_missing_task_is_404(client_for, author):
    response = client_for(author).get(reverse("task-comment-list", args=[999_999]))

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_comment_is_not_reachable_through_another_task(client_for, comment, author):
    other_task = Task.objects.create(title="Other", author=author)
    url = reverse("task-comment-detail", args=[other_task.pk, comment.pk])

    assert client_for(author).get(url).status_code == status.HTTP_404_NOT_FOUND


def test_comment_author_can_edit_and_delete(client_for, comment, assignee):
    client = client_for(assignee)

    response = client.patch(detail_url(comment), {"text": "Done"}, format="json")
    assert response.status_code == status.HTTP_200_OK
    comment.refresh_from_db()
    assert comment.text == "Done"

    assert client.delete(detail_url(comment)).status_code == status.HTTP_204_NO_CONTENT
    assert not Comment.objects.filter(pk=comment.pk).exists()


def test_other_participant_cannot_edit_or_delete_comment(client_for, comment, author):
    client = client_for(author)

    patch = client.patch(detail_url(comment), {"text": "Edited"}, format="json")
    delete = client.delete(detail_url(comment))

    assert patch.status_code == status.HTTP_403_FORBIDDEN
    assert delete.status_code == status.HTTP_403_FORBIDDEN
    comment.refresh_from_db()
    assert comment.text == "On it"


def test_task_cannot_be_changed_through_comment(client_for, comment, assignee, author):
    other_task = Task.objects.create(title="Other", author=author, assignee=assignee)

    client_for(assignee).patch(detail_url(comment), {"task": other_task.pk}, format="json")

    comment.refresh_from_db()
    assert comment.task_id != other_task.pk


def test_task_exposes_comments_count(client_for, task, comment, author):
    client = client_for(author)

    detail = client.get(reverse("task-detail", args=[task.pk]))
    created = client.post(reverse("task-list"), {"title": "Fresh"}, format="json")

    assert detail.data["comments_count"] == 1
    assert created.data["comments_count"] == 0


def test_task_list_query_count_does_not_grow_with_rows(
    client_for, author, assignee, django_assert_num_queries
):
    for number in range(5):
        task = Task.objects.create(title=f"Task {number}", author=author, assignee=assignee)
        Comment.objects.create(task=task, author=author, text="note")
    client = client_for(author)

    # One query counts rows for pagination, one fetches the page.
    with django_assert_num_queries(2):
        client.get(reverse("task-list"))


def test_comment_list_query_count(client_for, task, author, django_assert_num_queries):
    for number in range(5):
        Comment.objects.create(task=task, author=author, text=f"note {number}")
    client = client_for(author)

    # Parent task lookup, pagination count, page of comments with authors.
    with django_assert_num_queries(3):
        client.get(list_url(task))
