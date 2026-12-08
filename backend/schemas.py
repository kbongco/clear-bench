from datetime import date, datetime, timezone
from enum import Enum
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class Scientist(BaseModel):
    id: int
    name: str
    department: str
    email: str
    manager_id: Optional[int] = None

    model_config = {"from_attributes": True}


class LabTech(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


class ScientistSummary(BaseModel):
    id: int
    name: str
    department: Optional[str] = None

    model_config = {"from_attributes": True}


# --------------------
# Sample Schemas
# --------------------
class NewSample(BaseModel):
    name: str
    sample_type: Optional[str] = None
    test_start: Optional[date] = None
    test_duration: Optional[str] = None
    test_types: List[str] = Field(min_length=1)
    totalBottles: int = 1
    temperature: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    manufacture_date: Optional[date] = None
    expiry_date: Optional[date] = None
    storage_instructions: Optional[str] = None


class Sample(BaseModel):
    id: int
    name: str
    scientist_id: int
    lab_tech_id: Optional[int] = None
    sample_type: Optional[str] = None
    test_status: Optional[str] = "pending"
    test_start: Optional[date] = None
    test_types: List[str] = Field(default_factory=list)
    due_date: Optional[date] = None
    test_duration: Optional[str] = None
    out_of_spec: Optional[bool] = False
    totalBottles: int = 1
    temperature: List[str] = Field(default_factory=list)  # ✅ JSON list
    notes: Optional[str] = None
    manufacture_date: Optional[date] = None
    expiry_date: Optional[date] = None
    storage_instructions: Optional[str] = None

    model_config = {"from_attributes": True}


class SampleCreateResponse(BaseModel):
    message: str
    sample: Sample


class CertificateSummary(BaseModel):
    id: int
    number: str
    revision: int
    status: str
    issued_at: datetime

    model_config = {"from_attributes": True}


class SampleStatus(str, Enum):
    pending = "pending"
    in_progress = "in_progress"
    rejected = "rejected"
    completed = "completed"
    reviewed = "reviewed"
    archived = "archived"


class SamplesResponse(BaseModel):
    total: int
    samples: List[Sample]


class SampleWithOwner(Sample):
    scientist: ScientistSummary


class AllSamplesResponse(BaseModel):
    total: int
    samples: List[SampleWithOwner]


# --------------------
# Result & Test Results
# --------------------
class TestResultBase(BaseModel):
    parameter_name: str
    measured_value: Optional[float] = None
    unit: Optional[str] = None
    expected_range_min: Optional[float] = None
    expected_range_max: Optional[float] = None
    specification_limit: Optional[float] = None
    is_within_spec: bool
    notes: Optional[str] = None
    passed: Optional[bool] = None
    test_type: Optional[str] = None
    condition: Optional[str] = None


class TestResultCreate(TestResultBase):
    pass


class TestResult(TestResultBase):
    id: int
    result_id: int

    model_config = {"from_attributes": True}


class ResultBase(BaseModel):
    sample_id: int
    test_completed_date: Optional[datetime] = None
    tested_by: Optional[int] = None
    reviewed_by: Optional[int] = None
    reviewed_date: Optional[datetime] = None
    overall_status: str
    is_out_of_spec: bool
    test_method: Optional[str] = None
    instrument_used: Optional[str] = None
    batch_number: Optional[str] = None
    analyst_comments: Optional[str] = None
    reviewer_comments: Optional[str] = None
    raw_data_file_path: Optional[str] = None


class ResultCreate(ResultBase):
    test_results: List[TestResultCreate] = Field(default_factory=list)


class Result(ResultBase):
    id: int
    created_at: datetime
    updated_at: datetime
    test_results: List[TestResult] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class AuditEvent(BaseModel):
    id: int
    action: str
    actor_role: str
    actor_id: int
    actor_name: str
    from_status: Optional[str] = None
    to_status: Optional[str] = None
    note: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("created_at")
    @classmethod
    def assume_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class SampleDetail(SampleWithOwner):
    lab_tech: Optional[LabTech] = None
    results: List[Result] = Field(default_factory=list)
    events: List[AuditEvent] = Field(default_factory=list)
    certificates: List[CertificateSummary] = []


class RejectSample(BaseModel):
    model_config = {"str_strip_whitespace": True}
    reason: str = Field(min_length=1)


class ProductSpec(BaseModel):
    id: int
    sample_type: str
    test_type: str
    parameter_name: str
    kind: Literal["numeric", "pass_fail"]
    unit: Optional[str] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None

    model_config = {"from_attributes": True}


class ResultValue(BaseModel):
    test_type: str
    condition: str
    measured_value: Optional[float] = None
    passed: Optional[bool] = None


class EnterResults(BaseModel):
    model_config = {"str_strip_whitespace": True}
    test_method: Optional[str] = None
    instrument_used: Optional[str] = None
    batch_number: Optional[str] = None
    analyst_comments: Optional[str] = None
    values: List[ResultValue] = Field(min_length=1)


class LoginRequest(BaseModel):
    email: str
    password: str


class CurrentUser(BaseModel):
    role: Literal["scientist", "labtech"]
    id: int
    name: str


class CertificateOut(BaseModel):
    id: int
    sample_id: int
    number: str
    revision: int
    status: str
    issued_at: datetime
    issued_by_id: int
    reason: Optional[str] = None
    snapshot: dict

    model_config = {"from_attributes": True}


class ReissueRequest(BaseModel):
    reason: str = Field(min_length=1)
