// @vitest-environment jsdom
import { waitFor, cleanup, render, screen } from "@testing-library/react";
import userEvent, { type UserEvent } from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import SubmitSamples from "./SubmitSamples";
import { createSample } from "../services/samples";

vi.mock("../services/samples");
const mockedCreateSample = vi.mocked(createSample);

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});

const scientist = { id: 1, name: "Dr. Alice Nguyen", department: "Food Safety" };

function renderForm() {
  render(
    <MemoryRouter>
      <SubmitSamples scientist={scientist} />
    </MemoryRouter>,
  );
}

async function fillValidForm(user: UserEvent) {
  await user.type(screen.getByLabelText("Sample Name"), "Frozen Yogurt");
  await user.click(screen.getByLabelText("25°C"));
  await user.click(screen.getByLabelText("pH Testing"));
  await user.selectOptions(screen.getByLabelText("Test Duration"), "4-week");
  await user.selectOptions(screen.getByLabelText("Type of Sample"), "Food");
}

function submitButton() {
  return screen.getByRole<HTMLButtonElement>("button", { name: /submit/i });
}

describe("SubmitSamples", () => {
  it("sends only one request when submitted twice", async () => {
    const user = userEvent.setup();
    mockedCreateSample.mockReturnValue(new Promise(() => {}));
    renderForm();

    await fillValidForm(user);
    await user.click(submitButton());
    await user.click(submitButton());

    expect(mockedCreateSample).toHaveBeenCalledTimes(1);
  });
});

it("disables the button while submitting", async () => {
  const user = userEvent.setup();

  mockedCreateSample.mockReturnValue(new Promise(() => {}));

  renderForm();

  await fillValidForm(user);
  await user.click(submitButton());

  expect(submitButton().textContent).toBe("Submitting…");
  expect(submitButton().disabled).toBe(true);
});

it("re-enables the button after a submission failure", async () => {
  const user = userEvent.setup();

  mockedCreateSample.mockRejectedValue(new Error("boom"));

  renderForm();

  await fillValidForm(user);
  await user.click(submitButton());

  expect(await screen.findByText("Failed to submit sample."));

  expect(submitButton().textContent).toBe("Submit Samples");
  expect(submitButton().disabled).toBe(false);
});

it("re-enables the button after a successful submission", async () => {
  const user = userEvent.setup();
  mockedCreateSample.mockReturnValue(new Promise(() => {}));

  mockedCreateSample.mockResolvedValue({
    message: "Sample created successfully",
    sample: { id: 42 },
  } as never);

  renderForm();

  await fillValidForm(user);
  await user.click(submitButton());

  expect(await screen.findByText(/sample submitted/i));

  expect(submitButton().disabled).toBe(false);

  // Optional: verify the View sample link
  expect(screen.getByRole("link", { name: "View sample" }).getAttribute("href")).toBe(
    "/samples/42",
  );
});

it("does not submit an invalid form", async () => {
  const user = userEvent.setup();
  mockedCreateSample.mockReturnValue(new Promise(() => {}));

  renderForm();

  await user.click(submitButton());

  expect(await screen.findByText("Please complete all required fields."));

  expect(mockedCreateSample).not.toHaveBeenCalled();
  expect(submitButton().disabled).toBe(false);
});

it("sends CoA fields when filled in and trims storage instructions", async () => {
  const user = userEvent.setup();
  mockedCreateSample.mockReturnValue(new Promise(() => {}));

  renderForm();

  await fillValidForm(user);

  await user.type(screen.getByLabelText(/manufacture date/i), "2026-09-01");

  await user.type(screen.getByLabelText(/expiry date/i), "2027-09-01");

  await user.type(
    screen.getByLabelText(/storage instructions/i),
    "  Store in a cool, dry place.  ",
  );

  await user.click(submitButton());

  await waitFor(() => {
    expect(mockedCreateSample).toHaveBeenCalledWith(
      expect.objectContaining({
        manufacture_date: "2026-09-01",
        expiry_date: "2027-09-01",
        storage_instructions: "Store in a cool, dry place.",
      }),
    );
  });
});

it("sends undefined for blank CoA fields", async () => {
  const user = userEvent.setup();
  mockedCreateSample.mockReturnValue(new Promise(() => {}));

  renderForm();

  await fillValidForm(user);

  await user.click(submitButton());

  await waitFor(() => {
    expect(mockedCreateSample).toHaveBeenCalledWith(
      expect.objectContaining({
        manufacture_date: undefined,
        expiry_date: undefined,
        storage_instructions: undefined,
      }),
    );
  });
});

it("blocks submission when expiry date is before manufacture date", async () => {
  const user = userEvent.setup();

  renderForm();

  await fillValidForm(user);

  await user.type(screen.getByLabelText(/manufacture date/i), "2027-09-01");

  await user.type(screen.getByLabelText(/expiry date/i), "2026-09-01");

  await user.click(submitButton());

  expect(await screen.findByText("Expiry date must be after manufacture date."));

  expect(mockedCreateSample).not.toHaveBeenCalled();
});
