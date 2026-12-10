import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getCertificate } from "../services/certificates";
import type { Certificate } from "../types/Certificates/certificates";
import CertificateView from "../Views/CertificateView";

export default function CertificateContainer() {
  const { id } = useParams();
  const certificateId = id ? parseInt(id, 10) : undefined;

  const [certificate, setCertificate] = useState<Certificate | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!certificateId) return;
    let ignore = false;
    const fetchData = async () => {
      try {
        const data = await getCertificate(certificateId);
        if (!ignore) setCertificate(data);
      } catch {
        if (!ignore) setError("Couldn't load this certificate.");
      } finally {
        if (!ignore) setLoading(false);
      }
    };
    fetchData();
    return () => {
      ignore = true;
    };
  }, [certificateId]);

  if (!certificateId) return <p className="p-6">Invalid certificate ID</p>;
  if (loading) return <p className="p-6">Loading…</p>;
  if (error) return <p className="p-6">{error}</p>;
  if (!certificate) return <p className="p-6">Certificate not found</p>;

  return <CertificateView certificate={certificate} />;
}
