import pytest

import models


@pytest.fixture(autouse=True)
def logged_in_as_alice(db, sample_data, login_as):
    alice = db.query(models.Scientist).filter(models.Scientist.name.contains("Alice")).first()
    login_as(alice)


def valid_payload(**overrides):
    payload = {
        "name": "Sample 001",
        "sample_type": "Stability",
        "test_start": "2026-10-01",
        "test_duration": "4-week",
        "totalBottles": 10,
        "temperature": ["25C"],
        "test_types": ["Appearance", "pH"],
        "notes": "Test sample",
    }
    payload.update(overrides)
    return payload


def test_create_sample_success(client):
    response = client.post("/samples", json=valid_payload())

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Sample created successfully"
    assert data["sample"]["name"] == "Sample 001"
    assert data["sample"]["test_types"] == ["Appearance", "pH"]
    assert data["sample"]["test_status"] == "pending"
    assert data["sample"]["due_date"] == "2026-10-29"


def test_create_sample_missing_name(client):
    payload = valid_payload()
    del payload["name"]

    response = client.post("/samples", json=payload)

    assert response.status_code == 422


def test_create_sample_bad_date(client):
    response = client.post("/samples", json=valid_payload(test_start="10/01/2026"))

    assert response.status_code == 422


def test_create_sample_empty_test_types(client):
    response = client.post("/samples", json=valid_payload(test_types=[]))

    assert response.status_code == 422


# CoA fields


def test_create_sample_with_coa_fields(client):
    response = client.post(
        "/samples",
        json=valid_payload(
            manufacture_date="2026-09-01",
            expiry_date="2027-09-01",
            storage_instructions="Store refrigerated at 2-8°C",
        ),
    )

    assert response.status_code == 200

    sample = response.json()["sample"]

    assert sample["manufacture_date"] == "2026-09-01"
    assert sample["expiry_date"] == "2027-09-01"
    assert sample["storage_instructions"] == "Store refrigerated at 2-8°C"


def test_create_sample_without_coa_fields(client):
    response = client.post("/samples", json=valid_payload())

    assert response.status_code == 200

    sample = response.json()["sample"]

    assert sample["manufacture_date"] is None
    assert sample["expiry_date"] is None
    assert sample["storage_instructions"] is None


def test_get_sample_includes_coa_fields(client):
    create_response = client.post(
        "/samples",
        json=valid_payload(
            manufacture_date="2026-09-01",
            expiry_date="2027-09-01",
            storage_instructions="Store refrigerated at 2-8°C",
        ),
    )
    assert create_response.status_code == 200
    sample_id = create_response.json()["sample"]["id"]

    response = client.get(f"/samples/{sample_id}")

    assert response.status_code == 200

    sample = response.json()

    assert sample["manufacture_date"] == "2026-09-01"
    assert sample["expiry_date"] == "2027-09-01"
    assert sample["storage_instructions"] == "Store refrigerated at 2-8°C"


def test_create_sample_expiry_before_manufacture_date(client, db):
    response = client.post(
        "/samples",
        json=valid_payload(
            name="Invalid Date Sample",
            manufacture_date="2026-09-01",
            expiry_date="2026-08-01",
        ),
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Expiry date must be after manufacture date"

    # The invalid sample was not created
    db_sample = db.query(models.Sample).filter(models.Sample.name == "Invalid Date Sample").first()
    assert db_sample is None


def test_create_sample_invalid_manufacture_date(client):
    response = client.post("/samples", json=valid_payload(manufacture_date="banana"))

    assert response.status_code == 422
