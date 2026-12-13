"""Γραμμάτια προείσπραξης, παράβολα, χαρτόσημο — μεταφορά από τον ΑΡΙΣΤΕΙΔΗ.

ΠΡΟΕΛΕΥΣΗ ΔΕΔΟΜΕΝΩΝ: οι πίνακες ποσών γραμματίων προέρχονται από παραστατικό
που εκδίδεται από Δικηγορικό Σύλλογο για την παράσταση δικηγόρων (εικόνα
παραστατικού που προσκόμισε ο κ. Σκοτάνης, 13.12.2026) και καταχωρίστηκαν αρχικά
στον ΑΡΙΣΤΕΙΔΗ (app/integrations/court_fees.py). ΔΕΝ επαληθεύτηκαν ξανά από
πρωτογενή νομοθετική πηγή (Παράρτημα Ι ν.4194/2013): ο πίνακας είναι ενδεικτικός
και επεξεργάσιμος· σε απόκλιση υπερισχύει το παραστατικό του Συλλόγου.
Τα παράβολα (PARAVOLA_CATALOG) ΔΕΝ προέρχονται από το παραστατικό αυτό και δεν
έχουν επαληθευτεί: κρατούνται μόνο ως υπόδειγμα, όχι ως πηγή ποσών.

Όλα τα ποσά είναι Decimal και στρογγυλοποιούνται 0,01 ROUND_HALF_UP.
"""
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List

VAT_RATE = Decimal("0.24")
GRAMMATIO_PREPAID_TAX_RATE = Decimal("0.15")  # άρθρο 69 §5 ΚΦΕ — πληροφοριακό
STAMP_DUTY_RATE = Decimal("0.024")            # χαρτόσημο
OGA_ON_STAMP_RATE = Decimal("0.20")           # ΟΓΑ επί του χαρτοσήμου


def _d(x) -> Decimal:
    return Decimal(str(x if x is not None else 0))


def _money(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# (κλειδί, δικαστήριο, πράξη, αμοιβή αναφοράς €, πάγιες εισφορές € [ΤΕΑΔ+πρόνοια+σύλλογος])
GRAMMATIA_TABLE: List[Dict[str, Any]] = [
    # ---- ΠΟΛΙΤΙΚΑ — ΕΙΡΗΝΟΔΙΚΕΙΟ
    {"key": "eir_agogi_taktiki", "court": "Ειρηνοδικείο", "act": "Αγωγή/αίτηση (τακτική - εκούσια)", "fee": 89, "dues": 11},
    {"key": "eir_parastasi_taktiki", "court": "Ειρηνοδικείο", "act": "Παράσταση (τακτική)", "fee": 89, "dues": 11},
    {"key": "eir_protaseis", "court": "Ειρηνοδικείο", "act": "Προτάσεις", "fee": 79, "dues": 10},
    {"key": "eir_mikrodiafores", "court": "Ειρηνοδικείο", "act": "Μικροδιαφορές — αγωγή", "fee": 32, "dues": 4},
    {"key": "eir_dp_12k", "court": "Ειρηνοδικείο", "act": "Διαταγή πληρωμής έως 12.000€", "fee": 64, "dues": 8},
    {"key": "eir_dp_20k", "court": "Ειρηνοδικείο", "act": "Διαταγή πληρωμής 12-20.000€", "fee": 139, "dues": 17},
    {"key": "eir_asfalistika", "court": "Ειρηνοδικείο", "act": "Ασφαλιστικά μέτρα — αίτηση", "fee": 80, "dues": 10},
    {"key": "eir_prosimeiosi", "court": "Ειρηνοδικείο", "act": "Συναινετική προσημείωση — παράσταση", "fee": 134, "dues": 16},
    {"key": "eir_enorki", "court": "Ειρηνοδικείο/Συμβ.", "act": "Ένορκη βεβαίωση", "fee": 75, "dues": 9},
    # ---- ΜΟΝΟΜΕΛΕΣ ΠΡΩΤΟΔΙΚΕΙΟ
    {"key": "mon_agogi_taktiki", "court": "Μονομελές Πρωτοδικείο", "act": "Αγωγή (τακτική/εκούσια)", "fee": 102, "dues": 13},
    {"key": "mon_parastasi_protaseis", "court": "Μονομελές Πρωτοδικείο", "act": "Παράσταση - Προτάσεις (τακτική)", "fee": 219, "dues": 27},
    {"key": "mon_agogi_20_45", "court": "Μονομελές Πρωτοδικείο", "act": "Αγωγή γενικά (20-45.000€)", "fee": 89, "dues": 11},
    {"key": "mon_parastasi_20_45", "court": "Μονομελές Πρωτοδικείο", "act": "Παράσταση (20-45.000€)", "fee": 134, "dues": 16},
    {"key": "mon_asfalistika", "court": "Μονομελές Πρωτοδικείο", "act": "Ασφαλιστικά μέτρα — αίτηση", "fee": 107, "dues": 13},
    {"key": "mon_asfalistika_par", "court": "Μονομελές Πρωτοδικείο", "act": "Ασφαλιστικά μέτρα — παράσταση", "fee": 134, "dues": 16},
    {"key": "mon_dp_50k", "court": "Μονομελές Πρωτοδικείο", "act": "Διαταγή πληρωμής 20-50.000€", "fee": 268, "dues": 33},
    {"key": "mon_dp_150k", "court": "Μονομελές Πρωτοδικείο", "act": "Διαταγή πληρωμής 50-150.000€", "fee": 406, "dues": 50},
    {"key": "mon_ergatika", "court": "Μονομελές Πρωτοδικείο", "act": "Εργατικά/διατροφές — αγωγή", "fee": 139, "dues": 17},
    {"key": "mon_misthotika", "court": "Μονομελές Πρωτοδικείο", "act": "Μισθωτικά (>1.501€) — αγωγή", "fee": 203, "dues": 25},
    # ---- ΠΟΛΥΜΕΛΕΣ ΠΡΩΤΟΔΙΚΕΙΟ
    {"key": "pol_agogi", "court": "Πολυμελές Πρωτοδικείο", "act": "Αγωγή (μη αποτιμητή/εκούσια)", "fee": 117, "dues": 15},
    {"key": "pol_parastasi", "court": "Πολυμελές Πρωτοδικείο", "act": "Παράσταση - Προτάσεις", "fee": 256, "dues": 32},
    {"key": "pol_agogi_350", "court": "Πολυμελές Πρωτοδικείο", "act": "Αγωγή 250-350.000€", "fee": 203, "dues": 25},
    {"key": "pol_parastasi_350", "court": "Πολυμελές Πρωτοδικείο", "act": "Παράσταση-Προτάσεις 250-350.000€", "fee": 566, "dues": 70},
    # ---- ΕΦΕΤΕΙΟ
    {"key": "ef_efesi_trimeles", "court": "Εφετείο (Τριμελές)", "act": "Έφεση", "fee": 161, "dues": 20},
    {"key": "ef_parastasi_trimeles", "court": "Εφετείο (Τριμελές)", "act": "Παράσταση", "fee": 192, "dues": 24},
    {"key": "ef_protaseis_trimeles", "court": "Εφετείο (Τριμελές)", "act": "Προτάσεις", "fee": 214, "dues": 26},
    {"key": "ef_efesi_monomeles", "court": "Εφετείο (Μονομελές)", "act": "Έφεση", "fee": 139, "dues": 17},
    {"key": "ef_parastasi_monomeles", "court": "Εφετείο (Μονομελές)", "act": "Παράσταση", "fee": 149, "dues": 18},
    # ---- ΑΡΕΙΟΣ ΠΑΓΟΣ
    {"key": "ap_anairesi", "court": "Άρειος Πάγος", "act": "Αίτηση αναίρεσης", "fee": 406, "dues": 48},
    {"key": "ap_parastasi", "court": "Άρειος Πάγος", "act": "Παράσταση", "fee": 459, "dues": 55},
    {"key": "ap_protaseis", "court": "Άρειος Πάγος", "act": "Προτάσεις", "fee": 534, "dues": 64},
    {"key": "ap_anastoli", "court": "Άρειος Πάγος", "act": "Αναστολή — αίτηση", "fee": 181, "dues": 22},
    # ---- ΔΙΟΙΚΗΤΙΚΑ
    {"key": "dprot_mon_prosfygi", "court": "Μον. Διοικ. Πρωτοδικείο", "act": "Προσφυγή/αίτηση αναστολής", "fee": 85, "dues": 10},
    {"key": "dprot_mon_parastasi", "court": "Μον. Διοικ. Πρωτοδικείο", "act": "Παράσταση", "fee": 64, "dues": 8},
    {"key": "dprot_tri_prosfygi", "court": "Τριμ. Διοικ. Πρωτοδικείο", "act": "Προσφυγή/αίτηση αναστολής", "fee": 117, "dues": 15},
    {"key": "dprot_tri_parastasi", "court": "Τριμ. Διοικ. Πρωτοδικείο", "act": "Παράσταση", "fee": 203, "dues": 25},
    {"key": "def_efesi", "court": "Διοικητικό Εφετείο", "act": "Έφεση/αίτηση ακύρωσης/προσφυγή", "fee": 235, "dues": 29},
    {"key": "def_parastasi", "court": "Διοικητικό Εφετείο", "act": "Παράσταση", "fee": 256, "dues": 32},
    {"key": "ste_akyrosi", "court": "ΣτΕ", "act": "Αίτηση ακύρωσης/αναίρεσης/παρέμβαση", "fee": 331, "dues": 40},
    {"key": "ste_parastasi", "court": "ΣτΕ", "act": "Παράσταση", "fee": 491, "dues": 60},
    {"key": "ste_ypomnima", "court": "ΣτΕ", "act": "Υπόμνημα", "fee": 491, "dues": 60},
    {"key": "ste_anastoli", "court": "ΣτΕ", "act": "Αναστολή — αίτηση", "fee": 166, "dues": 20},
    # ---- ΠΟΙΝΙΚΑ
    {"key": "pn_ptaismatodikeio", "court": "Ποινικά", "act": "Παράσταση Πταισματοδικείο", "fee": 80, "dues": 9},
    {"key": "pn_mon_plim", "court": "Ποινικά", "act": "Παράσταση Μονομελές Πλημμελειοδικείο", "fee": 117, "dues": 15},
    {"key": "pn_tri_plim", "court": "Ποινικά", "act": "Παράσταση Τριμελές Πλημμελειοδικείο", "fee": 214, "dues": 26},
    {"key": "pn_efeteio_plim", "court": "Ποινικά", "act": "Παράσταση Εφετείο (πλημμελήματα)", "fee": 491, "dues": 60},
    {"key": "pn_mon_efeteio_kak", "court": "Ποινικά", "act": "Παράσταση Μονομελές Εφετείο Κακουργημάτων", "fee": 750, "dues": 89},
    {"key": "pn_tri_efeteio_kak", "court": "Ποινικά", "act": "Παράσταση Τριμελές Εφετείο Κακουργημάτων", "fee": 983, "dues": 117},
    {"key": "pn_pentameles", "court": "Ποινικά", "act": "Παράσταση Πενταμελές Εφετείο", "fee": 1410, "dues": 169},
    {"key": "pn_mod", "court": "Ποινικά", "act": "Παράσταση ΜΟΔ", "fee": 1314, "dues": 158},
    {"key": "pn_moe", "court": "Ποινικά", "act": "Παράσταση ΜΟΕ", "fee": 1635, "dues": 196},
    {"key": "pn_anakritis_kak", "court": "Ποινικά", "act": "Απολογία σε ανακριτή (κακούργημα)", "fee": 556, "dues": 67},
    {"key": "pn_minysi", "court": "Ποινικά", "act": "Σύνταξη μήνυσης", "fee": 139, "dues": 17},
    {"key": "pn_ap_anairesi", "court": "Ποινικά", "act": "Αναίρεση ποινική (ΑΠ)", "fee": 534, "dues": 64},
    {"key": "pn_ap_parastasi_kak", "court": "Ποινικά", "act": "Παράσταση ΑΠ για κακούργημα", "fee": 1496, "dues": 180},
    # ---- ΕΞΩΔΙΚΑΣΤΙΚΑ
    {"key": "ex_symvoules", "court": "Εξωδικαστικά", "act": "Συμβουλές/απασχόληση (ανά ώρα)", "fee": 80, "dues": 10},
    {"key": "ex_diamesolavisi", "court": "Εξωδικαστικά", "act": "Εξωδικαστική διαμεσολάβηση", "fee": 150, "dues": 18},
    {"key": "ex_dikastiki_mesolavisi", "court": "Εξωδικαστικά", "act": "Δικαστική μεσολάβηση", "fee": 250, "dues": 30},
]

# Κατάλογος e-Παραβόλων (κωδικοί τύπου ΓΓΠΣ) — επεξεργάσιμος
PARAVOLA_CATALOG: List[Dict[str, Any]] = [
    {"code": "8198", "description": "Έφεση ΚΠολΔ (495) — κατά απόφασης Ειρηνοδικείου", "amount": 75},
    {"code": "8198", "description": "Έφεση ΚΠολΔ (495) — κατά απόφασης Μονομελούς", "amount": 100},
    {"code": "8198", "description": "Έφεση ΚΠολΔ (495) — κατά απόφασης Πολυμελούς", "amount": 150},
    {"code": "8199", "description": "Αναίρεση ΚΠολΔ — κατά απόφασης Ειρηνοδικείου", "amount": 300},
    {"code": "8199", "description": "Αναίρεση ΚΠολΔ — κατά απόφασης Μονομελούς/Πολυμελούς", "amount": 400},
    {"code": "8199", "description": "Αναίρεση ΚΠολΔ — κατά απόφασης Εφετείου", "amount": 450},
    {"code": "8200", "description": "Αναψηλάφηση ΚΠολΔ", "amount": 400},
    {"code": "8455", "description": "Προσφυγή διοικητικών δικαστηρίων (άρθ. 277 ΚΔΔ)", "amount": 100},
    {"code": "8451", "description": "Αίτηση ακύρωσης ΣτΕ / Διοικ. Εφετείο", "amount": 150},
    {"code": "8452", "description": "Έφεση ενώπιον ΣτΕ", "amount": 250},
    {"code": "8453", "description": "Αίτηση αναστολής ΣτΕ", "amount": 100},
    {"code": "2028", "description": "Έφεση ποινική (μετ' αναστολής — όπου απαιτείται)", "amount": 0},
    {"code": "8725", "description": "Δικαστικό ένσημο (υπολογίζεται επί αιτήματος αγωγής ~0,8%+)", "amount": 0},
]


def grammatio_breakdown(fee, dues=0) -> Dict[str, Any]:
    """Ανάλυση γραμματίου.

    Πληρωτέο = Αμοιβή αναφοράς + ΦΠΑ 24% + πάγιες εισφορές + χαρτόσημο 2,4% + ΟΓΑ 20% επί του χαρτοσήμου.
    Από την αμοιβή παρακρατείται 15% προκαταβλητέος φόρος και οι εισφορές·
    το υπόλοιπο αποδίδεται στον δικηγόρο.
    """
    fee, dues = _d(fee), _d(dues)
    vat = _money(fee * VAT_RATE)
    prepaid_tax = _money(fee * GRAMMATIO_PREPAID_TAX_RATE)
    # Χαρτόσημο ΜΟΝΟ στο γραμμάτιο (παράσταση δικηγόρου), όχι στην αμοιβή τιμολογίου·
    # οι «πάγιες εισφορές» του πίνακα ΔΕΝ το περιλαμβάνουν (Skoty, 13.12.2026).
    stamp = _money(fee * STAMP_DUTY_RATE)
    oga = _money(stamp * OGA_ON_STAMP_RATE)
    return {
        "reference_fee": _money(fee),
        "vat": vat,
        "contributions": _money(dues),
        "stamp": stamp,
        "oga": oga,
        "prepaid_tax": prepaid_tax,
        "total_payable": _money(fee + vat + dues + stamp + oga),
        # Το χαρτόσημο/ΟΓΑ δεν είναι έσοδο του δικηγόρου: δεν επηρεάζουν το net.
        "lawyer_net": _money(fee - prepaid_tax - dues),
    }


def stamp_breakdown(fee, apply_stamp: bool = True) -> Dict[str, Any]:
    """Αμοιβή + χαρτόσημο 2,4% + ΟΓΑ 20% επί του χαρτοσήμου + ΦΠΑ 24% μόνο επί της αμοιβής.

    Σειρά πρότυπου γραφείου (όπως στον ΑΡΙΣΤΕΙΔΗ): το ΦΠΑ υπολογίζεται ΜΟΝΟ
    στην αμοιβή, όχι στο χαρτόσημο ή στον ΟΓΑ. Η παρακράτηση δεν περιλαμβάνεται
    εδώ (έχει δικές της ρυθμίσεις: withholding_for στο mydata_client).
    """
    fee = _d(fee)
    stamp = _money(fee * STAMP_DUTY_RATE) if apply_stamp else Decimal("0.00")
    oga = _money(stamp * OGA_ON_STAMP_RATE) if apply_stamp else Decimal("0.00")
    vat = _money(fee * VAT_RATE)
    return {
        "fee": _money(fee),
        "stamp": stamp,
        "oga": oga,
        "subtotal": _money(fee + stamp + oga),
        "vat": vat,
        "total": _money(fee + stamp + oga + vat),
    }


def find_grammatia(query: str = "") -> List[Dict[str, Any]]:
    q = (query or "").lower().strip()
    rows = GRAMMATIA_TABLE
    if q:
        rows = [r for r in rows if q in r["court"].lower() or q in r["act"].lower()]
    return [dict(r, **grammatio_breakdown(r["fee"], r["dues"])) for r in rows]


def find_paravola(query: str = "") -> List[Dict[str, Any]]:
    q = (query or "").lower().strip()
    if not q:
        return PARAVOLA_CATALOG
    return [p for p in PARAVOLA_CATALOG if q in p["description"].lower() or q == p["code"]]
