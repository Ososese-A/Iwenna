import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";

import App from "./App";
import { readContact } from "./utils/contact_action";
import { daysLeft, money } from "./utils/format_action";

const LEAD = {
  id: "1", kind: "company", source: "world_bank", company: "Builder Ltd", country: "Nigeria",
  headline: "Building schools in Kano", money: "₦90 million", offer: "A site progress app",
  match: "Strong match", is_read: true, stage: "new", follow_ups: 0, follow_up_at: null,
  status: "open", ends_at: "2099-01-01T00:00:00Z",
};
const DETAIL = {
  ...LEAD, title: "LOT 2 Construction", place: "Kano", project: "Schools", reference: "R-1",
  amount: 9e7, currency: "NGN", notice_type: "Contract Award", source_url: "https://example.com/1",
  source_label: "World Bank", signal_date: "2026-11-01T00:00:00Z", note: "", contact: "",
  quote: "schools", score: 88, score_reasons: [{ text: "In Nigeria", points: 5 }], same_company: [],
  guide: {
    happened: "Builder Ltd won a contract.", chance: "They have work to manage.",
    offer: { name: "A site progress app", what: "Photos from each site.", parts: ["A list"] },
    ask_for: "the managing director", questions: ["How many sites?"], subject: "Hello",
    message: "Good day, first", follow_up: "Good day, again", demo_brief: "Make a demo",
    proposal: "Offer [your price]",
  },
};
const TENDER = {
  ...DETAIL, id: "2", kind: "tender", company: "Lagos State", headline: "Build a records system",
  guide: { happened: "They want offers.", chance: "It is open.", answer: "Write a letter.", message: "Together?", subject: "x" },
};
const TODAY = {
  talking: [], follow_up: [], preparing: [], companies: [LEAD], tenders: [],
  progress: { contacted: 0, talking: 0, sent: 0, won: 0 }, model_ready: true, running: false,
};
const MODEL = { key: "large", label: "Large (9B)", about: "", bytes: 5e9, bytes_done: 0, status: "missing", error: "" };
const SETTINGS = {
  model: "large", digest_enabled: true, engine_ready: true, mail_ready: false, digest_to: "a@b.c",
  models: [MODEL, { ...MODEL, key: "small", label: "Small (4B)", bytes_done: 5e9, status: "ready" }],
};

let calls;
let answers;
let saved;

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

const press = async (name) => userEvent.click(await screen.findByRole("button", { name }));

beforeEach(() => {
  localStorage.setItem("iwenna_token", "token");
  window.scrollTo = () => {};
  calls = [];
  saved = { 1: DETAIL, 2: TENDER };
  answers = {
    "GET /api/today": [200, { data: TODAY }],
    "GET /api/offers": [200, { data: [{ key: "a", name: "A tracker", what: "Tracks.", parts: ["One"] }] }],
    "GET /api/leads": [200, { data: [LEAD], meta: { total: 1, pages: 1 } }],
    "GET /api/runs": [200, { data: [], meta: { running: false } }],
    "GET /api/settings": [200, { data: SETTINGS }],
    "PATCH /api/settings": [200, { data: { ...SETTINGS, model: "small" } }],
    "GET /api/auth/status": [200, { data: { has_account: true } }],
  };
  globalThis.fetch = vi.fn(async (url, { method = "GET", body }) => {
    const sent = body && JSON.parse(body);
    calls.push({ url, method, body: sent });
    const id = url.match(/^\/api\/leads\/(\d)$/)?.[1];
    if (id) {
      if (method === "PATCH") {
        saved[id] = { ...saved[id], ...sent };
        if (sent.stage === "contacted") saved[id].follow_up_at = "2020-01-01T00:00:00Z";
      }
      return answer(200, { data: saved[id] });
    }
    return answer(...answers[`${method} ${url.split("?")[0]}`]);
  });
});

afterEach(() => {
  cleanup();
  localStorage.clear();
});

test("a company goes from Today to a customer, one step at a time", async () => {
  open("/");
  await userEvent.click(await screen.findByRole("link", { name: /Builder Ltd/ }));
  expect(await screen.findByText("Builder Ltd won a contract.")).toBeTruthy();

  await userEvent.type(screen.getByLabelText("Paste what you found"), "0803 123 4567");
  await press("Next");
  const whatsapp = await screen.findByRole("link", { name: "Open in WhatsApp" });
  expect(whatsapp.getAttribute("href")).toBe("https://wa.me/2348031234567?text=Good%20day%2C%20first");

  await press("I sent it");
  expect(await screen.findByText("Good day, again")).toBeTruthy();
  await press("They replied");
  expect(await screen.findByText("How many sites?")).toBeTruthy();
  await press("They said yes");
  expect(await screen.findByText(/They said yes. What to do now/)).toBeTruthy();
  const steps = calls.filter((call) => call.method === "PATCH").map((call) => call.body);
  expect(steps).toEqual([
    { contact: "0803 123 4567" }, { stage: "contacted" }, { stage: "talking" }, { stage: "won" },
  ]);
});

test("after two follow-ups Iwenna says to stop", async () => {
  saved[1] = { ...DETAIL, stage: "contacted", follow_ups: 2, follow_up_at: "2020-01-01T00:00:00Z" };
  open("/companies/1");
  expect(await screen.findByText("Now: let this one go")).toBeTruthy();
  expect(screen.queryByText("Good day, again")).toBe(null);
});

test("a job that Umaemi cannot win alone gives a message for a partner", async () => {
  open("/tenders/2");
  await userEvent.click(await screen.findByLabelText("No, or I am not sure"));
  expect(screen.getByText("Together?")).toBeTruthy();
  await press("I found a partner");
  expect(await screen.findByText("Write a letter.")).toBeTruthy();
});

test("a ready text can be copied", async () => {
  const user = userEvent.setup();
  saved[1] = { ...DETAIL, stage: "talking" };
  open("/companies/1");
  await user.click(await screen.findByRole("button", { name: "Copy for Claude" }));
  expect(await navigator.clipboard.readText()).toBe("Make a demo");
});

test("a lead with nothing to sell can only be skipped", async () => {
  saved[1] = { ...DETAIL, guide: { happened: "Won.", chance: "Nothing clear.", offer: null, questions: [] } };
  open("/companies/1");
  await press("Skip this company");
  expect(await screen.findByText("You skipped this company")).toBeTruthy();
});

test("typing in the search asks for matching leads", async () => {
  open("/tenders");
  await userEvent.type(await screen.findByRole("searchbox"), "water");
  await waitFor(() => expect(calls.at(-1).url).toContain("kind=tender&show=new&search=water"));
});

test("How it works lists what Umaemi can sell", async () => {
  open("/how-it-works");
  expect(await screen.findByText("A tracker")).toBeTruthy();
});

test("the model can be switched in Settings", async () => {
  open("/settings");
  const small = (await screen.findByText("Small (4B)")).closest("article");
  await userEvent.click(within(small).getByRole("button", { name: "Use this model" }));
  expect(await within(small).findByText("Chosen")).toBeTruthy();
  expect(calls.find((call) => call.method === "PATCH").body).toEqual({ model: "small" });
});

test("a login that ran out goes back to the login screen", async () => {
  answers["GET /api/today"] = [401, { msg: "Token has expired" }];
  open("/");
  expect(await screen.findByRole("button", { name: "Log in" })).toBeTruthy();
  expect(localStorage.getItem("iwenna_token")).toBe(null);
});

test("a server problem is shown with a way to try again", async () => {
  answers["GET /api/leads"] = [503, { error: { message: "MongoDB is not answering." } }];
  open("/companies");
  expect((await screen.findByRole("alert")).textContent).toContain("MongoDB is not answering.");
  answers["GET /api/leads"] = [200, { data: [LEAD], meta: { total: 1, pages: 1 } }];
  await press("Try again");
  expect(await screen.findByText("Builder Ltd")).toBeTruthy();
});

test("contacts are understood however they are typed", () => {
  expect(readContact("0803 123 4567")).toEqual({ phone: "2348031234567" });
  expect(readContact("+234 803-123-4567")).toEqual({ phone: "2348031234567" });
  expect(readContact("Mail info@builder.com.ng please")).toEqual({ email: "info@builder.com.ng" });
  expect(readContact("(555) 123-4567", "United States")).toEqual({ phone: "15551234567" });
  expect(readContact("ask at the gate")).toEqual({});
});

test("time left and money read well", () => {
  const now = Date.parse("2026-12-24T12:00:00Z");
  expect(daysLeft("2026-12-24T23:59:00Z", now)).toBe("closes today");
  expect(daysLeft("2026-12-20T00:00:00Z", now)).toBe("closed");
  expect(daysLeft("2027-01-03T23:59:00Z", now)).toBe("10 days left");
  expect(money(97350000, "NGN")).toBe("NGN 97,350,000");
});
