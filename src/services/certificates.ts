import { apiFetch } from "./config";
import type { Certificate } from "../types/Certificates/certificates";

async function errorMessage(response: Response, fallback: string): Promise<string> {
  const error = await response.json().catch(() => null);
  return typeof error?.detail === "string" ? error.detail : fallback;
}

export async function issueCertificate(sampleId: number): Promise<Certificate> {
  const response = await apiFetch(`/samples/${sampleId}/certificates`, { method: "POST" });
  if (!response.ok) {
    throw new Error(await errorMessage(response, "Could not issue certificate"));
  }
  return response.json();
}

export async function getCertificate(id: number): Promise<Certificate | null> {
  const response = await apiFetch(`/certificates/${id}`);
  if (response.status === 404) return null;
  if (!response.ok) {
    throw new Error("Unable to fetch certificate");
  }
  return response.json();
}

export async function reissueCertificate(id: number, reason: string): Promise<Certificate> {
  const response = await apiFetch(`/certificates/${id}/reissue`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ reason }),
  });
  if (!response.ok) {
    throw new Error(await errorMessage(response, "Could not reissue certificate"));
  }
  return response.json();
}
