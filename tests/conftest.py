"""Shared fixtures: users and tasks for API and model tests."""

import itertools

import pytest
from rest_framework.test import APIClient

from accounts.models import User
from tasks.models import Comment, Task

DEFAULT_PASSWORD = "Str0ng-pass-phrase"

_user_numbers = itertools.count(1)


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def client_for():
    """Build an API client authenticated as the given user."""

    def factory(user: User) -> APIClient:
        client = APIClient()
        client.force_authenticate(user)
        return client

    return factory


@pytest.fixture
def make_user(db):
    """Create a user with a unique username and email."""

    def factory(**fields) -> User:
        number = next(_user_numbers)
        fields.setdefault("username", f"user{number}")
        fields.setdefault("email", f"user{number}@example.com")
        return User.objects.create_user(password=DEFAULT_PASSWORD, **fields)

    return factory


@pytest.fixture
def author(make_user) -> User:
    return make_user(username="author")


@pytest.fixture
def assignee(make_user) -> User:
    return make_user(username="assignee")


@pytest.fixture
def stranger(make_user) -> User:
    return make_user(username="stranger")


@pytest.fixture
def task(author, assignee) -> Task:
    return Task.objects.create(
        title="Write the report",
        description="Quarterly numbers",
        author=author,
        assignee=assignee,
    )


@pytest.fixture
def comment(task, assignee) -> Comment:
    return Comment.objects.create(task=task, author=assignee, text="On it")
