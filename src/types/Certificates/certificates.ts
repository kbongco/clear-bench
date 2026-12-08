export type CertificateStatus = "issued" | "superseded";

export interface CertificateSummary {
  id: number;
  number: string;
  revision: number;
  status: CertificateStatus;
  issued_at: string;
}

export interface Certificate extends CertificateSummary {
  sample_id: number;
  issued_by_id: number;
  reason: string | null;
  snapshot: CertificateSnapshot;
}

export interface CertificateSnapshot {
  snapshot_version: number;
  sample: {
    id: number;
    name: string;
    type: string | null;
    owner: string;
    team: string | null;
    test_start: string | null;
    manufacture_date: string | null;
    expiry_date: string | null;
    storage_instructions: string | null;
  };
  testing: {
    tested_by: string | null;
    completed: string | null;
    method: string | null;
    batch: string | null;
    comments: string | null;
  };
  results: SnapshotResult[];
  conclusion: "Conforms" | "Does not conform";
  quality_statement: string;
}

export interface SnapshotResult {
  test_type: string | null;
  parameter: string;
  condition: string | null;
  value: number | null;
  passed: boolean | null;
  unit: string | null;
  spec_min: number | null;
  spec_max: number | null;
  within_spec: boolean;
}
