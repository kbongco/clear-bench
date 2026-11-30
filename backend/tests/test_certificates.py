from datetime import date

import pytest

from models import AuditEvent, Certificate, LabTech, Sample, Scientist

# Helpers


def sarah(db):
    return db.query(LabTech).filter_by(name="Sarah").one()


def alice(db):
    return db.query(Scientist).filter_by(name="Alice").one()


def make_completed(db, name="Yogurt", out_of_spec=False):
    sample = db.query(Sample).filter(Sample.name == name).first()

    assert sample is not None, f"Sample '{name}' not found"

    sample.test_status = "completed"
    sample.out_of_spec = out_of_spec
    db.commit()
    db.refresh(sample)

    return sample


def issue_certificate(client, sample_id):
    return client.post(f"/samples/{sample_id}/certificates")


def certificate_count(db):
    return db.query(Certificate).count()


# Who can issue


def test_lab_tech_can_issue_certificate_for_completed_sample(client, db, sample_data, login_as):
    sample = make_completed(db)
    login_as(sarah(db))

    response = issue_certificate(client, sample.id)

    assert response.status_code == 200
    data = response.json()
    assert data["number"] == f"COA-{date.today().year}-0001-R0"
    assert data["revision"] == 0
    assert data["status"] == "issued"


def test_scientist_cannot_issue_certificate(client, db, sample_data, login_as):
    sample = make_completed(db)
    login_as(alice(db))

    response = issue_certificate(client, sample.id)

    assert response.status_code == 403
    assert certificate_count(db) == 0


def test_logged_out_user_cannot_issue_certificate(client, db, sample_data):
    sample = make_completed(db)

    response = issue_certificate(client, sample.id)

    assert response.status_code == 401
    assert certificate_count(db) == 0


# When it can be issued


@pytest.mark.parametrize("status", ["pending", "in_progress"])
def test_unfinished_sample_cannot_be_issued(client, db, sample_data, login_as, status):
    sample = db.query(Sample).filter_by(name="Yogurt").one()
    sample.test_status = status
    db.commit()
    login_as(sarah(db))

    response = issue_certificate(client, sample.id)

    assert response.status_code == 400
    assert certificate_count(db) == 0


def test_unknown_sample_returns_404(client, db, sample_data, login_as):
    login_as(sarah(db))

    response = issue_certificate(client, 999999)

    assert response.status_code == 404


def test_second_certificate_issue_returns_409_with_existing_number(
    client, db, sample_data, login_as
):
    sample = make_completed(db)
    login_as(sarah(db))

    first_response = issue_certificate(client, sample.id)
    assert first_response.status_code == 200
    first_number = first_response.json()["number"]

    second_response = issue_certificate(client, sample.id)

    assert second_response.status_code == 409
    assert first_number in second_response.json()["detail"]
    assert certificate_count(db) == 1


# What it records


def test_certificate_numbers_increment_for_different_samples(client, db, sample_data, login_as):
    first_sample = make_completed(db, name="Yogurt")
    second_sample = make_completed(db, name="Lotion")
    login_as(sarah(db))

    first_response = issue_certificate(client, first_sample.id)
    second_response = issue_certificate(client, second_sample.id)

    year = date.today().year
    assert first_response.json()["number"] == f"COA-{year}-0001-R0"
    assert second_response.json()["number"] == f"COA-{year}-0002-R0"


@pytest.mark.parametrize(
    ("out_of_spec", "expected_conclusion"),
    [(True, "Does not conform"), (False, "Conforms")],
)
def test_certificate_conclusion_follows_out_of_spec(
    client, db, sample_data, login_as, out_of_spec, expected_conclusion
):
    sample = make_completed(db, out_of_spec=out_of_spec)
    login_as(sarah(db))

    response = issue_certificate(client, sample.id)

    assert response.status_code == 200
    assert response.json()["snapshot"]["conclusion"] == expected_conclusion


def test_certificate_snapshot_copies_sample_fields(client, db, sample_data, login_as):
    sample = make_completed(db)
    sample.manufacture_date = date(2026, 1, 15)
    sample.expiry_date = date(2026, 7, 15)
    sample.storage_instructions = "Store refrigerated at 2-8°C"
    db.commit()
    login_as(sarah(db))

    response = issue_certificate(client, sample.id)

    assert response.status_code == 200
    snapshot_sample = response.json()["snapshot"]["sample"]
    assert snapshot_sample["manufacture_date"] == "2026-01-15"
    assert snapshot_sample["expiry_date"] == "2026-07-15"
    assert snapshot_sample["storage_instructions"] == "Store refrigerated at 2-8°C"


def test_certificate_issue_writes_audit_event(client, db, sample_data, login_as):
    sample = make_completed(db)
    lab_tech = sarah(db)
    login_as(lab_tech)

    response = issue_certificate(client, sample.id)

    assert response.status_code == 200
    event = (
        db.query(AuditEvent)
        .filter(AuditEvent.sample_id == sample.id)
        .order_by(AuditEvent.id.desc())
        .first()
    )
    assert event is not None
    assert event.action == "certificate_issued"
    assert event.actor_name == lab_tech.name
    assert event.note == response.json()["number"]


def test_issued_by_id_comes_from_logged_in_user(client, db, sample_data, login_as):
    sample = make_completed(db)
    lab_tech = sarah(db)
    login_as(lab_tech)

    response = issue_certificate(client, sample.id)

    assert response.status_code == 200
    certificate = db.query(Certificate).filter(Certificate.sample_id == sample.id).one()
    assert certificate.issued_by_id == lab_tech.id
