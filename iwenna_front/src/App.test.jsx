import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";

import App from "./App";
import { daysLeft, money } from "./utils/format_action";

const LEAD = {
  id: "1", kind: "company", source_label: "World Bank", company: "Builder Ltd", country: "Nigeria",
  title: "Construction of 20 schools", signal: "Won a contract.", notice_type: "Contract Award",
  score: 88, verdict: "to_mark", source_url: "https://example.com/1", status: "open",
  company_contracts: 2, signal_date: "2026-11-01T00:00:00Z", ends_at: "2099-01-01T00:00:00Z",
  work_type: "construction", offer: "Site progress reporting", has_offer: true, is_read: true,
};
const DETAIL = {
  ...LEAD, place: "Kano", project: "Schools", reference: "R-1", amount: 5000, currency: "NGN",
  note: "", quote: "20 schools", same_company: [],
  guide: { meaning: "Builder Ltd won.", offer: "A web app.", steps: ["Find a number."], message: "Good day" },
  score_reasons: [{ text: "In Nigeria", points: 5 }],
};
const MODEL = { key: "large", label: "Large (9B)", about: "", bytes: 5e9, bytes_done: 0, status: "missing", error: "" };
const SETTINGS = {
  model: "large", digest_enabled: true, engine_ready: true, mail_ready: false, digest_to: "a@b.c",
  models: [MODEL, { ...MODEL, key: "small", label: "Small (4B)", bytes_done: 5e9, status: "ready" }],
};

let calls;
let answers;

function answer(status, body) {
  const response = { ok: status < 400, status, json: async () => body, clone: () => response };
  return response;
}

function open(path) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  localStorage.setItem("iwenna_token", "token");
  calls = [];
  answers = {
    "GET /api/leads": [200, { data: [LEAD], meta: { total: 1, pages: 1 } }],
    "GET /api/leads/1": [200, { data: DETAIL }],
    "PATCH /api/leads/1": [200, { data: { ...DETAIL, verdict: "worth_it" } }],
    "GET /api/settings": [200, { data: SETTINGS }],
    "PATCH /api/settings": [200, { data: { ...SETTINGS, model: "small" } }],
    "GET /api/auth/status": [200, { data: { has_account: true } }],
  };
  globalThis.fetch = vi.fn(async (url, { method = "GET", body, headers }) => {
    calls.push({ url, method, body: body && JSON.parse(body), headers });
    return answer(...answers[`${method} ${url.split("?")[0]}`]);
  });
});

afterEach(() => {
  cleanup();
  localStorage.clear();
});

test("a verdict is saved from the lead's panel", async () => {
  open("/companies");
  await userEvent.click(await screen.findByRole("link", { name: /Builder Ltd/ }));
  await userEvent.click(await screen.findByRole("button", { name: "Worth it" }));
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "Worth it" }).getAttribute("aria-pressed")).toBe("true"),
  );
  expect(calls.find((call) => call.method === "PATCH").body).toEqual({ verdict: "worth_it" });
});

test("a lead says what it means and gives a message to copy", async () => {
  const user = userEvent.setup();
  open("/companies/1");
  expect(await screen.findByText("Builder Ltd won.")).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "Copy the message" }));
  expect(await screen.findByRole("button", { name: "Copied" })).toBeTruthy();
  expect(await navigator.clipboard.readText()).toBe("Good day");
});

test("typing in the search asks for matching leads", async () => {
  open("/tenders");
  await userEvent.type(await screen.findByRole("searchbox"), "water");
  await waitFor(() => expect(calls.at(-1).url).toContain("kind=tender&show=best&search=water"));
});

test("the model can be switched in Settings", async () => {
  open("/settings");
  const small = (await screen.findByText("Small (4B)")).closest("article");
  await userEvent.click(within(small).getByRole("button", { name: "Use this model" }));
  expect(await within(small).findByText("Chosen")).toBeTruthy();
  expect(calls.at(-1).body).toEqual({ model: "small" });
});

test("a login that ran out goes back to the login screen", async () => {
  answers["GET /api/leads"] = [401, { msg: "Token has expired" }];
  open("/companies");
  expect(await screen.findByRole("button", { name: "Log in" })).toBeTruthy();
  expect(localStorage.getItem("iwenna_token")).toBe(null);
});

test("a server problem is shown with a way to try again", async () => {
  answers["GET /api/leads"] = [503, { error: { message: "MongoDB is not answering." } }];
  open("/companies");
  expect((await screen.findByRole("alert")).textContent).toContain("MongoDB is not answering.");
  answers["GET /api/leads"] = [200, { data: [LEAD], meta: { total: 1, pages: 1 } }];
  await userEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("Builder Ltd")).toBeTruthy();
});

test("time left and money read well", () => {
  const now = Date.parse("2026-12-24T12:00:00Z");
  expect(daysLeft("2026-12-24T23:59:00Z", now)).toBe("closes today");
  expect(daysLeft("2026-12-20T00:00:00Z", now)).toBe("closed");
  expect(daysLeft("2027-01-03T23:59:00Z", now)).toBe("10 days left");
  expect(money(97350000, "NGN")).toBe("NGN 97,350,000");
  expect(money(null, "")).toBe("Not given");
});
