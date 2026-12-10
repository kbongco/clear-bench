// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import CertificateView from "./CertificateView";
import type { Certificate } from "../types/Certificates/certificates";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function makeCertificate(overrides: Partial<Certificate> = {}): Certificate {
  return {
    id: 3,
    sample_id: 7,
    number: "COA-2026-0001-R0",
    revision: 0,
    status: "issued",
    issued_at: "2026-12-10T10:00:00",
    issued_by_id: 1,
    reason: null,
    snapshot: {
      snapshot_version: 1,
      sample: {
        id: 7,
        name: "Frozen Yogurt",
        type: "Food",
        owner: "Dr. Alice Nguyen",
        team: "Food Safety",
        test_start: "2026-11-01",
        manufacture_date: "2026-10-15",
        expiry_date: "2027-04-15",
        storage_instructions: "Keep frozen at -18°C",
      },
      testing: {
        tested_by: "Sarah Lin",
        completed: "2026-11-29T09:00:00",
        method: "pH meter",
        batch: "BATCH-001",
        comments: null,
      },
      results: [
        {
          test_type: "ph",
          parameter: "pH",
          condition: "25C",
          value: 4.2,
          passed: null,
          unit: null,
          spec_min: 3.5,
          spec_max: 4.6,
          within_spec: true,
        },
      ],
      conclusion: "Conforms",
      quality_statement: "This sample was tested and conforms to the specifications above.",
    },
    ...overrides,
  };
}

function renderView(certificate: Certificate) {
  render(
    <MemoryRouter>
      <CertificateView certificate={certificate} />
    </MemoryRouter>,
  );
}

describe("CertificateView", () => {
  it("shows the number, product and conclusion", () => {
    renderView(makeCertificate());

    expect(screen.getByText(/COA-2026-0001-R0/)).toBeTruthy();
    expect(screen.getByText("Frozen Yogurt")).toBeTruthy();
    expect(screen.getByText("Conforms")).toBeTruthy();
  });

  it("has no superseded banner on an issued certificate", () => {
    renderView(makeCertificate());

    expect(screen.queryByRole("status")).toBeNull();
  });

  it("shows the superseded banner on an old revision", () => {
    renderView(makeCertificate({ status: "superseded" }));

    expect(screen.getByRole("status").textContent).toBe(
      "This certificate has been superseded by a later revision.",
    );
  });

  it("shows the reissue reason only when there is one", () => {
    renderView(makeCertificate({ reason: "Corrected pH result" }));
    expect(screen.getByText("Reissued because: Corrected pH result")).toBeTruthy();

    cleanup();

    renderView(makeCertificate({ reason: null }));
    expect(screen.queryByText(/Reissued because/)).toBeNull();
  });

  it("shows the spec range from the snapshot", () => {
    renderView(makeCertificate());

    // formatRange uses an en dash (–), not a hyphen
    expect(screen.getByText("3.5 – 4.6")).toBeTruthy();
  });

  it("links back to the sample, not the certificate", () => {
    renderView(makeCertificate({ id: 3, sample_id: 7 }));

    const back = screen.getByRole("link", { name: "← Back to sample" });
    expect(back.getAttribute("href")).toBe("/samples/7");
  });

  it("opens the print dialog", async () => {
    const user = userEvent.setup();
    const print = vi.spyOn(window, "print").mockImplementation(() => {});
    renderView(makeCertificate());

    await user.click(screen.getByRole("button", { name: "Print" }));

    expect(print).toHaveBeenCalledTimes(1);
  });
});
