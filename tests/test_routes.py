import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_index_page():
    response = client.get("/")
    assert response.status_code == 200
    assert b"Budget Truck Search" in response.content


def test_search_valid_request():
    response = client.post("/api/search", json={
        "pick_up_location": "90210",
        "return_to_same_location": True,
        "pickup_date": "2024-12-01",
        "pickup_time": "10:00 AM",
        "email": "test@example.com"
    })
    assert response.status_code == 200
    data = response.json()
    assert "success" in data
    assert "listings" in data


def test_search_invalid_email():
    response = client.post("/api/search", json={
        "pick_up_location": "90210",
        "return_to_same_location": True,
        "pickup_date": "2024-12-01",
        "pickup_time": "10:00 AM",
        "email": "invalid-email"
    })
    assert response.status_code == 422


def test_search_missing_drop_off():
    response = client.post("/api/search", json={
        "pick_up_location": "90210",
        "return_to_same_location": False,
        "drop_off_location": None,
        "pickup_date": "2024-12-01",
        "pickup_time": "10:00 AM",
        "email": "test@example.com"
    })
    assert response.status_code == 422
