import { Warning } from "@phosphor-icons/react";

/**
 * Οθόνη σφάλματος ολόκληρης σελίδας, για σελίδες που χωρίς τα δεδομένα τους δεν έχουν τι να δείξουν.
 * Αντικαθιστά τη «Φόρτωση...» που προηγουμένως έμενε για πάντα όταν το αίτημα αποτύχαινε.
 */
export function PageError({ title, message, onRetry, testid = "page-error" }) {
  return (
    <div className="lux-card p-6 space-y-3" role="alert" data-testid={testid}>
      <div className="flex items-center gap-2">
        <Warning size={22} className="text-[hsl(var(--destructive))]" />
        <h1 className="font-brand text-2xl font-bold">{title}</h1>
      </div>
      {message && <p className="text-sm text-muted-foreground">{message}</p>}
      {onRetry && (
        <button type="button" className="underline underline-offset-4 text-sm" onClick={onRetry} data-testid={`${testid}-retry`}>
          Δοκιμάστε ξανά
        </button>
      )}
    </div>
  );
}
