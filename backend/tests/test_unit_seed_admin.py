"""Πρώτη εκκίνηση: ο admin πρέπει πάντα να έχει κωδικό που ο χρήστης μπορεί να μάθει."""
import asyncio
import logging

import server
from db import db


def _seed(monkeypatch, caplog, password):
    email = "seed-test@example.com"
    asyncio.get_event_loop_policy().new_event_loop().run_until_complete(db.users.delete_many({"email": email}))
    monkeypatch.setenv("ADMIN_EMAIL", email)
    if password is None:
        monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    else:
        monkeypatch.setenv("ADMIN_PASSWORD", password)
    with caplog.at_level(logging.INFO):
        asyncio.get_event_loop_policy().new_event_loop().run_until_complete(server.seed_admin())
    asyncio.get_event_loop_policy().new_event_loop().run_until_complete(db.users.delete_many({"email": email}))
    return caplog.text


def test_empty_admin_password_prints_generated_password(monkeypatch, caplog):
    # Το docker-compose περνάει ADMIN_PASSWORD="" όταν δεν οριστεί: πρέπει να τυπωθεί ο τυχαίος κωδικός.
    log = _seed(monkeypatch, caplog, "")
    assert "generated password" in log


def test_unset_admin_password_prints_generated_password(monkeypatch, caplog):
    assert "generated password" in _seed(monkeypatch, caplog, None)


def test_explicit_admin_password_is_not_logged(monkeypatch, caplog):
    log = _seed(monkeypatch, caplog, "Explicit-Pass-123!")
    assert "generated password" not in log and "Explicit-Pass-123!" not in log
