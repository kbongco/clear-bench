import { Link } from "react-router-dom";
import DetailList from "../Components/DetailList/DetailList";
import Panel from "../Components/Panel/Panel";
import Pill from "../Components/Pill/Pill";
import SpecIndicator from "../Components/SpecIndicator/SpecIndicator";
import type { Result, SampleDetail as SampleDetailData } from "../types/Results/results";
import Table from "../Components/Table/Table";
import formatRange from "../utils/formatRange";
import Tabs from "../Components/Tabs/Tabs";
import TabLayout from "../Components/Tabs/TabLayout";
import { summarizeHistory } from "../utils/summarizeHistory";
import { describeEvent } from "../utils/describeEvent";
import HistoryEntry from "../Components/HistoryEntry/HistoryEntry";
import type { ProductSpec } from "../types/Specs/specs";
import SpecsList from "../Components/SpecsList/SpecsList";
import formatMeasured from "../utils/formatMeasured";
import EnterResultsForm from "../Components/EnterResultsForm/EnterResultsForm";
import formatTestType from "../utils/formatTestType";
import { useCurrentUser } from "../hooks/useCurrentUser";
import formatConditions from "../utils/formatConditions";
import CertificatePanel from "../Components/CertificatePanel/CertificatePanel";

export default function SampleDetailView({
  sample,
  specs,
  specsError,
  onSaved,
}: {
  sample: SampleDetailData;
  specs: ProductSpec[];
  specsError: string | null;
  onSaved: (updated: SampleDetailData) => void;
}) {
  const { role } = useCurrentUser();
  const canEnterResults = role === "labtech" && sample.test_status === "in_progress";
  const items = [
    { label: "Owner", value: sample.scientist.name },
    { label: "Team", value: sample.scientist.department },
    { label: "Lab tech", value: sample.lab_tech?.name },
    { label: "Sample type", value: sample.sample_type },
    { label: "Test types", value: sample.test_types.map(formatTestType).join(", ") },
    { label: "Start", value: sample.test_start },
    { label: "Due", value: sample.due_date },
    { label: "Duration", value: sample.test_duration },
    { label: "Bottles", value: sample.totalBottles },
    { label: "Manufacture date", value: sample.manufacture_date },
    { label: "Expiration Date", value: sample.expiry_date },
    { label: "Storage Instructions", value: sample.storage_instructions },
    {
      label: "Storage",
      value: sample.temperature.map((temp) => formatConditions(temp)).join(", "),
    },
    { label: "Notes", value: sample.notes },
  ];

  const overviewItems = [
    { label: "Owner", value: sample.scientist.name },
    { label: "Due", value: sample.due_date },
    { label: "Lab tech", value: sample.lab_tech?.name },
    { label: "Test types", value: sample.test_types.map(formatTestType).join(", ") },
  ];

  const resultItems = (result: Result) => [
    { label: "Outcome", value: result.overall_status === "pass" ? "Pass" : "Fail" },
    { label: "Method", value: result.test_method },
    { label: "Instrument", value: result.instrument_used },
    { label: "Batch", value: result.batch_number },
    { label: "Tested", value: result.test_completed_date?.slice(0, 10) },
    { label: "Reviewed", value: result.reviewed_date?.slice(0, 10) },
    { label: "Analyst comments", value: result.analyst_comments },
    { label: "Reviewer comments", value: result.reviewer_comments },
  ];

  const testHeaders = ["Parameter", "Condition", "Measured", "Expected", "In spec"];

  const testRows = (result: Result) =>
    result.test_results.map((t) => ({
      Parameter: t.parameter_name,
      Condition: t.condition ?? "-",
      Measured: formatMeasured(t),
      Expected: formatRange(t.expected_range_min, t.expected_range_max),
      "In spec": t.is_within_spec ? "✓" : "✗",
    }));

  const { submitted, approved, lastUpdate } = summarizeHistory(sample.events);
  const activityItems = [
    { label: "Submitted", value: describeEvent(submitted) },
    { label: "Approved", value: describeEvent(approved) },
    { label: "Last update", value: describeEvent(lastUpdate) },
  ];

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-3xl font-semibold">{sample.name}</h1>
          <Link
            className="inline-block py-2 text-sm text-blue-600 hover:underline"
            to="/view-samples"
          >
            Go back
          </Link>
        </div>
        <div className="flex items-center gap-4">
          <Pill status={sample.test_status ?? "pending"} />
          <div>
            <SpecIndicator
              outOfSpec={sample.out_of_spec ?? false}
              hasResults={sample.results.length > 0}
            />
          </div>
        </div>
      </div>

      <Tabs label="Sample Information">
        <TabLayout title="Overview">
          <Panel title="Quick View">
            <DetailList items={overviewItems} />
          </Panel>
          <Panel title="Activity" className="mt-8">
            <DetailList items={activityItems} />
          </Panel>
        </TabLayout>
        <TabLayout title="Details">
          <Panel title="Details">
            <DetailList items={items} />
          </Panel>
        </TabLayout>
        <TabLayout title="Results">
          {canEnterResults && (
            <Panel title="Enter results">
              <EnterResultsForm sample={sample} specs={specs} onSaved={onSaved} />
            </Panel>
          )}
          <Panel title="Results">
            {sample.results.length === 0 ? (
              <p className="text-gray-500">No results yet.</p>
            ) : (
              sample.results.map((result) => (
                <div key={result.id} className="flex flex-col gap-4">
                  <DetailList items={resultItems(result)} />
                  <Table tableTitle="" tableHeader={testHeaders} data={testRows(result)} />
                </div>
              ))
            )}
          </Panel>
          <Panel title="Current specs" className="mt-8">
            {specsError ? (
              <p role="alert">{specsError}</p>
            ) : specs.length === 0 ? (
              <p className="text-gray-500">No specs for this sample's tests.</p>
            ) : (
              <SpecsList items={specs} />
            )}
          </Panel>
        </TabLayout>
        <TabLayout title="Certificate">
          <Panel title="Certificate of Analysis">
            <CertificatePanel sample={sample} onSaved={onSaved} />
          </Panel>
        </TabLayout>
        <TabLayout title="History">
          <Panel title="History">
            {sample.events.length === 0 ? (
              <p className="text-gray-500">No history yet.</p>
            ) : (
              <ol className="divide-y divide-gray-200">
                {sample.events.map((event) => (
                  <HistoryEntry key={event.id} event={event} />
                ))}
              </ol>
            )}
          </Panel>
        </TabLayout>
      </Tabs>
    </div>
  );
}
