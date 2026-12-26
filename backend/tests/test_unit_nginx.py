"""Οι κανόνες του frontend/nginx.conf, σε πραγματικό nginx.

Ο σύνδεσμος του πελάτη έδειχνε JSON αντί για σελίδα και οι φωτογραφίες αποδείξεων έβγαζαν 404. Καμία
δοκιμή δεν το έπιανε, γιατί όλες μιλούν απευθείας με το backend.
"""
import http.client
import os
import shutil
import socket
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

CONF = Path(__file__).resolve().parents[2] / "frontend" / "nginx.conf"
NGINX = shutil.which("nginx")
# Στο CI λείπει μόνο αν αλλάξει ο runner: εκεί να αποτύχει, όχι να παρακαμφθεί σιωπηλά.
pytestmark = pytest.mark.skipif(not NGINX and not os.environ.get("CI"), reason="δεν υπάρχει nginx")


class _Backend(BaseHTTPRequestHandler):
    """Στη θέση του API: απαντά με τη διαδρομή που του έφτασε."""

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(self.path.encode())

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def get(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("nginx")
    site = tmp / "html"
    (site / "assets").mkdir(parents=True)
    for name in ("index.html", "service-worker.js", "assets/index-abc123.js"):
        (site / name).write_text(name)
    backend = ThreadingHTTPServer(("127.0.0.1", 0), _Backend)
    threading.Thread(target=backend.serve_forever, daemon=True).start()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    server = CONF.read_text(encoding="utf-8")
    for old, new in (("listen 80;", f"listen 127.0.0.1:{port};"), ("/usr/share/nginx/html", str(site)),
                     ("http://backend:8001", f"http://127.0.0.1:{backend.server_port}")):
        assert old in server
        server = server.replace(old, new)
    temp_paths = "".join(f"{kind}_temp_path {tmp}/{kind};" for kind in ("client_body", "proxy", "fastcgi", "uwsgi", "scgi"))
    (tmp / "nginx.conf").write_text(
        f"daemon off; pid {tmp}/pid; error_log {tmp}/error.log; events {{}}\n"
        f"http {{ access_log off; {temp_paths} types {{ text/html html; text/javascript js; }}\n{server} }}\n", encoding="utf-8")

    def request(path):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        conn.request("GET", path)
        res = conn.getresponse()
        res.text = res.read().decode()
        res.cache_control = ", ".join(res.headers.get_all("Cache-Control", []))
        return res

    proc = subprocess.Popen([NGINX, "-p", str(tmp), "-c", str(tmp / "nginx.conf")], stderr=subprocess.PIPE, text=True)
    try:
        for _ in range(50):
            try:
                request("/")
                break
            except OSError:
                assert proc.poll() is None, proc.stderr.read()
                time.sleep(0.1)
        yield request
    finally:
        proc.terminate()
        proc.wait(timeout=10)
        backend.shutdown()


@pytest.mark.parametrize("path", ["/", "/invoices", "/portal/" + "x" * 43])
def test_every_page_is_the_app_and_never_a_stale_copy(get, path):
    res = get(path)
    assert (res.status, res.text) == (200, "index.html")
    assert res.cache_control == "no-cache"
    # Το token του πελάτη είναι μέσα στη διαδρομή: δεν πρέπει να φεύγει προς τρίτους ως Referer.
    assert res.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert (res.headers["X-Frame-Options"], res.headers["X-Content-Type-Options"]) == ("DENY", "nosniff")


@pytest.mark.parametrize("path", ["/api/portal/token", "/api/expenses/files/app/receipts/1.pdf", "/api/expenses/files/app/receipts/1.jpg",
                                  "/api/expenses/files/app/receipts/1.png"])
def test_api_paths_reach_the_backend_whatever_their_extension(get, path):
    assert get(path).text == path


def test_static_files_keep_their_cache_rules(get):
    assert "immutable" in get("/assets/index-abc123.js").cache_control
    assert get("/assets/index-old.js").status == 404
    assert "no-store" in get("/service-worker.js").cache_control
