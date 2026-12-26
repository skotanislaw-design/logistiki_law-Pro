import axios from "axios";

export const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

axios.defaults.withCredentials = true;

export const NON_JSON_MESSAGE =
  "Ο server απάντησε με μη έγκυρα δεδομένα (HTML αντί για JSON). Ελέγξτε ότι το backend τρέχει και δοκιμάστε ξανά.";

// Ένας proxy ή το SPA fallback μπορεί να απαντήσει 200 με HTML σε αίτημα API. Χωρίς αυτόν τον έλεγχο
// το axios δίνει string, οι σελίδες το αποθηκεύουν ως δεδομένα και σκάνε στο πρώτο `.map`/`.length`
// (λευκή οθόνη), ενώ το AuthContext θα έβλεπε το HTML ως συνδεδεμένο χρήστη. Εδώ γίνεται σφάλμα,
// ώστε να το πιάσει το `.catch` που έχει ήδη κάθε κλήση. Τα blob/arraybuffer (PDF, αρχεία) δεν αφορούνται.
axios.interceptors.response.use((res) => {
  const type = String(res.headers?.["content-type"] || "").toLowerCase();
  const wantsJson = !res.config?.responseType || res.config.responseType === "json";
  if (wantsJson && type.includes("text/html")) {
    const err = new Error(NON_JSON_MESSAGE);
    err.response = { ...res, data: { detail: NON_JSON_MESSAGE } };
    err.isNonJson = true;
    return Promise.reject(err);
  }
  return res;
});

export function formatApiErrorDetail(detail) {
  if (detail == null) return "Κάτι πήγε στραβά. Δοκιμάστε ξανά.";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail))
    return detail.map((e) => (e && typeof e.msg === "string" ? e.msg : JSON.stringify(e))).filter(Boolean).join(" ");
  if (detail && typeof detail.msg === "string") return detail.msg;
  return String(detail);
}

export function errMsg(e) {
  return formatApiErrorDetail(e.response?.data?.detail) || e.message;
}

export const money = (v) =>
  new Intl.NumberFormat("el-GR", { style: "currency", currency: "EUR" }).format(v || 0);

export const dateFmt = (v) => {
  if (!v) return "-";
  try {
    return new Date(v).toLocaleDateString("el-GR");
  } catch {
    return v;
  }
};

export default axios;
