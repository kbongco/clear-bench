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
