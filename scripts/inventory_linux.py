"""Gera uma fotografia do executável e da ABI ELF do libcurl de desenvolvimento local."""
import csv
import ctypes as ct
import re
import subprocess
import sys
from pathlib import Path

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)


def run(*cmd):
    return subprocess.check_output(cmd, text=True).strip()


def table(name, header, rows):
    with (out / name).open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    print(f"{name}: {len(rows)}")


version = run("curl", "--version")
lib = Path(run("pkg-config", "--variable=libdir", "libcurl")) / "libcurl.so.4"
(out / "referencia.txt").write_text(version + "\n\n" + run("curl-config", "--version") + "\n" +
                                   run("curl-config", "--configure") + "\n")
partial = {"request", "head", "location", "fail", "data", "header", "output", "cacert",
           "silent", "show-error", "help", "version"}
options = []
for line in run("curl", "--help", "all").splitlines():
    match = re.search(r"--([a-z0-9][a-z0-9.-]*)", line)
    if match:
        item = match.group(1)
        options.append((item, "parcial" if item in partial else "pendente"))
assert len(options) == len(set(options)), "opções duplicadas"
table("cli.csv", ["opcao_longa", "urlvia_v0.1"], sorted(options))

protocols = next(line.split()[1:] for line in version.splitlines() if line.startswith("Protocols:"))
table("protocolos.csv", ["esquema", "urlvia_v0.1"],
      [(p, "parcial" if p in {"http", "https"} else "pendente") for p in protocols])
symbols = [line.split()[-1] for line in run("nm", "-D", "--defined-only", str(lib)).splitlines()
           if line.split()[-1].startswith("curl_")]
table("abi_elf.csv", ["simbolo_exportado", "urlvia_v0.1"], [(s, "pendente") for s in sorted(symbols)])


class Option(ct.Structure):
    _fields_ = [("name", ct.c_char_p), ("id", ct.c_int), ("type", ct.c_int), ("flags", ct.c_uint)]


next_option = ct.CDLL(str(lib)).curl_easy_option_next
next_option.argtypes = [ct.POINTER(Option)]
next_option.restype = ct.POINTER(Option)
options = []
item = next_option(None)
while item:
    opt = item.contents
    options.append(("CURLOPT_" + opt.name.decode(), opt.id, opt.type, opt.flags, "pendente"))
    item = next_option(item)
table("easy_options.csv", ["nome", "id", "tipo", "flags", "urlvia_v0.1"], options)
