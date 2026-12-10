import { useState } from "react";
import { Link } from "react-router-dom";
import { useCurrentUser } from "../../hooks/useCurrentUser";
import { issueCertificate } from "../../services/certificates";
import type { SampleDetail } from "../../types/Results/results";

export default function CertificatePanel({
  sample,
  onSaved,
}: {
  sample: SampleDetail;
  onSaved: (updated: SampleDetail) => void;
}) {
  const { role } = useCurrentUser();
  const [issuing, setIssuing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const hasIssued = sample.certificates.some((c) => c.status === "issued");
  const canIssue = role === "labtech" && sample.test_status === "completed" && !hasIssued;

  // Newest revision first (the API sends them oldest first)
  const certificates = [...sample.certificates].reverse();

  const handleIssue = async () => {
    if (issuing) return;
    setIssuing(true);
    setError(null);
    try {
      const certificate = await issueCertificate(sample.id);
      onSaved({
        ...sample,
        certificates: [...sample.certificates, certificate],
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not issue certificate");
    } finally {
      setIssuing(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      {canIssue && (
        <div>
          <button
            type="button"
            onClick={handleIssue}
            disabled={issuing}
            className="bg-blue-500 text-white px-4 py-2 rounded-md hover:bg-blue-600 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {issuing ? "Issuing…" : "Issue certificate"}
          </button>
        </div>
      )}

      {error && (
        <p role="alert" className="text-red-600">
          {error}
        </p>
      )}

      {certificates.length === 0 ? (
        <p className="text-gray-500">
          {sample.test_status === "completed"
            ? "No certificate issued yet."
            : "A certificate can be issued once testing is completed."}
        </p>
      ) : (
        <ul className="divide-y divide-gray-200">
          {certificates.map((c) => (
            <li key={c.id} className="flex items-center justify-between py-3">
              <div>
                <Link
                  to={`/certificates/${c.id}`}
                  className="font-medium text-blue-600 hover:underline"
                >
                  {c.number}
                </Link>
                <p className="text-sm text-gray-500">Issued {c.issued_at.slice(0, 10)}</p>
              </div>
              <span
                className={
                  c.status === "issued"
                    ? "rounded-full bg-green-100 px-3 py-1 text-sm text-green-800"
                    : "rounded-full bg-gray-100 px-3 py-1 text-sm text-gray-600"
                }
              >
                {c.status === "issued" ? "Current" : "Superseded"}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
