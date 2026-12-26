/**
 * Autopilot, Ρυθμίσεις, Onboarding και myDATA: σε αποτυχία της πρώτης φόρτωσης δείχνουν σφάλμα με
 * επανάληψη (όχι «Φόρτωση...» για πάντα). Σε αποτυχία **επαναφόρτωσης** μετά από ενέργεια
 * (Autopilot, myDATA) μένουν τα δεδομένα στην οθόνη και βγαίνει μόνο ειδοποίηση.
 */
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse, http } from "msw";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { Toaster } from "@/components/ui/sonner";
import { AuthProvider } from "@/context/AuthContext";
import Autopilot from "@/pages/Autopilot";
import MyData from "@/pages/MyData";
import Onboarding from "@/pages/Onboarding";
import Settings from "@/pages/Settings";
import { server } from "@/test/server";

const API = "http://localhost:8001/api";
const html = () => new HttpResponse("<!doctype html><html><body>SPA</body></html>", { headers: { "content-type": "text/html" } });
const failure = () => HttpResponse.json({ detail: "Σφάλμα βάσης." }, { status: 500 });
const ok = (path, body) => server.use(http.get(`${API}${path}`, () => HttpResponse.json(body)));

const wrap = (el) => render(
  <MemoryRouter><AuthProvider>{el}</AuthProvider><Toaster /></MemoryRouter>,
);

const pages = [
  {
    name: "Autopilot", el: <Autopilot />, testid: "autopilot-error", failing: "/automation/status",
    others: () => { ok("/auth/me", { id: "1", role: "admin" }); ok("/automation/notifications", []); ok("/automation/runs", []); ok("/automation/vat-periods", []); ok("/settings", {}); },
  },
  { name: "Ρυθμίσεις", el: <Settings />, testid: "settings-error", failing: "/settings", others: () => ok("/auth/me", { id: "1", role: "admin" }) },
  { name: "Onboarding", el: <Onboarding />, testid: "onboarding-error", failing: "/settings", others: () => ok("/auth/me", { id: "1", role: "admin" }) },
  { name: "myDATA", el: <MyData />, testid: "mydata-error", failing: "/mydata/status", others: () => { ok("/auth/me", { id: "1", role: "admin" }); ok("/invoices", []); } },
];

describe.each(pages)("$name", ({ el, testid, failing, others }) => {
  const mount = (handler) => {
    others();
    server.use(http.get(`${API}${failing}`, handler));
    return wrap(el);
  };

  it("δείχνει σφάλμα όταν το αίτημα αποτυγχάνει", async () => {
    mount(failure);
    expect(await screen.findByTestId(testid)).toHaveTextContent(/Σφάλμα βάσης/);
    expect(screen.queryByText(/^Φόρτωση/)).not.toBeInTheDocument();
  });

  it("δείχνει σφάλμα όταν ο server απαντά HTML", async () => {
    mount(html);
    expect(await screen.findByTestId(testid)).toHaveTextContent(/μη έγκυρα δεδομένα/);
  });

  it("η επανάληψη ξαναζητά τα δεδομένα", async () => {
    let calls = 0;
    mount(() => { calls += 1; return failure(); });
    await userEvent.setup().click(await screen.findByTestId(`${testid}-retry`));
    await waitFor(() => expect(calls).toBe(2));
    await screen.findByTestId(testid);
  });
});

describe("επαναφόρτωση μετά από ενέργεια", () => {
  const STATUS = { mode: "mock", environment: "sandbox", environment_label: "Sandbox", note: "", pending_count: 1, failed_count: 0, synced_count: 0 };
  const INVOICE = { id: "i1", number: "ΤΠΥ-2026-0001", client_name: "ΠΕΛΑΤΗΣ", status: "issued", mydata_status: "not_sent", total: 124 };

  it("myDATA: αποτυχία της επαναφόρτωσης μετά τον συγχρονισμό δεν διώχνει τα δεδομένα", async () => {
    let statusCalls = 0;
    ok("/auth/me", { id: "1", role: "admin" });
    ok("/invoices", [INVOICE]);
    server.use(
      http.get(`${API}/mydata/status`, () => { statusCalls += 1; return statusCalls === 1 ? HttpResponse.json(STATUS) : failure(); }),
      http.post(`${API}/mydata/sync/i1`, () => HttpResponse.json({ message: "Εστάλη" })),
    );
    wrap(<MyData />);
    await userEvent.setup().click(await screen.findByTestId("sync-invoice-i1"));
    // Η δεύτερη φόρτωση του status αποτυγχάνει: ο χρήστης βλέπει ειδοποίηση, η σελίδα μένει.
    expect(await screen.findByText(/Σφάλμα βάσης/)).toBeInTheDocument();
    expect(statusCalls).toBe(2);
    expect(screen.getByTestId("mydata-page")).toBeInTheDocument();
    expect(screen.queryByTestId("mydata-error")).not.toBeInTheDocument();
  });
});
