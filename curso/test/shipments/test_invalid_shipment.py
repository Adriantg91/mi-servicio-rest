from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def test_rejects_empty_recipient() -> None:
    response = client.post(
        "/v1/shipments",
        json={
            "recipient_name": "",
            "destination_address": "Madrid",
            "package_description": "Box",
        },
    )

    assert response.status_code == 422
