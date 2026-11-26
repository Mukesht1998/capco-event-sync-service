import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_check(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_list_meetings(client):
    response = client.get("/api/meetings")

    assert response.status_code == 200
    assert len(response.json()) == 24


def test_get_meeting(client):
    response = client.get(
        "/api/meetings/meeting-CRM-1002"
    )

    assert response.status_code == 200
    assert response.json()["fields"]["location"]["conflict"]


def test_meeting_not_found(client):
    response = client.get("/api/meetings/invalid-id")

    assert response.status_code == 404


def test_summary(client):
    response = client.get("/api/summary")

    assert response.status_code == 200

    data = response.json()

    assert data["total_source_records"] == 42
    assert data["total_meetings"] == 24
    assert data["merged_meetings"] == 17
    assert data["crm_only"] == 3
    assert data["calendar_only"] == 4
    assert data["likely_duplicates"] == 1