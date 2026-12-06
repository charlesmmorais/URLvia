"""Reaplica três fixtures do curl 8.23.0. Não substitui o runner upstream."""
import argparse
import json
import os
import re
import shlex
import socketserver
import subprocess
import tempfile
import threading
from pathlib import Path


def section(raw, tag):
    match = re.search(rb"^<" + tag + rb"(?: [^>]*)?>\n(.*?)^</" + tag + rb">", raw, re.M | re.S)
    return match.group(1)


def replay(case, data, binary):
    raw = (data / f"test{case}").read_bytes().replace(b"\r\n", b"\n")
    payload = section(section(raw, b"reply"), b"data")
    if b'<data crlf="headers">' in raw:
        headers, body = payload.split(b"\n\n", 1)
        payload = headers.replace(b"\n", b"\r\n") + b"\r\n\r\n" + body
    seen = []

    class LocalReply(socketserver.StreamRequestHandler):
        def handle(self):
            headers = []
            while line := self.rfile.readline(65536):
                headers.append(line)
                if line in (b"\r\n", b"\n"):
                    break
            seen.append(b"".join(headers))
            self.wfile.write(payload)

    with socketserver.TCPServer(("127.0.0.1", 0), LocalReply) as server, tempfile.TemporaryDirectory() as home:
        port = str(server.server_address[1])
        command = section(section(raw, b"client"), b"command").decode().strip()
        command = command.replace("%TESTNUMBER", str(case)).replace("%HOSTIP", "127.0.0.1").replace("%HTTPPORT", port)
        env = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}
        env.update(HOME=home, CURL_HOME=home, XDG_CONFIG_HOME=home)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            result = subprocess.run([binary, *shlex.split(command)], env=env, capture_output=True, timeout=8)
        finally:
            server.shutdown()
            thread.join()
    request = seen[0].replace(("127.0.0.1:" + port).encode(), b"HOST:PORT") if seen else b""
    return result, request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "reference", "candidate"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    rows = []
    for case in (1, 14, 24):
        ref, wire_ref = replay(case, args.data, args.reference.resolve())
        run, wire = replay(case, args.data, args.candidate.resolve())
        assert ref.returncode == (22 if case == 24 else 0) and wire_ref, "referência inválida"
        row = dict(case=case, reference_exit=ref.returncode, candidate_exit=run.returncode,
                   stdout_equal=ref.stdout == run.stdout, request_equal=wire_ref == wire,
                   stderr_equal=ref.stderr == run.stderr if case == 24 else None)
        rows.append(row)
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
