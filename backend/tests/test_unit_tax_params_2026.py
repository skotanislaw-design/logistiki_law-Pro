"""Τιμές του νόμου για το φορολογικό έτος 2026 — κάθε αριθμός έχει πηγή.

Πηγές:
* Κλίμακα: ν.5246/2025 (ΦΕΚ Α΄ 198/2025), 9/20/26/34/39/44%.
* Μείωση φόρου άρθρου 16 ΚΦΕ: minfin.gov.gr «Φορολογία Εισοδήματος» (777/900/1.120/1.340/1.580/1.780 €).
* Πλαφόν ασφαλιστέων αποδοχών: ΥΑ Δ.15/Δ΄/1865/2026 (ΦΕΚ Β΄ 318/29-01-2026), εγκύκλιος e-ΕΦΚΑ 4/2026.
* ΕΦΚΑ μη μισθωτών: εγκύκλιος e-ΕΦΚΑ 6/2026.

Τα αναμενόμενα αποτελέσματα υπολογίστηκαν ΧΕΙΡΟΚΙΝΗΤΑ από τους παραπάνω πίνακες, όχι από
τον ίδιο τον κώδικα — αλλιώς το test θα επιβεβαίωνε όποιο λάθος έχει ο κώδικας.
"""
from datetime import date

import pytest

import tax_utils
from tax_estimate import (
    EFKA_SE_AUXILIARY_2026, EFKA_SE_LUMPSUM_2026, EFKA_SE_MAIN_2026,
    efka_self_employed_monthly, estimate_year, income_tax_breakdown,
)
from tax_utils import (
    EFKA_MONTHLY_CEILING, EMPLOYEE_EFKA_RATE, TAX_PARAMS_YEAR, _tax_credit,
    calculate_payroll, calculate_progressive_tax, tax_credit_base,
)


def test_params_are_not_stale():
    """Αποτυγχάνει από 1 Φεβρουαρίου του επόμενου έτους: οι παράμετροι θέλουν ετήσιο έλεγχο.

    Όταν αποτύχει: ελέγξτε κλίμακα, μείωση άρθρου 16, πλαφόν και ποσοστά εισφορών,
    ενημερώστε τιμές+πηγές σε αυτό το αρχείο και στο tax_utils, και αυξήστε το TAX_PARAMS_YEAR.
    """
    assert date.today() < date(TAX_PARAMS_YEAR + 1, 2, 1), (
        f"Οι φορολογικές παράμετροι είναι του {TAX_PARAMS_YEAR} και πρέπει να ενημερωθούν."
    )


@pytest.mark.parametrize("taxable, tax", [
    (0, 0),
    (10_000, 900),                      # 9%
    (20_000, 900 + 2_000),              # +20%
    (30_000, 2_900 + 2_600),            # +26%
    (40_000, 5_500 + 3_400),            # +34%
    (50_000, 8_900 + 3_900),            # +39% (40–60 χιλ.)
    (60_000, 8_900 + 7_800),
    (70_000, 16_700 + 4_400),           # +44% πάνω από 60 χιλ.
])
def test_income_tax_scale_2026(taxable, tax):
    assert calculate_progressive_tax(taxable) == pytest.approx(tax)


@pytest.mark.parametrize("children, credit", [
    (0, 777), (1, 900), (2, 1120), (3, 1340), (4, 1580), (5, 1780),
    (6, 1780 + 220), (7, 1780 + 440),   # +220 € για κάθε τέκνο πάνω από πέντε
])
def test_article_16_credit_by_children(children, credit):
    assert tax_credit_base(children) == credit


def test_article_16_credit_phases_out_20_eur_per_thousand_over_12000():
    assert _tax_credit(0, 12_000) == 777
    assert _tax_credit(1, 20_000) == 900 - 8 * 20            # 8 πλήρεις χιλιάδες
    assert _tax_credit(0, 50_850) == 777 - 38 * 20           # 17 €
    assert _tax_credit(3, 100_000) == 0                      # δεν γίνεται αρνητική


def test_article_16_credit_not_reduced_for_five_children_or_more():
    assert _tax_credit(5, 100_000) == 1780
    assert _tax_credit(6, 100_000) == 2000


def test_payroll_uses_ceiling_for_contributions_only():
    assert EFKA_MONTHLY_CEILING == pytest.approx(7761.94)
    p = calculate_payroll(9_000.0)
    assert p["employee_efka"] == round(7761.94 * EMPLOYEE_EFKA_RATE, 2)
    # ο φόρος υπολογίζεται επί όλων των αποδοχών, όχι μόνο μέχρι το πλαφόν
    assert p["taxable_income"] == round(9_000.0 - p["employee_efka"], 2)


def test_payroll_credit_for_five_children_is_full_amount_per_month():
    p = calculate_payroll(5_000.0, dependents=5)
    assert p["tax_credit"] == round(1780 / 14, 2)


# --- ΕΦΚΑ μη μισθωτών, εγκύκλιος e-ΕΦΚΑ 6/2026 ---------------------------------------------

def test_self_employed_efka_tables_match_circular_6_2026():
    totals = {k: float(v["total"]) for k, v in EFKA_SE_MAIN_2026.items()}
    assert totals == {"1": 250.77, "2": 300.93, "3": 360.63, "4": 433.47,
                      "5": 519.45, "6": 675.87, "special": 150.46}
    assert {k: float(v) for k, v in EFKA_SE_AUXILIARY_2026.items()} == {"1": 46.57, "2": 56.13, "3": 66.88}
    assert {k: float(v) for k, v in EFKA_SE_LUMPSUM_2026.items()} == {"1": 31.05, "2": 37.02, "3": 44.18}


def test_self_employed_efka_pension_plus_health_equals_total():
    for category, row in EFKA_SE_MAIN_2026.items():
        assert row["pension"] + row["health"] == row["total"], category


def test_self_employed_monthly_and_yearly_totals():
    d = efka_self_employed_monthly("1", "1", "1")
    assert d["monthly_total"] == pytest.approx(250.77 + 46.57 + 31.05)   # 328,39
    assert d["yearly_total"] == pytest.approx(3_940.68)
    # ΟΑΕΔ 10 €/μήνα χωριστά· δεν αλλάζει το monthly_total των εισφορών ΕΦΚΑ
    assert d["oaed"] == 10.0
    assert d["monthly_payable"] == pytest.approx(338.39)
    assert d["yearly_payable"] == pytest.approx(4_060.68)
    only_main = efka_self_employed_monthly("2", auxiliary=None, lumpsum=None)
    assert only_main["monthly_total"] == pytest.approx(300.93)


@pytest.mark.parametrize("args", [("9",), ("1", "9"), ("1", "1", "9")])
def test_self_employed_unknown_category_is_rejected(args):
    with pytest.raises(ValueError):
        efka_self_employed_monthly(*args)


# --- εκτίμηση φόρου χρήσης ------------------------------------------------------------------

def test_estimate_year_hand_computed():
    # φορολογητέο 40.000 − 3.940,68 = 36.059,32
    # 900 + 2.000 + 2.600 + 6.059,32 × 34% (= 2.060,17) = 7.560,17
    r = estimate_year(40_000, 3_940.68, prepayment_rate=0.50)
    assert r["taxable"] == pytest.approx(36_059.32)
    assert r["main_tax"] == pytest.approx(7_560.17)
    assert r["prepayment"] == pytest.approx(3_780.09)              # 7.560,17 × 50% = 3.780,085 → ΜΙΣΟΥ ΠΡΟΣ ΤΑ ΠΑΝΩ
    assert r["total_due"] == pytest.approx(7_560.17 + 3_780.09)


def test_estimate_year_never_negative_taxable_and_credit_applied():
    r = estimate_year(2_000, 3_000, prepayment_rate=0.5, prepayment_credit=100)
    assert r["taxable"] == 0 and r["main_tax"] == 0
    assert r["total_due"] == pytest.approx(-100)


def test_estimate_year_requires_explicit_prepayment_rate():
    """Το ποσοστό προκαταβολής άλλαξε με ν.5355/2026 — δεν επιτρέπεται σιωπηλή προεπιλογή."""
    with pytest.raises(TypeError):
        estimate_year(40_000, 3_000)  # type: ignore[call-arg]


def test_breakdown_uses_same_scale_as_payroll():
    assert [b["rate"] for b in income_tax_breakdown(70_000)] == [0.09, 0.20, 0.26, 0.34, 0.39, 0.44]
    assert sum(b["tax"] for b in income_tax_breakdown(70_000)) == pytest.approx(calculate_progressive_tax(70_000))
    assert tax_utils.TAX_BRACKETS[-1][1] == 0.44


# ---------------------------------------------------------------- εισφορές μισθωτών
def test_employee_employer_rates_are_sum_of_components():
    from tax_utils import (EMPLOYEE_EFKA_COMPONENTS, EMPLOYER_EFKA_COMPONENTS,
                           EMPLOYEE_EFKA_RATE, EMPLOYER_EFKA_RATE)
    # Κύρια σύνταξη: 20% συνολικά = 6,67 + 13,33 (ypergasias.gov.gr, ν.5293/2026)
    assert round(EMPLOYEE_EFKA_COMPONENTS["kyria"] + EMPLOYER_EFKA_COMPONENTS["kyria"], 4) == 0.20
    # Επικουρική: 6% συνολικά, μοιρασμένη 3+3
    assert EMPLOYEE_EFKA_COMPONENTS["epikouriki"] == EMPLOYER_EFKA_COMPONENTS["epikouriki"] == 0.03
    # Ανεργία: 2,40% συνολικά = 1,2 + 1,2 (άρθρο 5 ν.4997/2022)
    assert round(EMPLOYEE_EFKA_COMPONENTS["anergia"] + EMPLOYER_EFKA_COMPONENTS["anergia"], 4) == 0.024
    # Υγεία από 1.1.2025 (εγκύκλιος e-ΕΦΚΑ 38/2024): 6,10% = 5,45% είδος (1,65+3,80) + 0,65% χρήμα (0,40+0,25)
    assert EMPLOYEE_EFKA_COMPONENTS["ygeia"] == 0.0205
    assert EMPLOYER_EFKA_COMPONENTS["ygeia"] == 0.0405
    assert round(EMPLOYEE_EFKA_COMPONENTS["ygeia"] + EMPLOYER_EFKA_COMPONENTS["ygeia"], 4) == 0.061
    assert EMPLOYEE_EFKA_RATE == 0.1337
    assert EMPLOYER_EFKA_RATE == 0.2179


# ---------------------------------------------------------------- προκαταβολή
def test_prepayment_cut_to_50_applies_from_tax_year_2027_only():
    """ν.5355/2026 άρθρο 12 + άρθρο 53 §6: 55%→50% για την προκαταβολή που βεβαιώνεται
    με την πράξη προσδιορισμού του φορολογικού έτους 2027 και μετά. Άρα για εισοδήματα 2026
    (δήλωση 2027) ισχύει ακόμη 55%· το estimate_year δεν έχει προεπιλογή, ώστε να
    επιλέγεται συνειδητά."""
    base = estimate_year(40000, 3940.68, prepayment_rate=0.55)
    cut = estimate_year(40000, 3940.68, prepayment_rate=0.50)
    assert base["prepayment"] == 4158.09  # 7560.17 × 55%
    assert cut["prepayment"] == 3780.09


# ---------------------------------------------------------------- γραμμάτια / χαρτόσημο
def test_stamp_and_oga_on_fee_1000():
    from court_fees import stamp_breakdown
    from decimal import Decimal
    r = stamp_breakdown(1000)
    assert r["stamp"] == Decimal("24.00")        # 2,4% × 1.000
    assert r["oga"] == Decimal("4.80")           # 20% × 24
    assert r["subtotal"] == Decimal("1028.80")
    assert r["vat"] == Decimal("240.00")         # ΦΠΑ μόνο επί αμοιβής
    assert r["total"] == Decimal("1268.80")


def test_stamp_off_means_no_stamp_or_oga():
    from court_fees import stamp_breakdown
    from decimal import Decimal
    r = stamp_breakdown(500, apply_stamp=False)
    assert r["stamp"] == r["oga"] == Decimal("0.00")
    assert r["total"] == Decimal("620.00")


def test_grammatio_breakdown_known_row():
    from court_fees import grammatio_breakdown
    from decimal import Decimal
    # Μονομελές Πρωτοδικείο — Παράσταση-Προτάσεις: 219 + 27 εισφορές
    b = grammatio_breakdown(219, 27)
    assert b["vat"] == Decimal("52.56")
    assert b["stamp"] == Decimal("5.26")     # 2,4% × 219 = 5,256
    assert b["oga"] == Decimal("1.05")       # 20% × 5,26 = 1,052
    # 219 + 52,56 + 27 + 5,26 + 1,05
    assert b["total_payable"] == Decimal("304.87")
    assert b["prepaid_tax"] == Decimal("32.85")
    assert b["lawyer_net"] == Decimal("159.15")


def test_court_fee_table_is_consistent():
    from court_fees import GRAMMATIA_TABLE
    keys = [r["key"] for r in GRAMMATIA_TABLE]
    assert len(keys) == len(set(keys)) == 58
    assert all(r["fee"] > 0 and 0 < r["dues"] < r["fee"] for r in GRAMMATIA_TABLE)
    row = next(r for r in GRAMMATIA_TABLE if r["key"] == "pn_mon_efeteio_kak")
    assert (row["fee"], row["dues"]) == (750, 89)


@pytest.fixture()
def client():
    import server
    from fastapi.testclient import TestClient
    with TestClient(server.app, base_url="https://testserver") as c:
        c.post("/api/auth/register",
               json={"email": "stamp@example.gr", "password": "Str0ngPass!", "name": "Γραμματεία"})
        yield c


def test_grammatio_api_total_includes_stamp_and_oga(client):
    r = client.post("/api/grammatia", json={
        "court_type": "Μονομελές Πρωτοδικείο", "procedure": "Παράσταση-Προτάσεις",
        "reference_amount": 219.0, "contributions_amount": 27.0, "vat_amount": 52.56,
        "stamp_amount": 5.26, "oga_amount": 1.05,
    })
    assert r.status_code == 200, r.text
    assert r.json()["total"] == 304.87


def test_reference_table_exposes_stamp_per_row(client):
    rows = client.get("/api/grammatia/reference/table").json()
    row = next(x for x in rows if x["key"] == "mon_parastasi_protaseis")
    assert (row["amount"], row["contributions"], row["vat"], row["stamp"], row["oga"]) == (219.0, 27.0, 52.56, 5.26, 1.05)
