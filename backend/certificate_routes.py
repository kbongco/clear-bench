from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import models
from auth_routes import get_current_user, require_role
from database import get_db
from schemas import CertificateOut, ReissueRequest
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

@router.post("/certificates/{certificate_id}/reissue", response_model=CertificateOut)
def reissue_certificate(
    certificate_id: int,
    body: ReissueRequest,
    user: models.User = Depends(require_role("lab_tech")),
    db: Session = Depends(get_db),
):
    old = db.query(models.Certificate).filter(models.Certificate.id == certificate_id).first()
    if not old:
        raise HTTPException(status_code=404, detail="Certificate not found")
    if old.status != "issued":
        raise HTTPException(status_code=409, detail=f"{old.number} was already superseded")

    reason = body.reason.strip()
    if not reason:
        raise HTTPException(status_code=422, detail="A reason is required to reissue")

    base = old.number.rsplit("-R", 1)[0]          # "COA-2026-0001-R0" → "COA-2026-0001"
    revision = old.revision + 1
    lab_tech = user.lab_tech

    old.status = "superseded"
    new = models.Certificate(
        sample=old.sample,
        number=f"{base}-R{revision}",
        revision=revision,
        issued_by=lab_tech,
        reason=reason,
        snapshot=build_snapshot(old.sample),
    )
    db.add(new)
    log_event(
        db,
        old.sample,
        action="certificate_reissued",
        actor_role="lab_tech",
        actor_id=lab_tech.id,
        actor_name=lab_tech.name,
        note=f"{old.number} → {new.number}: {reason}",
    )
    db.commit()
    db.refresh(new)
    return new