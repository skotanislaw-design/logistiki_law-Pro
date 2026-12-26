"""Πέντε ελαττώματα που έβγαζαν λάθος λογιστικό αποτέλεσμα ή μπλόκαραν τη χρήση (25.12.2026)."""
import hashlib
import hmac
import json
import os
import subprocess
import time
from pathlib import Path

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def client():
    import server
    with TestClient(server.app, base_url="https://testserver") as c:
        r = c.post("/api/auth/register",
                   json={"email": "five@example.gr", "password": "Str0ngPass!", "name": "Δικηγόρος"})
        assert r.status_code == 200, r.text
        c.customer = c.post("/api/clients", json={"name": "ΑΛΦΑ ΑΕ", "afm": "123456783"}).json()["id"]
        yield c


def _run(client, coro):
    async def wait():
        return await coro
    return client.portal.call(wait)


def _invoice(client, *lines, issue=True, **fields):
    from db import db
    body = {"client_id": client.customer, "date": "2026-12-01",
            "line_items": [{"description": "Αμοιβή", "quantity": 1, "unit_price": p, "vat_rate": v} for p, v in lines]}
    inv = client.post("/api/invoices", json=body).json()
    if issue:
        assert client.post(f"/api/invoices/{inv['id']}/issue").status_code == 200
    if fields:
        _run(client, db.invoices.update_one({"_id": ObjectId(inv["id"])}, {"$set": fields}))
    return inv


def _status(client, inv):
    return client.get(f"/api/invoices/{inv['id']}").json()["status"]


# ------------------------------------------------------------- 1. δαπάνες ---

def test_many_manual_expenses_but_one_per_mark(client):
    def post(**extra):
        return client.post("/api/expenses", json={"vendor": "ΔΕΗ", "date": "2026-12-01", "amount": 10, **extra})
    assert [post().status_code for _ in range(3)] == [200, 200, 200]
    # Η αρχική πρόθεση του index μένει: το ίδιο παραστατικό ΑΑΔΕ καταχωρίζεται μία φορά.
    from pymongo.errors import DuplicateKeyError
    assert post(mydata_mark="400001").status_code == 200
    with pytest.raises(DuplicateKeyError):
        post(mydata_mark="400001")


async def test_legacy_sparse_index_is_replaced():
    from db import db
    from server import _ensure_unique_per_firm
    await db.expenses.create_index([("firm_id", 1), ("mydata_mark", 1)], unique=True, sparse=True)
    for _ in range(2):      # και η δεύτερη εκκίνηση περνά
        await _ensure_unique_per_firm(db.expenses, "mydata_mark", "uniq_firm_mydata_mark")
    names = await db.expenses.index_information()
    assert "uniq_firm_mydata_mark" in names and "firm_id_1_mydata_mark_1" not in names


# --------------------------------------------------------------- 2. backup ---

def _run_backup(tmp_path, dump_exit):
    """Εκτελεί το πραγματικό script του compose με ψεύτικα mongodump/sleep."""
    text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    block = text.split("\n  backup:\n", 1)[1].split("      - |\n", 1)[1].split("    # Healthy", 1)[0]
    backups, stubs = tmp_path / "backups", tmp_path / "bin"
    backups.mkdir()
    stubs.mkdir()
    script = "\n".join(line[8:] for line in block.splitlines()).replace("$$", "$").replace("/backups", str(backups))
    (stubs / "mongodump").write_text(
        '#!/bin/sh\necho "$@" > "$ARGS_FILE"\n'
        'for a in "$@"; do case "$a" in --archive=*) echo data > "${a#--archive=}";; esac; done\n'
        f"exit {dump_exit}\n")
    (stubs / "sleep").write_text('#!/bin/sh\nkill -TERM "$PPID"\n')     # τέλος μετά τον πρώτο κύκλο
    for stub in stubs.iterdir():
        stub.chmod(0o755)
    subprocess.run(["sh", "-c", script], timeout=20, capture_output=True, env={
        "PATH": f"{stubs}:{os.environ['PATH']}", "ARGS_FILE": str(tmp_path / "args"),
        "DB_NAME": "nomos", "MONGO_USER": "user", "MONGO_PASSWORD": "pass"})
    return (tmp_path / "args").read_text(), list(backups.glob("nomos-*.archive"))


def test_backup_passes_credentials_and_writes_archive(tmp_path):
    args, archives = _run_backup(tmp_path, dump_exit=0)
    for expected in ("--db nomos", "--username user", "--password pass", "--archive=", "--gzip"):
        assert expected in args
    assert len(archives) == 1


def test_failed_backup_leaves_nothing_behind(tmp_path):
    _run_backup(tmp_path, dump_exit=1)
    assert list((tmp_path / "backups").iterdir()) == []      # ούτε αντίγραφο ούτε το μισό αρχείο


# -------------------------------------------------------------- 3. webhook ---

@pytest.mark.parametrize("configured,status,expected", [("", 503, "issued"), ("whsec_test", 200, "paid")])
def test_webhook_needs_a_configured_secret(client, monkeypatch, configured, status, expected):
    import routes_payments
    from db import db
    monkeypatch.setattr(routes_payments, "STRIPE_WEBHOOK_SECRET", configured)
    inv = _invoice(client, (100, 24))
    firm = _run(client, db.invoices.find_one({"_id": ObjectId(inv["id"])}))["firm_id"]
    _run(client, db.payment_transactions.insert_one(
        {"session_id": "cs_1", "invoice_id": inv["id"], "firm_id": firm, "amount": 124, "payment_status": "pending"}))
    body = json.dumps({"id": "evt_1", "object": "event", "type": "checkout.session.completed",
                       "data": {"object": {"id": "cs_1", "object": "checkout.session", "payment_status": "paid"}}})
    ts = int(time.time())
    # Υπογραφή με το ρυθμισμένο secret· στην πρώτη περίπτωση είναι το κενό κλειδί του επιτιθέμενου.
    sig = hmac.new(configured.encode(), f"{ts}.{body}".encode(), hashlib.sha256).hexdigest()
    r = client.post("/api/stripe/webhook", content=body, headers={"stripe-signature": f"t={ts},v1={sig}"})
    assert r.status_code == status, r.text
    assert _status(client, inv) == expected


# -------------------------------------------------------------- 4. τράπεζα ---

def _deposits(client, *amounts):
    from db import db
    firm = _run(client, db.users.find_one({"email": "five@example.gr"}))["firm_id"]
    return [str(_run(client, db.bank_transactions.insert_one(
        {"firm_id": firm, "date": "2026-12-02", "description": f"tx{i}", "amount": a, "external_id": f"tx{i}",
         "match_status": "unmatched"})).inserted_id) for i, a in enumerate(amounts)]


def test_partial_deposit_leaves_invoice_open_until_covered(client):
    inv = _invoice(client, (500, 24))      # 620 €
    first, second = _deposits(client, 100, 520)
    r = client.post(f"/api/bank/reconcile/{first}?invoice_id={inv['id']}").json()
    assert r["invoice_paid"] is False and r["remaining"] == 520
    assert _status(client, inv) == "issued"
    r = client.post(f"/api/bank/reconcile/{second}?invoice_id={inv['id']}").json()
    assert r["invoice_paid"] is True
    assert _status(client, inv) == "paid"


def test_deposit_net_of_withholding_covers_invoice(client):
    inv = _invoice(client, (500, 24), withholding_amount=100.0)
    (tx,) = _deposits(client, 520)
    assert client.post(f"/api/bank/reconcile/{tx}?invoice_id={inv['id']}").json()["invoice_paid"] is True


def test_drafts_and_outgoing_payments_are_not_linked(client):
    draft, issued = _invoice(client, (100, 24), issue=False), _invoice(client, (100, 24))
    deposit, charge = _deposits(client, 124, -124)
    assert client.post(f"/api/bank/reconcile/{deposit}?invoice_id={draft['id']}").status_code == 400
    assert client.post(f"/api/bank/reconcile/{charge}?invoice_id={issued['id']}").status_code == 400
    assert _status(client, issued) == "issued"


# ----------------------------------------------------------- 5. πιστωτικό ---

SYNCED = {"mydata_status": "synced", "mydata_mark": "400001111111111"}


def test_credit_cannot_exceed_invoice(client):
    inv = _invoice(client, (100, 24), (100, 13), **SYNCED)
    r = client.post(f"/api/invoices/{inv['id']}/credit-note", json={"amount": 200.01})
    assert r.status_code == 400 and "200.00" in r.json()["detail"]
    # Η απόρριψη δεν δεσμεύει το τιμολόγιο: η σωστή πίστωση περνά αμέσως μετά.
    credit = client.post(f"/api/invoices/{inv['id']}/credit-note", json={"amount": 200}).json()
    assert credit["total"] == -237 and credit["vat_breakdown"] == {"24": -24.0, "13": -13.0}


def test_partial_credit_fills_rates_in_order(client):
    inv = _invoice(client, (100, 24), (100, 13), **SYNCED)
    credit = client.post(f"/api/invoices/{inv['id']}/credit-note", json={"amount": 150}).json()
    assert credit["subtotal"] == -150 and credit["vat_breakdown"] == {"24": -24.0, "13": -6.5}
