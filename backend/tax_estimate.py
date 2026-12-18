"""Φόρος και ΕΦΚΑ ελεύθερου επαγγελματία (δικηγόρου) — εκτίμηση χρήσης.

Μεταφέρθηκε από τον ΑΡΙΣΤΕΙΔΗ μόνο ό,τι επαληθεύτηκε σε πρωτογενή πηγή:

* ΕΦΚΑ μη μισθωτών 2026: εγκύκλιος e-ΕΦΚΑ 6/2026 (03/02/2026) — κύρια σύνταξη + υγεία,
  επικουρική και εφάπαξ (ΥΑ Δ.15/Δ΄/1865, αναπροσαρμογή +2,5%).
* Κλίμακα φόρου: ``tax_utils.TAX_BRACKETS`` (ν.5246/2025).

ΔΕΝ μεταφέρθηκαν (δεν έχουν επαληθευτεί): χαρτόσημο 2,4% + ΟΓΑ 20%, δικαστικά ένσημα,
γραμμάτια προκαταβολής 15%. Το ποσοστό προκαταβολής φόρου ΔΕΝ είναι σταθερά: ο
ν.5355/2026 (άρθρο 12) το μειώνει και η ΑΑΔΕ Ο.3055/19-11-2026 κοινοποιεί τη διάταξη·
ο καλών το δίνει ρητά ώστε να μη χρησιμοποιηθεί σιωπηλά το παλιό 55%.

Όλα τα ποσά περνούν από ``Decimal`` με ROUND_HALF_UP, όπως στο ``tax_utils``.
"""
from __future__ import annotations

from decimal import Decimal

from tax_utils import TAX_BRACKETS, TAX_PARAMS_YEAR, _money

# Μηνιαίες εισφορές €/μήνα (κύρια σύνταξη, υγεία — χρήμα+είδος, σύνολο).
EFKA_SE_MAIN_2026: dict[str, dict[str, Decimal]] = {
    "1": {"pension": Decimal("185.09"), "health": Decimal("65.68"), "total": Decimal("250.77")},
    "2": {"pension": Decimal("222.12"), "health": Decimal("78.81"), "total": Decimal("300.93")},
    "3": {"pension": Decimal("281.82"), "health": Decimal("78.81"), "total": Decimal("360.63")},
    "4": {"pension": Decimal("354.66"), "health": Decimal("78.81"), "total": Decimal("433.47")},
    "5": {"pension": Decimal("440.64"), "health": Decimal("78.81"), "total": Decimal("519.45")},
    "6": {"pension": Decimal("597.06"), "health": Decimal("78.81"), "total": Decimal("675.87")},
    # Ειδική κατηγορία νέων επαγγελματιών (πρώτη πενταετία)
    "special": {"pension": Decimal("111.06"), "health": Decimal("39.40"), "total": Decimal("150.46")},
}
EFKA_SE_AUXILIARY_2026 = {"1": Decimal("46.57"), "2": Decimal("56.13"), "3": Decimal("66.88")}
EFKA_SE_LUMPSUM_2026 = {"1": Decimal("31.05"), "2": Decimal("37.02"), "3": Decimal("44.18")}
# Εισφορά ΟΑΕΔ που εισπράττεται μαζί με τις εισφορές ΕΦΚΑ (εγκύκλιος e-ΕΦΚΑ 6/2026).
# ΔΕΝ ανήκει στο ``monthly_total`` (εισφορές ΕΦΚΑ)· φαίνεται χωριστά στα ``*_payable``.
EFKA_SE_OAED_2026 = Decimal("10.00")


def efka_self_employed_monthly(category: str = "1", auxiliary: str | None = "1",
                               lumpsum: str | None = "1") -> dict:
    """Μηνιαία και ετήσια εισφορά ΕΦΚΑ μη μισθωτού. ``auxiliary``/``lumpsum`` = None για παράλειψη."""
    if category not in EFKA_SE_MAIN_2026:
        raise ValueError(f"Άγνωστη ασφαλιστική κατηγορία «{category}» (έγκυρες: {', '.join(EFKA_SE_MAIN_2026)})")
    for label, value, table in (("επικουρικής", auxiliary, EFKA_SE_AUXILIARY_2026),
                                ("εφάπαξ", lumpsum, EFKA_SE_LUMPSUM_2026)):
        if value is not None and value not in table:
            raise ValueError(f"Άγνωστη κατηγορία {label} «{value}» (έγκυρες: {', '.join(table)})")
    main = EFKA_SE_MAIN_2026[category]["total"]
    aux = EFKA_SE_AUXILIARY_2026[auxiliary] if auxiliary is not None else Decimal("0")
    lump = EFKA_SE_LUMPSUM_2026[lumpsum] if lumpsum is not None else Decimal("0")
    monthly = main + aux + lump
    return {
        "year": TAX_PARAMS_YEAR,
        "category": category,
        "main": float(main),
        "auxiliary": float(aux),
        "lumpsum": float(lump),
        "monthly_total": float(monthly),
        "yearly_total": float(_money(monthly * 12)),
        "oaed": float(EFKA_SE_OAED_2026),
        "monthly_payable": float(monthly + EFKA_SE_OAED_2026),
        "yearly_payable": float(_money((monthly + EFKA_SE_OAED_2026) * 12)),
    }


def income_tax_breakdown(taxable: float) -> list[dict]:
    """Ανάλυση του φόρου ανά κλιμάκιο, με το ίδιο ``TAX_BRACKETS`` που χρησιμοποιεί η μισθοδοσία."""
    taxable_d = max(Decimal(str(taxable or 0)), Decimal("0"))
    out, lower = [], Decimal("0")
    for upper, rate in TAX_BRACKETS:
        if taxable_d <= lower:
            break
        is_top = upper == float("inf")
        top = taxable_d if is_top else min(taxable_d, Decimal(str(upper)))
        amount = top - lower
        out.append({
            "from": float(lower),
            "to": None if is_top else upper,
            "rate": rate,
            "amount": float(_money(amount)),
            "tax": float(_money(amount * Decimal(str(rate)))),
        })
        if not is_top:
            lower = Decimal(str(upper))
    return out


def estimate_year(net_profit: float, efka_paid: float, *, prepayment_rate: float,
                  prepayment_credit: float = 0.0) -> dict:
    """Εκτίμηση φόρου χρήσης ελεύθερου επαγγελματία.

    net_profit: έσοδα − εκπιπτόμενες δαπάνες (πριν τον ΕΦΚΑ)
    efka_paid:  καταβληθείσες εισφορές ΕΦΚΑ (εκπίπτουν)
    prepayment_rate: ΥΠΟΧΡΕΩΤΙΚΟ και keyword-only — βλ. docstring του module
    prepayment_credit: προκαταβολή προηγούμενου έτους που συμψηφίζεται
    Δεν περιλαμβάνεται τέλος επιτηδεύματος (καταργήθηκε για φυσικά πρόσωπα).
    """
    net = Decimal(str(net_profit or 0))
    efka = Decimal(str(efka_paid or 0))
    taxable = max(net - efka, Decimal("0"))
    brackets = income_tax_breakdown(float(taxable))
    main_tax = sum((Decimal(str(b["tax"])) for b in brackets), Decimal("0"))
    prepayment = _money(main_tax * Decimal(str(prepayment_rate)))
    credit = Decimal(str(prepayment_credit or 0))
    total_due = _money(main_tax + prepayment - credit)
    effective = _money(main_tax / taxable * 100) if taxable > 0 else Decimal("0")
    return {
        "year": TAX_PARAMS_YEAR,
        "net_profit": float(_money(net)),
        "efka_deducted": float(_money(efka)),
        "taxable": float(_money(taxable)),
        "main_tax": float(main_tax),
        "prepayment_rate": prepayment_rate,
        "prepayment": float(prepayment),
        "prepayment_credit": float(_money(credit)),
        "total_due": float(total_due),
        "effective_rate": float(effective),
        "brackets": brackets,
    }
