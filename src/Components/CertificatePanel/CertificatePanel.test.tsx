// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import CertificatePanel from "./CertificatePanel";
import { issueCertificate } from "../../services/certificates";
import { useCurrentUserStore, type Role } from "../../store/useCurrentUserStore";
import type { Certificate, CertificateSummary } from "../../types/Certificates/certificates";
import type { SampleDetail } from "../../types/Results/results";

vi.mock("../../services/certificates");
const mockedIssue = vi.mocked(issueCertificate);

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
  useCurrentUserStore.setState({ user: null });
});

function loginAs(role: Role) {
  useCurrentUserStore.setState({
    user: { id: 1, name: role === "labtech" ? "Sarah Lin" : "Dr. Alice Nguyen", role },
  });
}

function makeSample(overrides: Partial<SampleDetail> = {}): SampleDetail {
  // The panel only reads id, test_status and certificates
  return { id: 7, test_status: "completed", certificates: [], ...overrides } as SampleDetail;
}

function makeSummary(overrides: Partial<CertificateSummary> = {}): CertificateSummary {
  return {
    id: 1,
    number: "COA-2026-0001-R0",
    revision: 0,
    status: "issued",
    issued_at: "2026-12-10T10:00:00",
    ...overrides,
  };
}

// Holds the sample in state so onSaved re-renders the panel, like the real container
function PanelWithState({ initial }: { initial: SampleDetail }) {
  const [sample, setSample] = useState(initial);
  return <CertificatePanel sample={sample} onSaved={setSample} />;
}

function renderPanel(sample: SampleDetail) {
  render(
    <MemoryRouter>
      <PanelWithState initial={sample} />
    </MemoryRouter>,
  );
}

function issueButton() {
  return screen.queryByRole("button", { name: "Issue certificate" });
}

describe("CertificatePanel", () => {
  it("shows the issue button to a lab tech on a completed sample", () => {
    loginAs("labtech");
    renderPanel(makeSample());

    expect(issueButton()).not.toBeNull();
  });

  it("hides the issue button from a scientist", () => {
    loginAs("scientist");
    renderPanel(makeSample());

    expect(issueButton()).toBeNull();
  });

  it("hides the issue button and explains why on an unfinished sample", () => {
    loginAs("labtech");
    renderPanel(makeSample({ test_status: "pending" }));

    expect(issueButton()).toBeNull();
    expect(screen.getByText("A certificate can be issued once testing is completed.")).toBeTruthy();
  });

  it("hides the issue button when a certificate is already issued", () => {
    loginAs("labtech");
    renderPanel(makeSample({ certificates: [makeSummary()] }));

    expect(issueButton()).toBeNull();
  });

  it("issues a certificate and lists it", async () => {
    const user = userEvent.setup();
    loginAs("labtech");
    mockedIssue.mockResolvedValue(makeSummary({ id: 3 }) as Certificate);
    renderPanel(makeSample());

    await user.click(issueButton()!);

    expect(mockedIssue).toHaveBeenCalledWith(7);
    const link = await screen.findByRole("link", { name: "COA-2026-0001-R0" });
    expect(link.getAttribute("href")).toBe("/certificates/3");
    expect(issueButton()).toBeNull();
  });

  it("shows the backend's message when issuing fails", async () => {
    const user = userEvent.setup();
    loginAs("labtech");
    mockedIssue.mockRejectedValue(new Error("Certificate COA-X already issued"));
    renderPanel(makeSample());

    await user.click(issueButton()!);

    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toBe("Certificate COA-X already issued");
  });

  it("lists the current certificate first and labels each one", () => {
    loginAs("scientist");
    renderPanel(
      makeSample({
        certificates: [
          makeSummary({ id: 1, number: "COA-2026-0001-R0", revision: 0, status: "superseded" }),
          makeSummary({ id: 2, number: "COA-2026-0001-R1", revision: 1, status: "issued" }),
        ],
      }),
    );

    const links = screen.getAllByRole("link");
    expect(links[0].textContent).toBe("COA-2026-0001-R1");
    expect(links[1].textContent).toBe("COA-2026-0001-R0");
    expect(screen.getByText("Current")).toBeTruthy();
    expect(screen.getByText("Superseded")).toBeTruthy();
  });
});
