"""Τα healthchecks των containers πρέπει να μπορούν να περάσουν."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_frontend_healthcheck_uses_ipv4_literal():
    text = (ROOT / "frontend" / "Dockerfile").read_text(encoding="utf-8")
    check = [l for l in text.splitlines() if "wget" in l and "HEALTHCHECK" not in l]
    assert check and "127.0.0.1" in check[0] and "localhost" not in check[0]


def test_worker_overrides_inherited_backend_healthcheck():
    text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    worker = text.split("\n  worker:\n", 1)[1].split("\n  frontend:\n", 1)[0]
    assert "healthcheck:" in worker and "/proc/1/cmdline" in worker, \
        "ο worker κληρονομεί το check :8001 του backend, που δεν μπορεί να περάσει"
