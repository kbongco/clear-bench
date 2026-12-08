import { useState, type ReactNode } from "react";
import Input from "../Components/Input/Input";
import {
  ALL_CONDITIONS,
  foodTestDropdownOptions,
  realValues,
  storageConditions,
  typeOfSample,
} from "../constants/formOptions";
import SelectComponent from "../Components/Select/Select";
import CheckboxGroup from "../Components/Checkbox/CheckboxGroup";
import TextArea from "../Components/Textarea/Textarea";
import { createSample } from "../services/samples";
import Toast from "../Components/Toast/Toast";
import type { NewSample, ScientistSummary, TestDuration } from "../types/Samples/sample";
import formatDate from "../utils/formatDate";
import { applyAllOption } from "../utils/applyAll";
import { Link } from "react-router-dom";

export default function SubmitSamples({ scientist }: { scientist: ScientistSummary }) {
  const today = new Date();
  const formattedToday = formatDate(today);
  const initialFormData = {
    sampleName: "",
    sampleOwner: scientist.name,
    testTypes: [] as string[],
    sampleType: "",
    totalSamples: "",
    testingSheet: null,
    manufactureDate: "",
    expiryDate: "",
    storageInstructions: "",
    testDuration: "" as TestDuration | "",
    startDate: formattedToday,
    notes: "",
    sampleConditions: [] as string[],
  };
  const [formData, setFormData] = useState(initialFormData);
  const [toast, setToast] = useState<{
    message: ReactNode;
    type: "success" | "error" | "info";
  } | null>(null);
  const [errors, setErrors] = useState({
    sampleName: "",
    startDate: "",
    testDuration: "",
    sampleType: "",
    testTypes: "",
    sampleConditions: "",
    expiryDate: "",
  });

  const testDuration = [
    { label: "2-week", value: "2-week" },
    { label: "4-week", value: "4-week" },
    { label: "8-week", value: "8-week" },
    { label: "12-week", value: "12-week" },
    { label: "6 months", value: "6-months" },
    { label: "1 year", value: "1-year" },
  ];

  const [submitting, setSubmitting] = useState(false);

  const validateForm = () => {
    const newErrors = {
      sampleName: "",
      startDate: "",
      testDuration: "",
      sampleType: "",
      testTypes: "",
      sampleConditions: "",
      expiryDate: "",
    };

    if (!formData.sampleName.trim()) {
      newErrors.sampleName = "Sample name is required.";
    }

    if (!formData.startDate) {
      newErrors.startDate = "Start date is required.";
    }

    if (!formData.testDuration) {
      newErrors.testDuration = "Test duration is required.";
    }

    if (!formData.sampleType) {
      newErrors.sampleType = "Sample type is required.";
    }

    if (formData.testTypes.length === 0) {
      newErrors.testTypes = "Select at least one test type.";
    }

    const conditions = formData.sampleConditions.filter((value) => value !== ALL_CONDITIONS);

    if (conditions.length === 0) {
      newErrors.sampleConditions = "Select at least one condition.";
    }

    if (
      formData.manufactureDate &&
      formData.expiryDate &&
      formData.expiryDate < formData.manufactureDate
    ) {
      newErrors.expiryDate = "Expiry date must be after manufacture date.";
    }

    setErrors(newErrors);

    return Object.values(newErrors).every((error) => !error);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (submitting) return;

    if (!validateForm()) {
      setToast({
        message: "Please complete all required fields.",
        type: "error",
      });
      return;
    }

    setSubmitting(true);
    try {
      const payload: NewSample = {
        name: formData.sampleName,
        sample_type: formData.sampleType,
        totalBottles: parseInt(formData.totalSamples, 10) || 1,
        test_types: formData.testTypes,
        test_duration: formData.testDuration || undefined,
        test_start: formData.startDate,
        notes: formData.notes,
        manufacture_date: formData.manufactureDate || undefined,
        expiry_date: formData.expiryDate || undefined,
        storage_instructions: formData.storageInstructions.trim() || undefined,
        temperature: formData.sampleConditions.filter((value) => value !== ALL_CONDITIONS),
      };

      const { sample } = await createSample(payload);

      setFormData(initialFormData);

      setErrors({
        sampleName: "",
        startDate: "",
        testDuration: "",
        sampleType: "",
        testTypes: "",
        sampleConditions: "",
        expiryDate: "",
      });

      setToast({
        message: (
          <>
            Sample submitted!{" "}
            <Link to={`/samples/${sample.id}`} className="underline">
              View sample
            </Link>
          </>
        ),
        type: "success",
      });
    } catch {
      setToast({
        message: "Failed to submit sample.",
        type: "error",
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="p-4 md:p-6">
      <h1 className="text-3xl">Submit your samples here</h1>
      <p>
        You are currently logged in as {scientist.name}. If this is not you, please log out and log
        in to your account.
      </p>

      <div className="mt-4">
        <p>Please read the following guidelines when submitting samples:</p>
        <ol className="list-decimal list-inside">
          <li>All samples must be labeled properly before submission.</li>
          <li>
            Please submit a paper copy of your testing sheet with your samples. (Upload feature is
            currently a planned feature)
          </li>
          <li>
            Testing will not begin unless all required documents and items have been received.
            Please account for this on your testing sheets.
          </li>
          <li>
            Once all required items have been received, a lab tech will approve your samples. You
            can follow their status on All Samples.
          </li>
        </ol>
      </div>

      <p className="text-lg my-4">To submit your samples, please fill out the form below:</p>
      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
      <form className="grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-4" onSubmit={handleSubmit}>
        <Input
          id="sample-name"
          label="Sample Name"
          type="text"
          placeholder="Enter sample name"
          value={formData.sampleName}
          onChange={(e) => setFormData({ ...formData, sampleName: e.target.value })}
          name="sampleName"
          error={errors.sampleName}
        />

        <Input
          id="sample-owner"
          label="Sample Owner"
          type="text"
          placeholder=""
          value={formData.sampleOwner}
          onChange={() => {}}
          name="sampleOwner"
          disabled={true}
        />

        <Input
          id="team-name"
          label="Team Name"
          type="text"
          value={scientist.department ?? ""}
          onChange={() => {}}
          name="teamName"
          disabled={true}
        />

        <Input
          id="total-samples"
          label="Total Number of Samples"
          type="number"
          placeholder=""
          value={formData.totalSamples}
          onChange={(e) => setFormData({ ...formData, totalSamples: e.target.value })}
          name="totalSamples"
        />

        <Input
          id="start-date"
          label="Start Date"
          type="date"
          value={formData.startDate}
          onChange={(e) => setFormData({ ...formData, startDate: e.target.value })}
          name="startDate"
          error={errors.startDate}
        />

        <Input
          id="manufacture-date"
          label="Manufacture Date"
          type="date"
          value={formData.manufactureDate}
          onChange={(e) => setFormData({ ...formData, manufactureDate: e.target.value })}
          name="manufactureDate"
        />

        <Input
          id="expiry-date"
          label="Expiry Date"
          type="date"
          value={formData.expiryDate}
          onChange={(e) => setFormData({ ...formData, expiryDate: e.target.value })}
          name="expiryDate"
          error={errors.expiryDate}
        />

        <CheckboxGroup
          labelTitle="Sample Conditions"
          options={storageConditions}
          selected={formData.sampleConditions}
          onChange={(next) =>
            setFormData({
              ...formData,
              sampleConditions: applyAllOption(formData.sampleConditions, next, realValues),
            })
          }
          error={errors.sampleConditions}
        />

        <CheckboxGroup
          labelTitle="Tests to run"
          options={foodTestDropdownOptions}
          selected={formData.testTypes}
          onChange={(selected) =>
            setFormData((prev) => ({
              ...prev,
              testTypes: selected,
            }))
          }
          error={errors.testTypes}
        />

        <SelectComponent
          id="test-duration"
          label="Test Duration"
          options={testDuration}
          value={formData.testDuration}
          placeholder="Select test duration"
          onChange={(e) =>
            setFormData({ ...formData, testDuration: e.target.value as TestDuration })
          }
          name="testDuration"
          error={errors.testDuration}
        />
        <SelectComponent
          id="sample-type"
          label="Type of Sample"
          placeholder="Select a sample type"
          options={typeOfSample}
          value={formData.sampleType}
          onChange={(e) => setFormData({ ...formData, sampleType: e.target.value })}
          name="sampleType"
          error={errors.sampleType}
        />

        <TextArea
          id="storage-instructions"
          label="Storage Instructions"
          name="storageInstructions"
          value={formData.storageInstructions}
          onChange={(e) => setFormData({ ...formData, storageInstructions: e.target.value })}
        />

        <TextArea
          id="notes"
          label="Other notes, please write in specifications here"
          name="notes"
          value={formData.notes}
          onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
        />

        <div className="col-span-full">
          <button
            type="submit"
            disabled={submitting}
            className="bg-blue-500 text-white px-4 py-2 rounded-md hover:bg-blue-600 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting ? "Submitting…" : "Submit Samples"}
          </button>
        </div>
      </form>
    </div>
  );
}
