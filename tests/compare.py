"""Compara transferências locais. Uso: python3 tests/compare.py target/debug/urlvia"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
from contextlib import contextmanager

CURL = shutil.which("curl")
URLVIA = str(Path(sys.argv[1]).resolve())
BLOB = b"urlvia\x00\xff\n"
ENV = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}


class Site(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def handle_request(self):
        status = {"/missing": 404, "/redirect": 302}.get(self.path, 200)
        body = BLOB
        if self.path == "/echo":
            body = b"|".join([self.command.encode(), self.headers.get("X-Test", "").encode(),
                              self.rfile.read(int(self.headers.get("Content-Length", "0")))])
        if status == 302:
            body = b"redirect"
        self.send_response(status)
        if status == 302:
            self.send_header("Location", "/bytes")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    do_GET = do_POST = do_PATCH = do_HEAD = handle_request


@contextmanager
def server(tls=None):
    with ThreadingHTTPServer(("127.0.0.1", 0), Site) as site:
        if tls:
            site.socket = tls.wrap_socket(site.socket, server_side=True)
        thread = threading.Thread(target=site.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"{'https' if tls else 'http'}://127.0.0.1:{site.server_port}"
        finally:
            site.shutdown()
            thread.join()


def make_pki():
    def openssl(*args):
        subprocess.run(["openssl", *args], check=True, capture_output=True)
    openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj", "/CN=Test CA",
            "-keyout", "ca.key", "-out", "ca.pem", "-addext", "basicConstraints=critical,CA:TRUE")
    openssl("req", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=localhost",
            "-keyout", "host.key", "-out", "host.csr")
    Path("ext").write_text("subjectAltName=IP:127.0.0.1\nbasicConstraints=CA:FALSE\nextendedKeyUsage=serverAuth\n")
    openssl("x509", "-req", "-in", "host.csr", "-CA", "ca.pem", "-CAkey", "ca.key",
            "-CAcreateserial", "-days", "1", "-out", "host.pem", "-extfile", "ext")
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain("host.pem", "host.key")
    return ctx


def check(name, flags, path, expected, code=0, mode="stdout"):
    for exe in [CURL, URLVIA]:
        Path("out.bin").unlink(missing_ok=True)
        command = [exe] + (["-q"] if exe == CURL else []) + flags + [path]
        p = subprocess.run(command, capture_output=True, env=ENV, timeout=10)
        assert (p.returncode != 0 if code is None else p.returncode == code), (name, exe, p.returncode, p.stderr)
        if mode == "file":
            assert p.stdout == b"" and Path("out.bin").read_bytes() == expected, (name, exe)
        elif mode == "head":
            assert f"content-length: {len(BLOB)}\r\n".encode() in p.stdout.lower() and p.stdout.endswith(b"\r\n\r\n"), (name, exe)
        else:
            assert p.stdout == expected, (name, exe, p.stdout)
        if mode == "quiet":
            assert p.stderr == b"", (name, exe)
        if mode == "show":
            assert p.stderr, (name, exe)
    print("OK", name)


with tempfile.TemporaryDirectory() as temp:
    os.chdir(temp)
    ENV["HOME"] = temp
    with server() as http, server(make_pki()) as https:
        check("GET binário", [], http + "/bytes", BLOB)
        check("POST com dois campos", ["-d", "a=1", "-d", "b=2"], http + "/echo", b"POST||a=1&b=2")
        check("PATCH e cabeçalho", ["-X", "PATCH", "-H", "X-Test: ok"], http + "/echo", b"PATCH|ok|")
        check("HEAD lógico", ["-I"], http + "/bytes", None, mode="head")
        check("302 sem seguir", [], http + "/redirect", b"redirect")
        check("302 seguido", ["-L"], http + "/redirect", BLOB)
        check("404 normal", [], http + "/missing", BLOB)
        check("404 silencioso", ["-sf"], http + "/missing", b"", code=22, mode="quiet")
        check("404 com diagnóstico", ["-sfS"], http + "/missing", b"", code=22, mode="show")
        check("gravação em arquivo", ["-o", "out.bin"], http + "/bytes", BLOB, mode="file")
        check("HTTPS com CA explícita", ["--cacert", "ca.pem"], https + "/bytes", BLOB)
        check("rejeição de CA desconhecida", [], https + "/bytes", b"", code=None)
