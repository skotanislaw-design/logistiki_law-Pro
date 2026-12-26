/**
 * Απάντηση 200 με HTML σε αίτημα API (SPA fallback, proxy) πρέπει να γίνεται σφάλμα, όχι «δεδομένα».
 */
import { render, screen, waitFor } from "@testing-library/react";
import { HttpResponse, http } from "msw";
import { describe, expect, it } from "vitest";

import { AuthProvider, useAuth } from "@/context/AuthContext";
import axios, { API, NON_JSON_MESSAGE, errMsg } from "@/lib/api";
import { server } from "@/test/server";

const html = () => new HttpResponse("<!doctype html><html><body>SPA</body></html>", { headers: { "content-type": "text/html" } });

function Who() {
  const { user } = useAuth();
  return <div data-testid="who">{user === null ? "loading" : user === false ? "anon" : "user"}</div>;
}

describe("απαντήσεις API", () => {
  it("το HTML με status 200 απορρίπτεται με κατανοητό μήνυμα", async () => {
    server.use(http.get(`${API}/clients`, html));
    const err = await axios.get(`${API}/clients`).catch((e) => e);
    expect(err.isNonJson).toBe(true);
    expect(errMsg(err)).toBe(NON_JSON_MESSAGE);
  });

  it("το κανονικό JSON περνάει", async () => {
    server.use(http.get(`${API}/clients`, () => HttpResponse.json([{ id: "1" }])));
    const res = await axios.get(`${API}/clients`);
    expect(res.data).toEqual([{ id: "1" }]);
  });

  it("τα αρχεία (blob) δεν επηρεάζονται", async () => {
    server.use(http.get(`${API}/x/pdf`, () => new HttpResponse("%PDF-1.4", { headers: { "content-type": "application/pdf" } })));
    const res = await axios.get(`${API}/x/pdf`, { responseType: "blob" });
    expect(res.status).toBe(200);
  });

  it("το HTML στο /auth/me δεν θεωρείται συνδεδεμένος χρήστης", async () => {
    server.use(http.get(`${API}/auth/me`, html));
    render(<AuthProvider><Who /></AuthProvider>);
    await waitFor(() => expect(screen.getByTestId("who")).toHaveTextContent("anon"));
  });
});
