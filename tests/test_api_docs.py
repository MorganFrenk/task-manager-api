import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
@pytest.mark.parametrize("url_name", ["schema", "swagger-ui", "redoc"])
def test_docs_are_public(api_client, url_name):
    response = api_client.get(reverse(url_name))

    assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_schema_documents_every_endpoint(api_client):
    response = api_client.get(reverse("schema"), {"format": "json"})

    paths = response.json()["paths"]
    assert {
        "/api/auth/register/",
        "/api/auth/token/",
        "/api/users/",
        "/api/tasks/",
        "/api/tasks/{id}/complete/",
        "/api/tasks/{id}/reopen/",
        "/api/tasks/{task_pk}/comments/",
        "/api/tasks/{task_pk}/comments/{id}/",
    } <= paths.keys()


@pytest.fixture
def schema(api_client) -> dict:
    return api_client.get(reverse("schema"), {"format": "json"}).json()


def operations(schema: dict):
    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            yield path, method, operation


@pytest.mark.django_db
def test_every_operation_has_a_summary(schema):
    missing = [
        f"{method} {path}" for path, method, op in operations(schema) if not op.get("summary")
    ]

    assert missing == []


@pytest.mark.django_db
def test_error_responses_follow_access_rules(schema):
    task_update = schema["paths"]["/api/tasks/{id}/"]["patch"]["responses"]
    task_list = schema["paths"]["/api/tasks/"]["get"]["responses"]
    register = schema["paths"]["/api/auth/register/"]["post"]["responses"]

    assert {"200", "400", "401", "403", "404"} <= task_update.keys()
    assert "404" not in task_list
    assert "401" not in register
