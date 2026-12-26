/**
 * Αν ο server (ή ένας proxy) απαντήσει 200 με HTML αντί για JSON, ο Πίνακας Ελέγχου δεν πρέπει
 * να καταρρεύσει σε λευκή οθόνη ούτε να μείνει για πάντα στη «Φόρτωση...».
 */
import { render, screen } from "@testing-library/react";
import { HttpResponse, http } from "msw";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { Toaster } from "@/components/ui/sonner";
import { ViewModeProvider } from "@/context/ViewModeContext";
import Dashboard from "@/pages/Dashboard";
import { server } from "@/test/server";

const API = "http://localhost:8001/api";
const html = () => new HttpResponse("<!doctype html><html><body>SPA</body></html>", { headers: { "content-type": "text/html" } });

function renderDashboard() {
  return render(
    <MemoryRouter>
      <ViewModeProvider><Dashboard /><Toaster /></ViewModeProvider>
    </MemoryRouter>,
  );
}

const summary = {
  income_total: 100, expense_total: 20, vat_due: 5, next_vat_deadline: "2026-12-31", next_efka_deadline: "2026-12-31",
  pending_mydata: 0, draft_invoices: 0, year_income: 100, year_expense: 20, year_profit: 80,
  chart_data: [], recent_invoices: [], recent_expenses: [],
};

describe("Πίνακας Ελέγχου", () => {
  it("δεν καταρρέει όταν το summary επιστρέφει HTML", async () => {
    server.use(
      http.get(`${API}/settings`, html),
      http.get(`${API}/automation/status`, html),
      http.get(`${API}/dashboard/summary`, html),
    );
    renderDashboard();
    expect(await screen.findByTestId("dashboard-error")).toBeInTheDocument();
    expect(screen.queryByTestId("dashboard-loading")).not.toBeInTheDocument();
  });

  it("δείχνει σφάλμα (όχι άπειρη φόρτωση) όταν το summary αποτύχει", async () => {
    server.use(
      http.get(`${API}/settings`, () => HttpResponse.json({})),
      http.get(`${API}/automation/status`, () => HttpResponse.json({ enabled: false, open_items: 0 })),
      http.get(`${API}/dashboard/summary`, () => HttpResponse.json({ detail: "Η συνεδρία έληξε." }, { status: 401 })),
    );
    renderDashboard();
    expect(await screen.findByTestId("dashboard-error")).toBeInTheDocument();
  });

  it("αγνοεί το HTML στο autopilot και δείχνει κανονικά τα δεδομένα", async () => {
    server.use(
      http.get(`${API}/settings`, html),
      http.get(`${API}/automation/status`, html),
      http.get(`${API}/dashboard/summary`, () => HttpResponse.json(summary)),
    );
    renderDashboard();
    expect(await screen.findByTestId("dashboard-page")).toBeInTheDocument();
    expect(screen.queryByTestId("dashboard-autopilot-card")).not.toBeInTheDocument();
  });
});
