import pytest
from django.urls import reverse
from rest_framework import status

from tasks.models import Task


def complete_url(task: Task) -> str:
    return reverse("task-complete", args=[task.pk])


def reopen_url(task: Task) -> str:
    return reverse("task-reopen", args=[task.pk])


@pytest.mark.parametrize("user_fixture", ["author", "assignee"])
def test_participants_can_complete_task(request, client_for, task, user_fixture):
    user = request.getfixturevalue(user_fixture)

    response = client_for(user).post(complete_url(task))

    assert response.status_code == status.HTTP_200_OK
    assert response.data["is_completed"] is True
    assert response.data["completed_at"] is not None
    task.refresh_from_db()
    assert task.is_completed


def test_complete_is_idempotent(client_for, task, author):
    client = client_for(author)
    first = client.post(complete_url(task)).data["completed_at"]

    second = client.post(complete_url(task))

    assert second.status_code == status.HTTP_200_OK
    assert second.data["completed_at"] == first


@pytest.mark.parametrize("user_fixture", ["author", "assignee"])
def test_participants_can_reopen_task(request, client_for, task, user_fixture):
    task.mark_completed()
    user = request.getfixturevalue(user_fixture)

    response = client_for(user).post(reopen_url(task))

    assert response.status_code == status.HTTP_200_OK
    assert response.data["is_completed"] is False
    assert response.data["completed_at"] is None


def test_stranger_cannot_complete_task(client_for, task, stranger):
    response = client_for(stranger).post(complete_url(task))

    assert response.status_code == status.HTTP_404_NOT_FOUND
    task.refresh_from_db()
    assert not task.is_completed


def test_update_rejects_change_of_completion_state(client_for, task, author):
    response = client_for(author).patch(
        reverse("task-detail", args=[task.pk]), {"is_completed": True}, format="json"
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "is_completed" in response.data
    task.refresh_from_db()
    assert not task.is_completed


def test_invalid_completion_value_is_reported_under_its_field(client_for, task, author):
    response = client_for(author).patch(
        reverse("task-detail", args=[task.pk]), {"is_completed": "maybe"}, format="json"
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "is_completed" in response.data


def test_put_accepts_representation_from_get(client_for, task, author):
    task.mark_completed()
    client = client_for(author)
    url = reverse("task-detail", args=[task.pk])
    representation = client.get(url).data | {"title": "Renamed"}

    response = client.put(url, representation, format="json")

    assert response.status_code == status.HTTP_200_OK
    task.refresh_from_db()
    assert task.title == "Renamed"
    assert task.is_completed


def test_new_task_is_open_in_response(client_for, author):
    response = client_for(author).post(reverse("task-list"), {"title": "New"}, format="json")

    assert response.data["is_completed"] is False
    assert response.data["completed_at"] is None
