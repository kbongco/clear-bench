from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import models
from auth_routes import get_current_user, require_role
from database import get_db
from schemas import CertificateOut
from utils.audit import log_event
from utils.certificates import build_snapshot

router = APIRouter(tags=["certificates"])


def next_number(db: Session) -> str:
    """COA-<year>-<sequence>-R0, counting this year's first issues."""
    year = datetime.now().year
    first_issues = (
        db.query(models.Certificate)
        .filter(models.Certificate.revision == 0)
        .filter(models.Certificate.number.like(f"COA-{year}-%"))
        .count()
    )
    return f"COA-{year}-{first_issues + 1:04d}-R0"


@router.post("/samples/{sample_id}/certificates", response_model=CertificateOut)
def issue_certificate(
    sample_id: int,
    user: models.User = Depends(require_role("lab_tech")),
    db: Session = Depends(get_db),
):
    sample = db.query(models.Sample).filter(models.Sample.id == sample_id).first()
    if not sample:
        raise HTTPException(status_code=404, detail="Sample not found")
    if sample.test_status != "completed":
        raise HTTPException(status_code=400, detail="Only completed samples can get a certificate")

    already = (
        db.query(models.Certificate)
        .filter(models.Certificate.sample_id == sample.id, models.Certificate.status == "issued")
        .first()
    )
    if already:
        raise HTTPException(
            status_code=409, detail=f"Already issued as {already.number}; reissue it instead"
        )

    lab_tech = user.lab_tech
    certificate = models.Certificate(
        sample=sample,
        number=next_number(db),
        issued_by=lab_tech,
        snapshot=build_snapshot(sample),
    )
    db.add(certificate)
    log_event(
        db,
        sample,
        action="certificate_issued",
        actor_role="lab_tech",
        actor_id=lab_tech.id,
        actor_name=lab_tech.name,
        note=certificate.number,
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409, detail="Another certificate was issued at the same moment; try again"
        )
    db.refresh(certificate)
    return certificate


@router.get("/certificates/{certificate_id}", response_model=CertificateOut)
def get_certificate(
    certificate_id: int,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    certificate = (
        db.query(models.Certificate).filter(models.Certificate.id == certificate_id).first()
    )
    if not certificate:
        raise HTTPException(status_code=404, detail="Certificate not found")
    return certificate


def get_certificate(client, certificate_id):
    return client.get(f"/certificates/{certificate_id}")


def test_issuer_can_read_issued_certificate(client, db, sample_data, login_as):
    sarah = sample_data["sarah"]
    sample = make_completed(db)

    login_as(sarah)

    issue_response = issue_certificate(client, sample.id)

    assert issue_response.status_code == 200

    issued_data = issue_response.json()
    certificate_id = issued_data["id"]

    response = get_certificate(client, certificate_id)

    assert response.status_code == 200
    assert response.json()["number"] == issued_data["number"]
    assert response.json()["snapshot"] == issued_data["snapshot"]


def test_scientist_can_read_certificate(client, db, sample_data, login_as):
    sarah = sample_data["sarah"]
    sample = make_completed(db)

    login_as(sarah)

    issue_response = issue_certificate(client, sample.id)

    assert issue_response.status_code == 200

    certificate_id = issue_response.json()["id"]

    # Switch from Sarah (lab tech) to Alice (scientist)
    login_as(alice(db))

    response = get_certificate(client, certificate_id)

    assert response.status_code == 200
    assert response.json()["number"] == issue_response.json()["number"]
    assert response.json()["snapshot"] == issue_response.json()["snapshot"]


def test_logged_out_user_cannot_read_certificate(client, db, sample_data, login_as):
    sarah = sample_data["sarah"]
    sample = make_completed(db)

    login_as(sarah)

    issue_response = issue_certificate(client, sample.id)

    assert issue_response.status_code == 200

    certificate_id = issue_response.json()["id"]

    # Remove authentication overrides
    app.dependency_overrides.clear()

    response = get_certificate(client, certificate_id)

    assert response.status_code == 401


def test_unknown_certificate_returns_404(client, sample_data, login_as):
    sarah = sample_data["sarah"]

    login_as(sarah)

    response = get_certificate(client, 999999)

    assert response.status_code == 404


def test_sample_detail_lists_issued_certificate(client, db, sample_data, login_as):
    sarah = sample_data["sarah"]
    sample = make_completed(db)

    login_as(sarah)

    # Before issuing: no certificates
    before_response = client.get(f"/samples/{sample.id}")

    assert before_response.status_code == 200
    assert before_response.json()["certificates"] == []

    # Issue certificate
    issue_response = issue_certificate(client, sample.id)

    assert issue_response.status_code == 200

    issued_data = issue_response.json()

    # After issuing: certificate appears in sample detail
    after_response = client.get(f"/samples/{sample.id}")

    assert after_response.status_code == 200

    certificates = after_response.json()["certificates"]

    assert len(certificates) == 1
    assert certificates[0]["number"] == issued_data["number"]
    assert certificates[0]["status"] == "issued"
