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
