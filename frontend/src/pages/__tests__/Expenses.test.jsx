/**
 * Κάθε δαπάνη γράφεται μία φορά: διπλή εγγραφή σημαίνει διπλό έξοδο και διπλό ΦΠΑ εισροών.
 */
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse, delay, http } from "msw";
import { beforeEach, describe, expect, it, onTestFinished, vi } from "vitest";

import { Toaster } from "@/components/ui/sonner";
import Expenses from "@/pages/Expenses";
import { server } from "@/test/server";

const API = "http://localhost:8001/api";
const SAVED = { id: "1", vendor: "ΔΕΗ", date: "2026-12-01", amount: 124, vat_amount: 24, vat_rate: 24, category: "Λοιπά", description: "", source: "manual" };
let sent;

beforeEach(() => {
  sent = [];
  server.use(
    http.get(`${API}/expenses`, () => HttpResponse.json([SAVED])),
    http.get(`${API}/expenses/payables`, () => HttpResponse.json({ items: [], total: 0, overdue_total: 0 })),
    http.post(`${API}/expenses`, async ({ request }) => {
      sent.push(await request.json());
      await delay(50);
      return HttpResponse.json({ ...SAVED, id: "2" });
    }),
  );
  render(<><Expenses /><Toaster /></>);
});

async function openNewExpense(user, vendor = "ΟΤΕ") {
  await user.click(await screen.findByTestId("new-expense-button"));
  await user.type(await screen.findByTestId("expense-vendor-input"), vendor);
}

describe("Δαπάνες", () => {
  it("το διπλό κλικ στην «Αποθήκευση» στέλνει τη δαπάνη μία φορά", async () => {
    const user = userEvent.setup();
    await openNewExpense(user);
    await user.dblClick(screen.getByTestId("save-expense-button"));
    await waitFor(() => expect(screen.queryByTestId("save-expense-button")).not.toBeInTheDocument());
    expect(sent.map((e) => e.vendor)).toEqual(["ΟΤΕ"]);
  });

  it.each([
    ["αποθηκεύτηκε", "Αποθήκευση", 1],
    ["ακυρώθηκε", "Ακύρωση", 0],
  ])("όσο σβήνει το παράθυρο, η «Αποθήκευση» δεν στέλνει τη δαπάνη που μόλις %s", async (_, button, times) => {
    // Στο jsdom το παράθυρο χάνεται αμέσως, γιατί δεν υπάρχουν animations. Δηλώνουμε ένα, ώστε να μείνει όπως στον browser.
    const styles = window.getComputedStyle;
    const spy = vi.spyOn(window, "getComputedStyle").mockImplementation((el, ...rest) =>
      Object.defineProperty(styles.call(window, el, ...rest), "animationName", { get: () => (el.dataset?.state === "closed" ? "exit" : "none") }));
    onTestFinished(() => spy.mockRestore());
    const user = userEvent.setup();
    await openNewExpense(user);
    await user.click(screen.getByRole("button", { name: button }));
    await waitFor(() => expect(screen.getByRole("dialog", { hidden: true })).toHaveAttribute("data-state", "closed"));
    await user.click(screen.getByTestId("save-expense-button"));
    await delay(100);
    expect(sent).toHaveLength(times);
  });

  it("αποθήκευση που άργησε δεν κλείνει το παράθυρο της επόμενης δαπάνης", async () => {
    let answer;
    const answered = new Promise((resolve) => { answer = resolve; });
    server.use(http.post(`${API}/expenses`, async ({ request }) => {
      sent.push(await request.json());
      await answered;
      return HttpResponse.json({ ...SAVED, id: "2" });
    }, { once: true }));
    const user = userEvent.setup();
    await openNewExpense(user, "ΔΕΗ");
    await user.click(screen.getByTestId("save-expense-button"));
    await user.click(screen.getByRole("button", { name: "Ακύρωση" }));
    await openNewExpense(user, "ΟΤΕ");
    answer();
    await screen.findByText("Το έξοδο καταχωρήθηκε");
    expect(screen.getByTestId("expense-vendor-input")).toHaveValue("ΟΤΕ");
    await user.click(screen.getByTestId("save-expense-button"));
    await waitFor(() => expect(sent.map((e) => e.vendor)).toEqual(["ΔΕΗ", "ΟΤΕ"]));
  });

  it("αν αποτύχει η αποθήκευση, η φόρμα μένει ανοιχτή και ξαναστέλνεται", async () => {
    server.use(http.post(`${API}/expenses`, () => HttpResponse.json({ detail: "Σφάλμα server" }, { status: 500 }), { once: true }));
    const user = userEvent.setup();
    await openNewExpense(user);
    await user.click(screen.getByTestId("save-expense-button"));
    await screen.findByText("Σφάλμα server");
    await user.click(screen.getByTestId("save-expense-button"));
    await waitFor(() => expect(sent.map((e) => e.vendor)).toEqual(["ΟΤΕ"]));
  });

  it("αν δεν διαβαστεί η απόδειξη, η φόρμα είναι κενή και δεν κρατά την προηγούμενη δαπάνη", async () => {
    server.use(http.post(`${API}/expenses/ocr-parse`, () => HttpResponse.json({ detail: "Αποτυχία ανάλυσης" }, { status: 500 })));
    const user = userEvent.setup();
    await user.click(await screen.findByTestId("edit-expense-1"));
    await user.click(screen.getByRole("button", { name: "Ακύρωση" }));
    fireEvent.change(screen.getByTestId("ocr-file-input"), { target: { files: [new File(["x"], "r.png", { type: "image/png" })] } });
    await screen.findByText("Αποτυχία ανάλυσης");
    expect(await screen.findByTestId("expense-vendor-input")).toHaveValue("");
    expect(screen.getByTestId("expense-amount-input")).toHaveValue(0);
  });
});
