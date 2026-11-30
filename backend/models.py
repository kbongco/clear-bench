from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship
from sqlalchemy.types import JSON

from database import Base


# ---------------------
# Scientist Model
# ---------------------
class Scientist(Base):
    __tablename__ = "scientists"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    department = Column(String, nullable=True)
    email = Column(String, unique=True, nullable=False)
    manager_id = Column(Integer, ForeignKey("scientists.id"), nullable=True)

    samples = relationship("Sample", back_populates="scientist")


# ---------------------
# LabTech Model
# ---------------------
class LabTech(Base):
    __tablename__ = "lab_techs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)

    samples = relationship("Sample", back_populates="lab_tech")


# ---------------------
# Sample Model
# ---------------------
class Sample(Base):
    __tablename__ = "samples"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    scientist_id = Column(Integer, ForeignKey("scientists.id"), nullable=False)
    lab_tech_id = Column(Integer, ForeignKey("lab_techs.id"), nullable=True)
    sample_type = Column(String, nullable=True)
    test_status = Column(String, default="pending")
    test_start = Column(Date, nullable=True)
    test_types = Column(JSON, default=list)
    due_date = Column(Date, nullable=True)
    test_duration = Column(String, nullable=True)
    out_of_spec = Column(Boolean, default=False)
    totalBottles = Column(Integer, default=1)
    temperature = Column(JSON, default=list)
    notes = Column(Text, nullable=True)
    scientist = relationship("Scientist", back_populates="samples")
    lab_tech = relationship("LabTech", back_populates="samples")
    results = relationship("Result", back_populates="sample")
    events = relationship(
        "AuditEvent",
        back_populates="sample",
        order_by="AuditEvent.created_at.desc(),AuditEvent.id.desc()",
    )
    manufacture_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    storage_instructions = Column(Text, nullable=True)

    certificates = relationship(
        "Certificate", back_populates="sample", order_by="Certificate.revision"
    )


# ---------------------
# Result Model
# ---------------------
class Result(Base):
    __tablename__ = "results"

    id = Column(Integer, primary_key=True, index=True)
    sample_id = Column(Integer, ForeignKey("samples.id"), nullable=False)

    # Datetime fields
    test_completed_date = Column(DateTime, nullable=True)
    reviewed_date = Column(DateTime, nullable=True)

    tested_by = Column(Integer, ForeignKey("lab_techs.id"), nullable=True)
    reviewed_by = Column(Integer, ForeignKey("scientists.id"), nullable=True)

    overall_status = Column(String, nullable=False)
    is_out_of_spec = Column(Boolean, default=False)

    test_method = Column(String, nullable=True)
    instrument_used = Column(String, nullable=True)
    batch_number = Column(String, nullable=True)

    analyst_comments = Column(Text, nullable=True)
    reviewer_comments = Column(Text, nullable=True)

    raw_data_file_path = Column(String, nullable=True)

    # ✅ NEW TIMESTAMPS
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    sample = relationship("Sample", back_populates="results")
    test_results = relationship("TestResult", back_populates="result", order_by="TestResult.id")


# ---------------------
# TestResult Model
# ---------------------
class TestResult(Base):
    __tablename__ = "test_results"

    id = Column(Integer, primary_key=True, index=True)
    result_id = Column(Integer, ForeignKey("results.id"), nullable=False)
    parameter_name = Column(String, nullable=False)
    measured_value = Column(Float, nullable=True)
    passed = Column(Boolean, nullable=True)
    test_type = Column(String, nullable=True)
    condition = Column(String, nullable=True)
    unit = Column(String, nullable=True)
    expected_range_min = Column(Float, nullable=True)
    expected_range_max = Column(Float, nullable=True)
    specification_limit = Column(Float, nullable=True)
    is_within_spec = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)

    result = relationship("Result", back_populates="test_results")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True, index=True)
    sample_id = Column(Integer, ForeignKey("samples.id"), nullable=False)
    action = Column(String, nullable=False)  # "submitted", "approved", ...
    actor_role = Column(String, nullable=False)  # "scientist" or "lab_tech"
    actor_id = Column(Integer, nullable=False)
    actor_name = Column(String, nullable=False)
    from_status = Column(String, nullable=True)  # None for "submitted": there was no status before
    to_status = Column(String, nullable=True)
    note = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    sample = relationship("Sample", back_populates="events")


class ProductSpec(Base):
    __tablename__ = "product_specs"
    __table_args__ = (
        UniqueConstraint("sample_type", "test_type", name="uq_spec_sample_type_test_type"),
    )
    id = Column(Integer, primary_key=True, index=True)
    sample_type = Column(String, nullable=False)
    test_type = Column(String, nullable=False)
    parameter_name = Column(String, nullable=False)
    kind = Column(String, nullable=False)
    unit = Column(String, nullable=True)
    min_value = Column(Float, nullable=True)
    max_value = Column(Float, nullable=True)


class User(Base):
    """A login. Each user is exactly one scientist or one lab tech."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "(role = 'scientist' AND scientist_id IS NOT NULL AND lab_tech_id IS NULL)"
            " OR (role = 'lab_tech' AND lab_tech_id IS NOT NULL AND scientist_id IS NULL)",
            name="ck_users_role_matches_link",
        ),
    )

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)
    scientist_id = Column(Integer, ForeignKey("scientists.id"), unique=True, nullable=True)
    lab_tech_id = Column(Integer, ForeignKey("lab_techs.id"), unique=True, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    scientist = relationship("Scientist")
    lab_tech = relationship("LabTech")


class Certificate(Base):
    __tablename__ = "certificates"

    id = Column(Integer, primary_key=True, index=True)
    sample_id = Column(Integer, ForeignKey("samples.id"), nullable=False)
    number = Column(String, unique=True, nullable=False)
    revision = Column(Integer, nullable=False, default=0)
    status = Column(String, nullable=False, default="issued")
    issued_at = Column(DateTime, server_default=func.now(), nullable=False)
    issued_by_id = Column(Integer, ForeignKey("lab_techs.id"), nullable=False)
    reason = Column(Text, nullable=True)
    snapshot = Column(JSON, nullable=False)

    sample = relationship("Sample", back_populates="certificates")
    issued_by = relationship("LabTech")
