from datetime import date

import pytest

from main import app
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


def fetch_certificate(client, certificate_id):
    return client.get(f"/certificates/{certificate_id}")


def reissue_certificate(client, certificate_id, reason="Corrected test results"):
    return client.post(
        f"/certificates/{certificate_id}/reissue",
        json={"reason": reason},
    )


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


# Reading certificates


def test_issuer_can_read_issued_certificate(client, db, sample_data, login_as):
    sample = make_completed(db)
    login_as(sarah(db))

    issue_response = issue_certificate(client, sample.id)
    assert issue_response.status_code == 200
    issued_data = issue_response.json()

    response = fetch_certificate(client, issued_data["id"])

    assert response.status_code == 200
    assert response.json()["number"] == issued_data["number"]
    assert response.json()["snapshot"] == issued_data["snapshot"]


def test_scientist_can_read_certificate(client, db, sample_data, login_as):
    sample = make_completed(db)
    login_as(sarah(db))

    issue_response = issue_certificate(client, sample.id)
    assert issue_response.status_code == 200
    certificate_id = issue_response.json()["id"]

    # Switch from Sarah (lab tech) to Alice (scientist)
    login_as(alice(db))

    response = fetch_certificate(client, certificate_id)

    assert response.status_code == 200
    assert response.json()["number"] == issue_response.json()["number"]
    assert response.json()["snapshot"] == issue_response.json()["snapshot"]


def test_logged_out_user_cannot_read_certificate(client, db, sample_data, login_as):
    sample = make_completed(db)
    login_as(sarah(db))

    issue_response = issue_certificate(client, sample.id)
    assert issue_response.status_code == 200
    certificate_id = issue_response.json()["id"]

    # Remove the login override
    app.dependency_overrides.clear()

    response = fetch_certificate(client, certificate_id)

    assert response.status_code == 401


def test_unknown_certificate_returns_404(client, db, sample_data, login_as):
    login_as(sarah(db))

    response = fetch_certificate(client, 999999)

    assert response.status_code == 404


def test_sample_detail_lists_issued_certificate(client, db, sample_data, login_as):
    sample = make_completed(db)
    login_as(sarah(db))

    # Before issuing: no certificates
    before_response = client.get(f"/samples/{sample.id}")
    assert before_response.status_code == 200
    assert before_response.json()["certificates"] == []

    issue_response = issue_certificate(client, sample.id)
    assert issue_response.status_code == 200
    issued_data = issue_response.json()

    # After issuing: the certificate appears in the sample detail
    after_response = client.get(f"/samples/{sample.id}")
    assert after_response.status_code == 200
    certificates = after_response.json()["certificates"]

    assert len(certificates) == 1
    assert certificates[0]["number"] == issued_data["number"]
    assert certificates[0]["status"] == "issued"


# Reissue certificates


def test_reissue_creates_revision_1(client, db, sample_data, login_as):
    sample = make_completed(db)
    login_as(sarah(db))

    first_response = issue_certificate(client, sample.id)
    assert first_response.status_code == 200
    r0_id = first_response.json()["id"]

    response = reissue_certificate(client, r0_id, reason="Corrected test results")

    assert response.status_code == 200
    data = response.json()
    assert data["number"].endswith("-R1")
    assert data["revision"] == 1
    assert data["status"] == "issued"
    assert data["reason"] == "Corrected test results"


def test_reissue_supersedes_old_certificate_without_changing_snapshot(
    client, db, sample_data, login_as
):
    sample = make_completed(db)
    login_as(sarah(db))

    first_response = issue_certificate(client, sample.id)
    assert first_response.status_code == 200
    r0_data = first_response.json()
    r0_id = r0_data["id"]
    original_snapshot = r0_data["snapshot"]

    response = reissue_certificate(client, r0_id)
    assert response.status_code == 200

    old_response = fetch_certificate(client, r0_id)

    assert old_response.status_code == 200
    assert old_response.json()["status"] == "superseded"
    assert old_response.json()["snapshot"] == original_snapshot


def test_sample_has_exactly_one_issued_certificate_after_reissue(
    client, db, sample_data, login_as
):
    sample = make_completed(db)
    login_as(sarah(db))

    first_response = issue_certificate(client, sample.id)
    assert first_response.status_code == 200

    response = reissue_certificate(client, first_response.json()["id"])
    assert response.status_code == 200

    detail_response = client.get(f"/samples/{sample.id}")
    assert detail_response.status_code == 200
    certificates = detail_response.json()["certificates"]

    assert len(certificates) == 2
    assert sum(certificate["status"] == "issued" for certificate in certificates) == 1


@pytest.mark.parametrize("payload", [{}, {"reason": ""}, {"reason": "   "}])
def test_reissue_requires_a_reason(client, db, sample_data, login_as, payload):
    sample = make_completed(db)
    login_as(sarah(db))

    first_response = issue_certificate(client, sample.id)
    assert first_response.status_code == 200
    r0_id = first_response.json()["id"]

    response = client.post(f"/certificates/{r0_id}/reissue", json=payload)

    assert response.status_code == 422

    # The original certificate should remain the only issued certificate.
    certificates = db.query(Certificate).filter(Certificate.sample_id == sample.id).all()
    assert len(certificates) == 1
    assert certificates[0].status == "issued"


def test_cannot_reissue_an_already_superseded_certificate(client, db, sample_data, login_as):
    sample = make_completed(db)
    login_as(sarah(db))

    first_response = issue_certificate(client, sample.id)
    assert first_response.status_code == 200
    r0_id = first_response.json()["id"]

    first_reissue = reissue_certificate(client, r0_id)
    assert first_reissue.status_code == 200

    second_reissue = reissue_certificate(client, r0_id)

    assert second_reissue.status_code == 409


def test_scientist_cannot_reissue_certificate(client, db, sample_data, login_as):
    sample = make_completed(db)
    login_as(sarah(db))

    first_response = issue_certificate(client, sample.id)
    assert first_response.status_code == 200
    r0_id = first_response.json()["id"]

    # Switch from Sarah (lab tech) to Alice (scientist)
    login_as(alice(db))

    response = reissue_certificate(client, r0_id)

    assert response.status_code == 403


def test_reissue_unknown_certificate_returns_404(client, db, sample_data, login_as):
    login_as(sarah(db))

    response = reissue_certificate(client, 999999)

    assert response.status_code == 404


def test_reissue_writes_audit_event(client, db, sample_data, login_as):
    sample = make_completed(db)
    login_as(sarah(db))

    first_response = issue_certificate(client, sample.id)
    assert first_response.status_code == 200
    r0_number = first_response.json()["number"]
    r0_id = first_response.json()["id"]
    reason = "Corrected test results"

    response = reissue_certificate(client, r0_id, reason=reason)
    assert response.status_code == 200
    r1_number = response.json()["number"]

    event = (
        db.query(AuditEvent)
        .filter(AuditEvent.sample_id == sample.id)
        .order_by(AuditEvent.id.desc())
        .first()
    )

    assert event is not None
    assert event.action == "certificate_reissued"
    assert r0_number in event.note
    assert r1_number in event.note
    assert reason in event.note


def test_issued_certificate_snapshot_does_not_change_when_sample_is_edited(
    client, db, sample_data, login_as
):
    sample = make_completed(db, out_of_spec=False)
    sample.storage_instructions = "Original storage instructions"
    db.commit()
    login_as(sarah(db))

    issue_response = issue_certificate(client, sample.id)
    assert issue_response.status_code == 200
    issued_data = issue_response.json()
    certificate_id = issued_data["id"]
    original_snapshot = issued_data["snapshot"]

    assert original_snapshot["sample"]["storage_instructions"] == "Original storage instructions"
    assert original_snapshot["conclusion"] == "Conforms"

    # Change the sample AFTER issuing the certificate.
    sample.storage_instructions = "Changed later"
    sample.out_of_spec = True
    db.commit()

    response = fetch_certificate(client, certificate_id)

    assert response.status_code == 200
    snapshot = response.json()["snapshot"]
    assert snapshot["sample"]["storage_instructions"] == "Original storage instructions"
    assert snapshot["conclusion"] == "Conforms"
    assert snapshot == original_snapshot