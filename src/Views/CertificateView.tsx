import { Link } from "react-router-dom";
import DetailList from "../Components/DetailList/DetailList";
import Table from "../Components/Table/Table";
import formatRange from "../utils/formatRange";
import type { Certificate } from "../types/Certificates/certificates";

export default function CertificateView({ certificate }: { certificate: Certificate }) {
  const { sample, testing, results, conclusion, quality_statement } = certificate.snapshot;
  const superseded = certificate.status === "superseded";
  const conforms = conclusion === "Conforms";

  const productItems = [
    { label: "Product", value: sample.name },
    { label: "Sample type", value: sample.type },
    { label: "Submitted by", value: sample.owner },
    { label: "Team", value: sample.team },
    { label: "Manufacture date", value: sample.manufacture_date },
    { label: "Expiry date", value: sample.expiry_date },
    { label: "Storage", value: sample.storage_instructions },
  ];

  const testingItems = [
    { label: "Tested by", value: testing.tested_by },
    { label: "Completed", value: testing.completed?.slice(0, 10) },
    { label: "Method", value: testing.method },
    { label: "Batch", value: testing.batch },
  ];

  const headers = ["Parameter", "Condition", "Result", "Specification", "In spec"];
  const rows = results.map((r) => ({
    Parameter: r.parameter,
    Condition: r.condition ?? "-",
    Result: r.value === null ? "-" : `${r.value} ${r.unit ?? ""}`.trim(),
    Specification: formatRange(r.spec_min, r.spec_max),
    "In spec": r.within_spec ? "✓" : "✗",
  }));

  return (
    <div className="min-h-screen bg-gray-100 p-6 print:bg-white print:p-0">
      {/* Toolbar: screen only */}
      <div className="mx-auto mb-4 flex max-w-3xl items-center justify-between print:hidden">
        <Link
          to={`/samples/${certificate.sample_id}`}
          className="text-sm text-blue-600 hover:underline"
        >
          ← Back to sample
        </Link>
        <button
          type="button"
          onClick={() => window.print()}
          className="rounded-md bg-blue-500 px-4 py-2 text-white hover:bg-blue-600"
        >
          Print
        </button>
      </div>

      {/* The certificate itself */}
      <article className="relative mx-auto max-w-3xl overflow-hidden bg-white p-10 shadow print:max-w-none print:shadow-none">
        {superseded && (
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 flex items-center justify-center"
          >
            <span className="-rotate-30 select-none text-8xl font-bold text-red-600/20">
              SUPERSEDED
            </span>
          </div>
        )}

        <header className="mb-8 border-b border-gray-300 pb-4">
          <p className="text-sm uppercase tracking-wide text-gray-500">ClearBench</p>
          <h1 className="text-3xl font-semibold">Certificate of Analysis</h1>
          <p className="mt-2 text-gray-700">
            {certificate.number} · Issued {certificate.issued_at.slice(0, 10)}
          </p>
        </header>

        {superseded && (
          <p role="status" className="mb-6 rounded-md bg-red-50 p-3 text-red-700">
            This certificate has been superseded by a later revision.
          </p>
        )}

        <section className="mb-8">
          <h2 className="mb-3 text-lg font-semibold">Product</h2>
          <DetailList items={productItems} />
        </section>

        <section className="mb-8">
          <h2 className="mb-3 text-lg font-semibold">Testing</h2>
          <DetailList items={testingItems} />
        </section>

        <section className="mb-8">
          <h2 className="mb-3 text-lg font-semibold">Results</h2>
          {results.length === 0 ? (
            <p className="text-gray-500">No results recorded.</p>
          ) : (
            <Table tableTitle="" tableHeader={headers} data={rows} />
          )}
        </section>

        <section className="mb-8">
          <h2 className="mb-3 text-lg font-semibold">Conclusion</h2>
          <p className={`text-2xl font-bold ${conforms ? "text-green-700" : "text-red-700"}`}>
            {conclusion}
          </p>
          <p className="mt-1 text-gray-700">{quality_statement}</p>
        </section>

        {certificate.reason && (
          <p className="text-sm text-gray-600">Reissued because: {certificate.reason}</p>
        )}
      </article>
    </div>
  );
}
