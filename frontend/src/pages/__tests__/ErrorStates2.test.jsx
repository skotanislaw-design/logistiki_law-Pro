/**
 * Φορολογικό Ημερολόγιο, Υπόθεση και Πύλη Πελάτη: σε αποτυχία φόρτωσης δείχνουν σφάλμα
 * (με επανάληψη όπου έχει νόημα), όχι «Φόρτωση...» για πάντα ή λευκή οθόνη.
 */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse, http } from "msw";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { Toaster } from "@/components/ui/sonner";
import CaseDetail from "@/pages/CaseDetail";
import ClientPortal from "@/pages/ClientPortal";
import TaxCalendar from "@/pages/TaxCalendar";
import { server } from "@/test/server";

const API = "http://localhost:8001/api";
const html = () => new HttpResponse("<!doctype html><html><body>SPA</body></html>", { headers: { "content-type": "text/html" } });
const serverError = () => HttpResponse.json({ detail: "Σφάλμα βάσης." }, { status: 500 });

describe("Φορολογικό Ημερολόγιο", () => {
  const mount = () => render(<MemoryRouter><TaxCalendar /></MemoryRouter>);

  it("δείχνει σφάλμα και δεν μένει στη «Φόρτωση...»", async () => {
    server.use(http.get(`${API}/tax-calendar`, serverError));
    mount();
    expect(await screen.findByTestId("tax-calendar-error")).toHaveTextContent(/Σφάλμα βάσης/);
    expect(screen.queryByText(/^Φόρτωση/)).not.toBeInTheDocument();
  });

  it("δείχνει σφάλμα όταν ο server απαντά HTML", async () => {
    server.use(http.get(`${API}/tax-calendar`, html));
    mount();
    expect(await screen.findByTestId("tax-calendar-error")).toHaveTextContent(/μη έγκυρα δεδομένα/);
  });

  it("η επανάληψη ξαναζητά τα δεδομένα", async () => {
    let calls = 0;
    server.use(http.get(`${API}/tax-calendar`, () => { calls += 1; return serverError(); }));
    mount();
    await userEvent.setup().click(await screen.findByTestId("tax-calendar-error-retry"));
    await screen.findByTestId("tax-calendar-error");
    expect(calls).toBe(2);
  });
});

describe("Υπόθεση", () => {
  const mount = () => render(
    <MemoryRouter initialEntries={["/cases/c1"]}>
      <Routes>
        <Route path="/cases/:id" element={<CaseDetail />} />
        <Route path="/cases" element={<div data-testid="cases-list">Λίστα υποθέσεων</div>} />
      </Routes>
      <Toaster />
    </MemoryRouter>,
  );
  const hearings = () => server.use(http.get(`${API}/hearings`, () => HttpResponse.json([])));

  it("προσωρινό σφάλμα: μένει στη σελίδα με επανάληψη", async () => {
    hearings();
    server.use(http.get(`${API}/cases/c1`, serverError));
    mount();
    expect(await screen.findByTestId("case-error")).toHaveTextContent(/Σφάλμα βάσης/);
    expect(screen.queryByTestId("cases-list")).not.toBeInTheDocument();
  });

  it("απάντηση HTML: σφάλμα με επανάληψη, όχι λευκή οθόνη", async () => {
    hearings();
    server.use(http.get(`${API}/cases/c1`, html));
    mount();
    expect(await screen.findByTestId("case-error")).toHaveTextContent(/μη έγκυρα δεδομένα/);
  });

  it("υπόθεση που δεν υπάρχει (404): γυρνά στη λίστα", async () => {
    hearings();
    server.use(http.get(`${API}/cases/c1`, () => HttpResponse.json({ detail: "Η υπόθεση δεν βρέθηκε." }, { status: 404 })));
    mount();
    expect(await screen.findByTestId("cases-list")).toBeInTheDocument();
  });
});

describe("Πύλη Πελάτη", () => {
  const TOKEN = "tok-123";
  const mount = () => render(
    <MemoryRouter initialEntries={[`/portal/${TOKEN}`]}>
      <Routes><Route path="/portal/:token" element={<ClientPortal />} /></Routes>
    </MemoryRouter>,
  );

  it("απάντηση HTML: φιλικό μήνυμα προς τον πελάτη, χωρίς τεχνικές λεπτομέρειες, με επανάληψη", async () => {
    server.use(http.get(`${API}/portal/${TOKEN}`, html));
    mount();
    const box = await screen.findByTestId("portal-error");
    expect(box).toHaveTextContent(/δεν είναι διαθέσιμη/);
    expect(box).not.toHaveTextContent(/HTML|backend|JSON/);
    expect(screen.getByTestId("portal-error-retry")).toBeInTheDocument();
  });

  it("άκυρος σύνδεσμος (404): εξήγηση χωρίς επανάληψη, με παραπομπή στο γραφείο", async () => {
    server.use(http.get(`${API}/portal/${TOKEN}`, () => HttpResponse.json({ detail: "Ο σύνδεσμος έχει λήξει." }, { status: 404 })));
    mount();
    const box = await screen.findByTestId("portal-error");
    expect(box).toHaveTextContent(/έχει λήξει/);
    expect(box).toHaveTextContent(/επικοινωνήστε με το γραφείο/);
    expect(screen.queryByTestId("portal-error-retry")).not.toBeInTheDocument();
  });
});
