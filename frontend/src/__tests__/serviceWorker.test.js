/**
 * Μετά από αναβάθμιση ο browser πρέπει να δείχνει τη νέα οθόνη. Ο service worker έδινε τη σελίδα από
 * την cache του, οπότε η παλιά έμενε ώσπου κάποιος να θυμηθεί να αλλάξει το όνομα της cache.
 */
import { readFileSync } from "node:fs";
import { beforeEach, describe, expect, it, vi } from "vitest";

const ORIGIN = "https://nomos.example";
let worker, network, stored, browserCopy;

// Ο πραγματικός service worker με ψεύτικο δίκτυο (null = χωρίς σύνδεση) και ψεύτικη cache. Το browserCopy είναι
// το αντίγραφο που κρατά ο ίδιος ο browser: το δίνει όταν δεν του ζητηθεί έλεγχος στον server, και πάντα για το
// ίδιο το αίτημα της σελίδας, γιατί ο Chrome το απαντά πριν ξεκινήσει ο service worker.
beforeEach(() => {
  worker = {};
  network = {};
  stored = new Map();
  browserCopy = {};
  const path = (request) => new URL(request.url ?? request, ORIGIN).pathname;
  const caches = {
    open: async () => ({ put: async (request, res) => { stored.set(path(request), await res.text()); } }),
    match: async (request) => (stored.has(path(request)) ? new Response(stored.get(path(request))) : undefined),
  };
  const fetch = async (request, init) => {
    const copy = browserCopy[path(request)];
    if (copy && (request.mode === "navigate" || init?.cache !== "no-cache")) return new Response(copy);
    if (!network) throw new TypeError("Failed to fetch");
    const type = path(request).endsWith(".png") ? "image/png" : "text/html";
    return new Response(network[path(request)] ?? network["/"], { headers: { "content-type": type } });
  };
  const self = { location: { origin: ORIGIN }, addEventListener: (type, handler) => { worker[type] = handler; } };
  new Function("self", "caches", "fetch", readFileSync("public/service-worker.js", "utf8"))(self, caches, fetch);
});

/** Τι βλέπει ο browser· undefined όταν ο service worker αφήνει το αίτημα να περάσει απείραχτο. */
async function load(path, mode = "navigate") {
  let answer;
  worker.fetch({ request: { url: ORIGIN + path, method: "GET", mode }, respondWith: (res) => { answer = res; } });
  return (await answer)?.text();
}

describe("Service worker", () => {
  it("δείχνει τη νέα έκδοση από την πρώτη φόρτωση μετά την αναβάθμιση", async () => {
    stored.set("/", "παλιά οθόνη").set("/invoices", "παλιά οθόνη");
    browserCopy = { "/": "παλιά οθόνη", "/invoices": "παλιά οθόνη" };
    network["/"] = "νέα οθόνη";
    expect(await load("/")).toBe("νέα οθόνη");
    expect(await load("/invoices")).toBe("νέα οθόνη");
  });

  it("χωρίς σύνδεση δείχνει την τελευταία έκδοση που φορτώθηκε, από όποια διαδρομή κι αν άνοιξε", async () => {
    stored.set("/", "παλιά οθόνη");
    network = { "/": "νέα οθόνη", "/nomos-logo.png": "εικόνα" };
    await load("/invoices");
    await vi.waitFor(() => expect(stored.get("/")).toBe("νέα οθόνη"));
    await load("/nomos-logo.png");
    network = null;
    expect(await load("/pocket")).toBe("νέα οθόνη");
  });

  it("δεν αγγίζει το API ούτε τον σύνδεσμο του πελάτη, που έχει το token μέσα στη διαδρομή", async () => {
    network["/"] = "σελίδα";
    expect(await load("/portal/token")).toBeUndefined();
    expect(await load("/api/expenses", "cors")).toBeUndefined();
    expect(stored.size).toBe(0);
  });

  it("τα assets έρχονται από την cache", async () => {
    stored.set("/assets/index-abc123.js", "κώδικας");
    network = null;
    expect(await load("/assets/index-abc123.js", "cors")).toBe("κώδικας");
  });
});
