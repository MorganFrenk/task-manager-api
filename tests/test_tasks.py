import pytest
from django.urls import reverse
from rest_framework import status

from tasks.models import Task


def detail_url(task: Task) -> str:
    return reverse("task-detail", args=[task.pk])


def test_create_task_sets_current_user_as_author(client_for, author, assignee):
    response = client_for(author).post(
        reverse("task-list"),
        {"title": "Prepare release", "description": "v1.0", "assignee_id": assignee.pk},
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    task = Task.objects.get(pk=response.data["id"])
    assert task.author == author
    assert task.assignee == assignee
    assert response.data["author"] == {"id": author.pk, "username": author.username}
    assert response.data["assignee"] == {"id": assignee.pk, "username": assignee.username}


def test_create_task_without_assignee(client_for, author):
    response = client_for(author).post(reverse("task-list"), {"title": "Solo"}, format="json")

    assert response.status_code == status.HTTP_201_CREATED
    assert response.data["assignee"] is None


def test_create_task_requires_title(client_for, author):
    response = client_for(author).post(reverse("task-list"), {"title": ""}, format="json")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "title" in response.data


def test_cannot_assign_inactive_user(client_for, author, make_user):
    inactive = make_user(is_active=False)

    response = client_for(author).post(
        reverse("task-list"),
        {"title": "Task", "assignee_id": inactive.pk},
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "assignee_id" in response.data


def test_author_cannot_be_overridden_by_client(client_for, author, stranger):
    response = client_for(author).post(
        reverse("task-list"),
        {"title": "Task", "author": stranger.pk},
        format="json",
    )

    assert Task.objects.get(pk=response.data["id"]).author == author


def test_list_contains_only_authored_and_assigned_tasks(client_for, author, assignee, stranger):
    authored = Task.objects.create(title="Authored", author=author)
    assigned = Task.objects.create(title="Assigned", author=stranger, assignee=author)
    Task.objects.create(title="Foreign", author=stranger, assignee=assignee)

    response = client_for(author).get(reverse("task-list"))

    assert response.status_code == status.HTTP_200_OK
    assert {item["id"] for item in response.data["results"]} == {authored.pk, assigned.pk}


@pytest.mark.parametrize("user_fixture", ["author", "assignee"])
def test_participants_can_retrieve_task(request, client_for, task, user_fixture):
    user = request.getfixturevalue(user_fixture)

    response = client_for(user).get(detail_url(task))

    assert response.status_code == status.HTTP_200_OK
    assert response.data["title"] == task.title


def test_stranger_gets_404_for_foreign_task(client_for, task, stranger):
    client = client_for(stranger)

    assert client.get(detail_url(task)).status_code == status.HTTP_404_NOT_FOUND
    assert client.patch(detail_url(task), {"title": "x"}).status_code == status.HTTP_404_NOT_FOUND
    assert client.delete(detail_url(task)).status_code == status.HTTP_404_NOT_FOUND


def test_author_can_update_task(client_for, task, author):
    response = client_for(author).patch(
        detail_url(task), {"title": "Updated", "description": "New"}, format="json"
    )

    assert response.status_code == status.HTTP_200_OK
    task.refresh_from_db()
    assert (task.title, task.description) == ("Updated", "New")


def test_author_can_reassign_and_unassign(client_for, task, author, stranger):
    client = client_for(author)

    client.patch(detail_url(task), {"assignee_id": stranger.pk}, format="json")
    task.refresh_from_db()
    assert task.assignee == stranger

    client.patch(detail_url(task), {"assignee_id": None}, format="json")
    task.refresh_from_db()
    assert task.assignee is None


def test_assignee_cannot_update_task(client_for, task, assignee):
    response = client_for(assignee).patch(detail_url(task), {"title": "Hijacked"}, format="json")

    assert response.status_code == status.HTTP_403_FORBIDDEN
    task.refresh_from_db()
    assert task.title != "Hijacked"


def test_author_can_delete_task(client_for, task, author):
    response = client_for(author).delete(detail_url(task))

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert not Task.objects.filter(pk=task.pk).exists()


def test_assignee_cannot_delete_task(client_for, task, assignee):
    response = client_for(assignee).delete(detail_url(task))

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert Task.objects.filter(pk=task.pk).exists()


def test_anonymous_cannot_list_tasks(api_client):
    assert api_client.get(reverse("task-list")).status_code == status.HTTP_401_UNAUTHORIZED
