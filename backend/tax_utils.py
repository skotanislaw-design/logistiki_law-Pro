"""Φορολογικοί υπολογισμοί: ΦΠΑ τιμολογίων, μισθοδοσία, προθεσμίες.

Δύο συμβάσεις που αξίζει να διαβαστούν πριν αλλάξει κάτι εδώ:

1. **Χρήμα.** Κάθε ποσό περνά από ``Decimal`` και στρογγυλοποιείται στο λεπτό με
   ``ROUND_HALF_UP``. Η ``compute_line_values`` είναι η **μόνη** πηγή αλήθειας για την
   καθαρή αξία και τον ΦΠΑ κάθε γραμμής — από εκεί προκύπτουν το αποθηκευμένο
   τιμολόγιο, το PDF, η χρέωση Stripe και το XML προς την ΑΑΔΕ, ώστε να μη διαφέρουν
   ποτέ μεταξύ τους.

2. **Προθεσμίες.** ``vat_deadline_for_period_end`` απαντά «πότε λήγει η δήλωση αυτής
   της περιόδου»· ``next_vat_deadline`` απαντά «ποια είναι η επόμενη προθεσμία που
   εκκρεμεί σήμερα». Είναι διαφορετικά ερωτήματα και το μπέρδεμά τους έκρυβε την
   επικείμενη προθεσμία από το φορολογικό ημερολόγιο.
"""

import calendar
import os
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

# --------------------------------------------------------------- χρήμα ---

_CENT = Decimal("0.01")

# Οι συντελεστές ΦΠΑ που δέχεται το myDATA (βλ. VAT_CATEGORY στο mydata_client).
VALID_VAT_RATES = (0, 6, 13, 24)


def _money(value) -> Decimal:
    """Στρογγυλοποίηση στο λεπτό, μισού προς τα πάνω (λογιστική σύμβαση)."""
    return Decimal(str(value)).quantize(_CENT, rounding=ROUND_HALF_UP)


def _attr(item, name, default=None):
    """Οι γραμμές έρχονται άλλοτε ως Pydantic models και άλλοτε ως dicts."""
    if hasattr(item, name):
        return getattr(item, name)
    return item.get(name, default)


def compute_line_values(line_items) -> list[dict]:
    """Καθαρή αξία και ΦΠΑ ανά γραμμή, στρογγυλοποιημένα στο λεπτό.

    Η στρογγυλοποίηση γίνεται **ανά γραμμή** και τα σύνολα προκύπτουν ως άθροισμα
    στρογγυλοποιημένων τιμών — έτσι ακριβώς τα δέχεται και τα επαληθεύει το myDATA
    (άθροισμα ``vatAmount`` γραμμών = ``totalVatAmount``).
    """
    values = []
    for item in line_items or []:
        qty = Decimal(str(_attr(item, "quantity", 1) or 0))
        price = Decimal(str(_attr(item, "unit_price", 0) or 0))
        rate = int(_attr(item, "vat_rate", 24) or 0)
        net = _money(qty * price)
        values.append({"net": net, "vat": _money(net * Decimal(rate) / Decimal(100)), "rate": rate})
    return values


def calculate_invoice_totals(line_items: list) -> dict:
    """Σύνολα τιμολογίου. Επιστρέφει float για συμβατότητα με Mongo/JSON."""
    lines = compute_line_values(line_items)
    subtotal = sum((ln["net"] for ln in lines), Decimal("0"))
    breakdown: dict[str, Decimal] = {}
    for ln in lines:
        key = str(ln["rate"])
        breakdown[key] = breakdown.get(key, Decimal("0")) + ln["vat"]
    vat_total = sum(breakdown.values(), Decimal("0"))
    return {
        "subtotal": float(subtotal),
        "vat_amount": float(vat_total),
        "total": float(subtotal + vat_total),
        "vat_breakdown": {k: float(v) for k, v in breakdown.items()},
    }


# ------------------------------------------------------------------ ΑΦΜ ---


def afm_check_digit(prefix8: str) -> int:
    """Το ψηφίο ελέγχου για τα οκτώ πρώτα ψηφία ενός ΑΦΜ.

    Στάθμιση με δυνάμεις του 2 από αριστερά (2^8 … 2^1), υπόλοιπο modulo 11, και
    modulo 10 ώστε το υπόλοιπο 10 να αποδίδει ψηφίο 0.
    """
    total = sum(int(prefix8[i]) * 2 ** (8 - i) for i in range(8))
    return (total % 11) % 10


def is_valid_afm(afm: str) -> bool:
    """Έλεγχος ελληνικού ΑΦΜ: εννέα ψηφία και σωστό ψηφίο ελέγχου.

    Πιάνει το συνηθισμένο λάθος πληκτρολόγησης — ένα ψηφίο αλλαγμένο ή δύο
    αντιστραμμένα — τη στιγμή της καταχώρισης, αντί να το ανακαλύψει η ΑΑΔΕ κατά τη
    διαβίβαση, όταν το τιμολόγιο έχει ήδη εκδοθεί.

    Το ΑΦΜ μένει **συμβολοσειρά**: τα αρχικά μηδενικά είναι έγκυρα και ο μετασχηματισμός
    σε ακέραιο θα τα κατέστρεφε. Το «000000000» ικανοποιεί τον αλγόριθμο αλλά δεν είναι
    ΑΦΜ, και απορρίπτεται ρητά.
    """
    afm = (afm or "").strip()
    if len(afm) != 9 or not afm.isdigit() or afm == "000000000":
        return False
    return afm_check_digit(afm[:8]) == int(afm[8])


def afm_error(afm: str, label: str = "ΑΦΜ") -> str:
    """Μήνυμα που λέει τι ακριβώς φταίει — όχι απλώς «μη έγκυρο»."""
    value = (afm or "").strip()
    if not value.isdigit():
        return f"Το {label} «{value}» περιέχει μη αριθμητικούς χαρακτήρες."
    if len(value) != 9:
        return (f"Το {label} «{value}» έχει {len(value)} ψηφία — το ελληνικό ΑΦΜ έχει 9. "
                "Ελέγξτε μήπως λείπει ή περισσεύει ψηφίο.")
    return (f"Το {label} «{value}» έχει λάθος ψηφίο ελέγχου. "
            "Συνήθως πρόκειται για ένα ψηφίο αλλαγμένο ή δύο αντιστραμμένα.")


# ---------------------------------------------------------- μισθοδοσία ---

# ΠΡΟΣΟΧΗ: οι παράμετροι αυτής της ενότητας αλλάζουν με νόμο/υπουργική απόφαση.
# Το ``TAX_PARAMS_YEAR`` είναι το φορολογικό έτος για το οποίο έχουν επαληθευτεί· το
# test_unit_tax_params_2026.py αποτυγχάνει από 1/2 του επόμενου έτους ώστε η ετήσια
# ενημέρωση να μη ξεχαστεί σιωπηλά (αυτό συνέβη με την κλίμακα του 2025).
TAX_PARAMS_YEAR = 2026

# Κλίμακα φόρου εισοδήματος 2026 (μισθωτοί, συνταξιούχοι, επιχειρηματική δραστηριότητα):
# ν.5246/2025 (ΦΕΚ Α΄ 198/2025), άρθρο 3 — 9/20/26/34/39/44%. Ο 39% ισχύει για 40.000–60.000 €.
# ΔΕΝ περιλαμβάνονται οι μειωμένοι συντελεστές ανά εξαρτώμενο τέκνο (ν.5246/2025 και
# ν.5355/2026 άρθρο 4 — μηδενικός συντελεστής για 3 τέκνα) ούτε οι ηλικιακοί (έως 30 ετών).
TAX_BRACKETS = [
    (10000, 0.09),
    (20000, 0.20),
    (30000, 0.26),
    (40000, 0.34),
    (60000, 0.39),
    (float("inf"), 0.44),
]

# Μείωση φόρου άρθρου 16 ΚΦΕ ανά αριθμό εξαρτώμενων τέκνων — πηγή: minfin.gov.gr
# («Φορολογία Εισοδήματος»): 777 / 900 / 1.120 / 1.340 / 1.580 / 1.780 €, και +220 € για
# κάθε τέκνο πάνω από πέντε.
TAX_CREDIT_BY_DEPENDENTS = {0: 777, 1: 900, 2: 1120, 3: 1340, 4: 1580, 5: 1780}
TAX_CREDIT_PER_EXTRA_CHILD = 220

# Εισφορές μισθωτών ιδιωτικού τομέα — ανάλυση ανά κλάδο (σε % επί των αποδοχών).
# ΕΠΑΛΗΘΕΥΜΕΝΑ από πρωτογενή πηγή (13.12.2026):
#   κύρια σύνταξη 6,67 / 13,33 και επικουρική 3 / 3 → ypergasias.gov.gr (ν.5293/2026)·
#   ανεργία 1,2 / 1,2, ΕΛΕΚΠ 0,10 / 0,06, ΟΕΕ 0,35 (εργαζ.), λογ. αφερεγγυότητας 0,15 (εργοδ.)
#   → άρθρο 5 ν.4997/2022 όπως αναδιατυπώνεται στο άρθρο 21 ν.5355/2026.
#   υγεία 2,05 / 4,05 → εγκύκλιος e-ΕΦΚΑ 38/2024 (ισχύς από 1.1.2025): συνολικά 6,10% =
#   5,45% σε είδος (1,65 ασφαλισμένος + 3,80 εργοδότης) + 0,65% σε χρήμα (0,40 + 0,25).
#   Η εγκύκλιος 10/2020 (2,55 / 4,55) έπαψε να ισχύει τον 1.1.2025 (−0,50 και στις δύο
#   πλευρές). Ο πίνακας ποσοστών 2026 δευτερεύουσας πηγής (katharosmisthos.gr) δίνει τα ίδια
#   2,05 / 4,05· δεν βρέθηκε μεταγενέστερη αλλαγή για το 2026. Το κείμενο της 38/2024 διαβάστηκε
#   από παράθεμα του enikonomia.gr (25.12.2024), όχι από το PDF του e-ΕΦΚΑ — αν θες πλήρη
#   πρωτογενή τεκμηρίωση, ανάκτησέ το από e-efka.gov.gr → «Εγκύκλιοι και Γενικά Έγγραφα».
# Από 1.4.2027 η εισφορά ανεργίας του εργαζομένου πέφτει σε 0,70 (ίδιο άρθρο 21)· δεν έχει
# ενσωματωθεί γιατί ο υπολογισμός δεν έχει ημερομηνία ισχύος.
# Σύνολα 2026: εργαζόμενος 13,37%, εργοδότης 21,79% (χωρίς εργατικό ατύχημα).
EMPLOYEE_EFKA_COMPONENTS = {
    "kyria": 0.0667, "epikouriki": 0.03, "ygeia": 0.0205,
    "anergia": 0.012, "elekp": 0.0010, "oee": 0.0035,
}
EMPLOYER_EFKA_COMPONENTS = {
    "kyria": 0.1333, "epikouriki": 0.03, "ygeia": 0.0405,
    "anergia": 0.012, "elekp": 0.0006, "afereggyotita": 0.0015,
}
EMPLOYEE_EFKA_RATE = round(sum(EMPLOYEE_EFKA_COMPONENTS.values()), 4)  # 0,1337
EMPLOYER_EFKA_RATE = round(sum(EMPLOYER_EFKA_COMPONENTS.values()), 4)  # 0,2179

# Ανώτατο όριο ασφαλιστέων αποδοχών (πλαφόν) ανά μήνα: 7.761,94 € από 1/1/2026
# (ΥΑ Δ.15/Δ΄/1865/23-01-2026, ΦΕΚ Β΄ 318/29-01-2026, εγκύκλιος e-ΕΦΚΑ 4/2026).
EFKA_MONTHLY_CEILING = float(os.environ.get("EFKA_MONTHLY_CEILING", "7761.94"))


def tax_credit_base(dependents: int) -> int:
    """Η πλήρης μείωση φόρου του άρθρου 16 για τον δοσμένο αριθμό εξαρτώμενων τέκνων."""
    n = max(int(dependents or 0), 0)
    if n in TAX_CREDIT_BY_DEPENDENTS:
        return TAX_CREDIT_BY_DEPENDENTS[n]
    top = max(TAX_CREDIT_BY_DEPENDENTS)
    return TAX_CREDIT_BY_DEPENDENTS[top] + TAX_CREDIT_PER_EXTRA_CHILD * (n - top)


def _tax_credit(dependents: int, taxable_annual: float) -> float:
    """Μείωση φόρου άρθρου 16 ΚΦΕ: 20 € ανά 1.000 € εισοδήματος πάνω από 12.000 €.

    Για φορολογούμενους με πέντε τέκνα και άνω η μείωση δεν περιορίζεται.
    Η περικοπή υπολογίζεται ανά ΠΛΗΡΗ χιλιάδα — αν η ΑΑΔΕ τη θέλει αναλογικά διαφέρει
    έως 19,99 €/έτος· δεν έχει επαληθευτεί σε πρωτογενή πηγή και δεν αλλάζει εδώ.
    """
    base = tax_credit_base(dependents)
    if taxable_annual <= 12000 or int(dependents or 0) >= 5:
        return base
    reduction = ((taxable_annual - 12000) // 1000) * 20
    return max(0, base - reduction)


def calculate_progressive_tax(annual_income: float) -> float:
    tax = 0.0
    lower = 0.0
    for upper, rate in TAX_BRACKETS:
        if annual_income <= lower:
            break
        taxable_in_bracket = min(annual_income, upper) - lower
        tax += taxable_in_bracket * rate
        lower = upper
    return tax


def calculate_payroll(gross_salary: float, dependents: int = 0) -> dict:
    # Οι εισφορές υπολογίζονται μέχρι το πλαφόν· ο φόρος επί όλων των αποδοχών.
    contributory_base = min(float(gross_salary), EFKA_MONTHLY_CEILING)
    employee_efka = round(contributory_base * EMPLOYEE_EFKA_RATE, 2)
    employer_efka = round(contributory_base * EMPLOYER_EFKA_RATE, 2)
    taxable_income = round(gross_salary - employee_efka, 2)
    annual_taxable = taxable_income * 14
    annual_tax = calculate_progressive_tax(annual_taxable)
    credit = _tax_credit(dependents, annual_taxable)
    annual_tax_after_credit = max(0, annual_tax - credit)
    income_tax = round(annual_tax_after_credit / 14, 2)
    net_salary = round(gross_salary - employee_efka - income_tax, 2)
    employer_total_cost = round(gross_salary + employer_efka, 2)
    return {
        "gross_salary": gross_salary,
        "employee_efka": employee_efka,
        "employer_efka": employer_efka,
        "taxable_income": taxable_income,
        "income_tax": income_tax,
        "tax_credit": round(credit / 14, 2),
        "net_salary": net_salary,
        "employer_total_cost": employer_total_cost,
    }


# ---------------------------------------------------------- προθεσμίες ---


def _last_business_day(year: int, month: int) -> date:
    last_day = calendar.monthrange(year, month)[1]
    d = date(year, month, last_day)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def _end_of_month(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def _shift_months(d: date, months: int) -> date:
    """Μετακινεί κατά ``months`` και επιστρέφει την τελευταία ημέρα του μήνα."""
    total = (d.year * 12 + d.month - 1) + months
    return _end_of_month(total // 12, total % 12 + 1)


def vat_period_end(day: date, vat_period: str = "monthly") -> date:
    """Η λήξη της περιόδου ΦΠΑ που περιέχει την ``day``."""
    if vat_period == "quarterly":
        return _end_of_month(day.year, ((day.month - 1) // 3) * 3 + 3)
    return _end_of_month(day.year, day.month)


def vat_deadline_for_period_end(period_end: date, vat_period: str = "monthly") -> date:
    """Προθεσμία υποβολής & πληρωμής για την περίοδο που έληξε στο ``period_end``.

    Τελευταία εργάσιμη ημέρα του επόμενου μήνα από τη λήξη της περιόδου — ίδιος
    κανόνας για μηνιαία και τριμηνιαία δήλωση.
    """
    nxt = _shift_months(period_end, 1)
    return _last_business_day(nxt.year, nxt.month)


def next_vat_deadline(today: date, vat_period: str = "monthly") -> date:
    """Η επόμενη προθεσμία ΦΠΑ που **δεν έχει ακόμη παρέλθει**.

    Δεν είναι η προθεσμία της περιόδου που διανύουμε: στις 10/09 με μηνιαίο ΦΠΑ
    εκκρεμεί η δήλωση **Αυγούστου**, με προθεσμία την τελευταία εργάσιμη του
    Σεπτεμβρίου. Ο παλιός υπολογισμός επέστρεφε την τελευταία εργάσιμη του
    Οκτωβρίου και έκρυβε εντελώς την επικείμενη προθεσμία.
    """
    step = 3 if vat_period == "quarterly" else 1
    # Η πρώτη περίοδος που μπορεί να εκκρεμεί είναι η προηγούμενη από την τρέχουσα.
    period_end = _shift_months(vat_period_end(today, vat_period), -step)
    for _ in range(4):
        due = vat_deadline_for_period_end(period_end, vat_period)
        if due >= today:
            return due
        period_end = _shift_months(period_end, step)
    return vat_deadline_for_period_end(period_end, vat_period)


def next_efka_deadline(today: date) -> date:
    """Τελευταία εργάσιμη του μήνα· αν έχει ήδη παρέλθει, του επόμενου."""
    due = _last_business_day(today.year, today.month)
    if due >= today:
        return due
    nxt = _shift_months(today.replace(day=1), 1)
    return _last_business_day(nxt.year, nxt.month)


def next_withholding_deadline(today: date) -> date:
    """Απόδοση ΦΜΥ: τελευταία εργάσιμη του **δεύτερου** μήνα από την παρακράτηση
    (άρθρο 60 ΚΦΕ) — διακριτή προθεσμία από τις εισφορές ΕΦΚΑ."""
    due_month = _shift_months(today.replace(day=1), 2)
    due = _last_business_day(due_month.year, due_month.month)
    if due >= today:
        return due
    nxt = _shift_months(due_month, 1)
    return _last_business_day(nxt.year, nxt.month)


def generate_tax_calendar(today: date, vat_period: str = "monthly") -> list:
    vat_deadline = next_vat_deadline(today, vat_period)
    efka_deadline = next_efka_deadline(today)
    items = [
        {
            "title": "Υποβολή & Πληρωμή ΦΠΑ",
            "description": f"Δήλωση ΦΠΑ ({'μηνιαία' if vat_period == 'monthly' else 'τριμηνιαία'}) στο myDATA / ΑΑΔΕ",
            "due_date": vat_deadline.isoformat(),
            "category": "vat",
        },
        {
            "title": "Πληρωμή Εισφορών ΕΦΚΑ",
            "description": "Ασφαλιστικές εισφορές μισθωτών/απασχολούμενων προηγούμενου μήνα",
            "due_date": efka_deadline.isoformat(),
            "category": "efka",
        },
        {
            "title": "Παρακρατούμενος Φόρος Μισθωτών Υπηρεσιών",
            "description": "Απόδοση παρακρατηθέντος φόρου μισθοδοσίας",
            "due_date": next_withholding_deadline(today).isoformat(),
            "category": "income_tax",
        },
    ]
    return sorted(items, key=lambda x: x["due_date"])
