import pytest
from django.urls import reverse
from rest_framework import status

from accounts.models import User
from tests.conftest import DEFAULT_PASSWORD


@pytest.mark.django_db
def test_register_creates_user_with_hashed_password(api_client):
    response = api_client.post(
        reverse("register"),
        {"username": "alice", "email": "alice@example.com", "password": DEFAULT_PASSWORD},
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert response.data == {
        "id": response.data["id"],
        "username": "alice",
        "email": "alice@example.com",
    }
    user = User.objects.get(username="alice")
    assert user.check_password(DEFAULT_PASSWORD)


@pytest.mark.django_db
def test_register_rejects_weak_password(api_client):
    response = api_client.post(
        reverse("register"),
        {"username": "alice", "email": "alice@example.com", "password": "12345"},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "non_field_errors" in response.data or "password" in response.data
    assert not User.objects.filter(username="alice").exists()


def test_register_rejects_duplicate_email(api_client, author):
    response = api_client.post(
        reverse("register"),
        {"username": "other", "email": author.email, "password": DEFAULT_PASSWORD},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "email" in response.data


def test_token_obtain_and_refresh(api_client, author):
    response = api_client.post(
        reverse("token-obtain"),
        {"username": author.username, "password": DEFAULT_PASSWORD},
    )
    assert response.status_code == status.HTTP_200_OK
    assert {"access", "refresh"} <= response.data.keys()

    refreshed = api_client.post(reverse("token-refresh"), {"refresh": response.data["refresh"]})
    assert refreshed.status_code == status.HTTP_200_OK
    assert "access" in refreshed.data


def test_jwt_grants_access(api_client, author):
    token = api_client.post(
        reverse("token-obtain"),
        {"username": author.username, "password": DEFAULT_PASSWORD},
    ).data["access"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    response = api_client.get(reverse("user-me"))

    assert response.status_code == status.HTTP_200_OK
    assert response.data["username"] == author.username


@pytest.mark.django_db
def test_anonymous_request_is_rejected_with_401(api_client):
    response = api_client.get(reverse("user-list"))

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_user_list_exposes_only_public_fields_of_active_users(client_for, author, make_user):
    make_user(username="inactive", is_active=False)

    response = client_for(author).get(reverse("user-list"))

    assert response.status_code == status.HTTP_200_OK
    usernames = [user["username"] for user in response.data["results"]]
    assert "inactive" not in usernames
    assert set(response.data["results"][0]) == {"id", "username"}


def test_user_list_search_by_username(client_for, author, make_user):
    make_user(username="bob")

    response = client_for(author).get(reverse("user-list"), {"search": "bo"})

    assert [user["username"] for user in response.data["results"]] == ["bob"]


def test_me_returns_own_profile(client_for, author):
    response = client_for(author).get(reverse("user-me"))

    assert response.data == {
        "id": author.id,
        "username": author.username,
        "email": author.email,
        "first_name": "",
        "last_name": "",
    }
