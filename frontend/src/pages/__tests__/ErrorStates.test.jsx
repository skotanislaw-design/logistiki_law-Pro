/**
 * ΦΠΑ, Αναλυτικά και Πρόβλεψη Ταμείου δεν έχουν τι να δείξουν χωρίς τα δεδομένα τους. Αν το αίτημα
 * αποτύχει, ο χρήστης πρέπει να βλέπει σφάλμα με «Δοκιμάστε ξανά», όχι «Φόρτωση...» για πάντα.
 */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse, http } from "msw";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import Analytics from "@/pages/Analytics";
import CashFlow from "@/pages/CashFlow";
import Vat from "@/pages/Vat";
import { server } from "@/test/server";

const API = "http://localhost:8001/api";
const html = () => new HttpResponse("<!doctype html><html><body>SPA</body></html>", { headers: { "content-type": "text/html" } });
const expired = () => HttpResponse.json({ detail: "Η συνεδρία έληξε." }, { status: 401 });

const pages = [
  { name: "ΦΠΑ", Page: Vat, testid: "vat-error", failing: ["/dashboard/summary"], ok: { "/settings": {} } },
  { name: "Αναλυτικά", Page: Analytics, testid: "analytics-error", failing: ["/analytics/profitability"], ok: {} },
  { name: "Πρόβλεψη Ταμείου", Page: CashFlow, testid: "cashflow-error", failing: ["/analytics/cashflow"], ok: { "/analytics/insights": {} } },
];

describe.each(pages)("$name", ({ Page, testid, failing, ok }) => {
  const mount = (handler) => {
    failing.forEach((path) => server.use(http.get(`${API}${path}`, handler)));
    Object.entries(ok).forEach(([path, body]) => server.use(http.get(`${API}${path}`, () => HttpResponse.json(body))));
    return render(<MemoryRouter><Page /></MemoryRouter>);
  };

  it("δείχνει σφάλμα όταν το αίτημα αποτυγχάνει", async () => {
    mount(expired);
    expect(await screen.findByTestId(testid)).toHaveTextContent(/Η συνεδρία έληξε/);
    expect(screen.queryByText(/Φόρτωση/)).not.toBeInTheDocument();
  });

  it("δείχνει σφάλμα όταν ο server απαντά HTML", async () => {
    mount(html);
    expect(await screen.findByTestId(testid)).toHaveTextContent(/μη έγκυρα δεδομένα/);
  });

  it("το «Δοκιμάστε ξανά» ξαναζητά τα δεδομένα", async () => {
    let calls = 0;
    mount(() => { calls += 1; return expired(); });
    const user = userEvent.setup();
    await user.click(await screen.findByTestId(`${testid}-retry`));
    await screen.findByTestId(testid);
    expect(calls).toBe(2);
  });
});
