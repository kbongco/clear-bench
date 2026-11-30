from datetime import date, datetime

import models

SNAPSHOT_VERSION = 1


def build_snapshot(sample: models.Sample) -> dict:
    """Everything printed on a certificate, as plain JSON, frozen at issue time."""
    result = sample.results[0] if sample.results else None
    conforms = not sample.out_of_spec

    return {
        "snapshot_version": SNAPSHOT_VERSION,
        "sample": {
            "id": sample.id,
            "name": sample.name,
            "type": sample.sample_type,
            "owner": sample.scientist.name,
            "team": sample.scientist.department,
            "test_start": _iso(sample.test_start),
            "manufacture_date": _iso(sample.manufacture_date),
            "expiry_date": _iso(sample.expiry_date),
            "storage_instructions": sample.storage_instructions,
        },
        "testing": {
            "tested_by": sample.lab_tech.name if sample.lab_tech else None,
            "completed": _iso(result.test_completed_date) if result else None,
            "method": result.test_method if result else None,
            "batch": result.batch_number if result else None,
            "comments": result.analyst_comments if result else None,
        },
        "results": [
            {
                "test_type": tr.test_type,
                "parameter": tr.parameter_name,
                "condition": tr.condition,
                "value": tr.measured_value,
                "passed": tr.passed,
                "unit": tr.unit,
                "spec_min": tr.expected_range_min,
                "spec_max": tr.expected_range_max,
                "within_spec": tr.is_within_spec,
            }
            for tr in (result.test_results if result else [])
        ],
        "conclusion": "Conforms" if conforms else "Does not conform",
        "quality_statement": (
            "This sample was tested and conforms to the specifications above."
            if conforms
            else "This sample was tested and does not conform to the specifications above."
        ),
    }


def _iso(value: date | datetime | None) -> str | None:
    return value.isoformat() if value else None
