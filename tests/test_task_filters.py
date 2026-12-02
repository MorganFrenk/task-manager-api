import pytest
from django.urls import reverse

from tasks.models import Task


@pytest.fixture
def tasks(author, assignee, stranger):
    """Three tasks visible to `author`: open-assigned, completed, assigned to author."""
    open_task = Task.objects.create(title="Fix login bug", author=author, assignee=assignee)
    done_task = Task.objects.create(title="Write docs", description="API reference", author=author)
    done_task.mark_completed()
    incoming = Task.objects.create(title="Review PR", author=stranger, assignee=author)
    return {"open": open_task, "done": done_task, "incoming": incoming}


def list_ids(client, **params) -> list[int]:
    response = client.get(reverse("task-list"), params)
    return [item["id"] for item in response.data["results"]]


@pytest.mark.parametrize("value, expected", [("true", {"done"}), ("false", {"open", "incoming"})])
def test_filter_by_completion(client_for, author, tasks, value, expected):
    ids = list_ids(client_for(author), is_completed=value)

    assert set(ids) == {tasks[name].pk for name in expected}


def test_filter_by_assignee(client_for, author, assignee, tasks):
    assert list_ids(client_for(author), assignee=assignee.pk) == [tasks["open"].pk]


def test_filter_by_author(client_for, author, stranger, tasks):
    assert list_ids(client_for(author), author=stranger.pk) == [tasks["incoming"].pk]


def test_filters_do_not_widen_visibility(client_for, author, assignee, stranger, tasks):
    Task.objects.create(title="Foreign", author=stranger, assignee=assignee)

    assert list_ids(client_for(author), author=stranger.pk) == [tasks["incoming"].pk]


def test_search_in_title_and_description(client_for, author, tasks):
    client = client_for(author)

    assert list_ids(client, search="login") == [tasks["open"].pk]
    assert list_ids(client, search="reference") == [tasks["done"].pk]


def test_ordering_by_title(client_for, author, tasks):
    ids = list_ids(client_for(author), ordering="title")

    assert ids == [tasks["open"].pk, tasks["incoming"].pk, tasks["done"].pk]


def test_equal_sort_keys_fall_back_to_newest_id(client_for, author):
    first = Task.objects.create(title="Same", author=author)
    second = Task.objects.create(title="Same", author=author)

    assert list_ids(client_for(author), ordering="title") == [second.pk, first.pk]


def test_default_ordering_is_newest_first(client_for, author, tasks):
    ids = list_ids(client_for(author))

    assert ids == [tasks["incoming"].pk, tasks["done"].pk, tasks["open"].pk]
