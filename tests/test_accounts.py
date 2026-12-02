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
    assert "password" in response.data
    assert not User.objects.filter(username="alice").exists()


def test_register_rejects_duplicate_email(api_client, author):
    response = api_client.post(
        reverse("register"),
        {"username": "other", "email": author.email, "password": DEFAULT_PASSWORD},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "email" in response.data


def test_register_rejects_email_differing_only_in_case(api_client, author):
    response = api_client.post(
        reverse("register"),
        {"username": "other", "email": author.email.upper(), "password": DEFAULT_PASSWORD},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "email" in response.data


@pytest.mark.django_db
def test_register_stores_email_in_lower_case(api_client):
    api_client.post(
        reverse("register"),
        {"username": "alice", "email": "Alice@Example.com", "password": DEFAULT_PASSWORD},
    )

    assert User.objects.get(username="alice").email == "alice@example.com"


def test_admin_creates_users_with_distinct_emails(client, make_user):
    admin_user = make_user(is_staff=True, is_superuser=True)
    client.force_login(admin_user)
    url = reverse("admin:accounts_user_add")

    for number in (1, 2):
        client.post(
            url,
            {
                "username": f"staff{number}",
                "email": f"staff{number}@example.com",
                "usable_password": "true",
                "password1": DEFAULT_PASSWORD,
                "password2": DEFAULT_PASSWORD,
            },
        )

    assert User.objects.filter(username__in=["staff1", "staff2"]).count() == 2


def test_admin_rejects_duplicate_email_without_server_error(client, make_user, author):
    admin_user = make_user(is_staff=True, is_superuser=True)
    client.force_login(admin_user)

    response = client.post(
        reverse("admin:accounts_user_add"),
        {
            "username": "copycat",
            "email": author.email.upper(),
            "usable_password": "true",
            "password1": DEFAULT_PASSWORD,
            "password2": DEFAULT_PASSWORD,
        },
    )

    assert response.status_code == 200  # form re-rendered with an error
    assert not User.objects.filter(username="copycat").exists()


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
