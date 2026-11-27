from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def test_create_shipment_endpoint() -> None:
    response = client.post(
        "/v1/shipments",
        json={
            "recipient_name": "Ana Perez",
            "destination_address": "Madrid",
            "package_description": "Box",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["recipient_name"] == "Ana Perez"
    assert body["status"] == "created"
    assert body["id"]


def test_list_shipments_endpoint() -> None:
    created = client.post(
        "/v1/shipments",
        json={
            "recipient_name": "Luis Ruiz",
            "destination_address": "Barcelona",
            "package_description": "Envelope",
        },
    )

    response = client.get("/v1/shipments")

    assert created.status_code == 201
    assert response.status_code == 200
    assert any(shipment["recipient_name"] == "Luis Ruiz" for shipment in response.json())


def test_cancel_shipment_endpoint() -> None:
    created = client.post(
        "/v1/shipments",
        json={
            "recipient_name": "Maria Lopez",
            "destination_address": "Sevilla",
            "package_description": "Package",
        },
    )
    shipment_id = created.json()["id"]

    response = client.patch(f"/v1/shipments/{shipment_id}/cancel")

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
