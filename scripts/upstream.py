"""Perfil mínimo HTTP em Linux. Executar na raiz do kit."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
from urllib.request import urlopen

VERSION = "8.23.0"
DIGEST = "8dadd7d2536a314f982ad05a651b713f426bf7d02cc2c76cffb9796f2218e6c5"
CACHE = Path(".cache").resolve()
NAME = f"curl-{VERSION}"
URL = f"https://curl.se/download/{NAME}.tar.xz"


def prepare():
    CACHE.mkdir(exist_ok=True)
    archive = CACHE / (NAME + ".tar.xz")
    if not archive.exists():
        temporary = archive.with_suffix(".part")
        with urlopen(URL, timeout=60) as src, temporary.open("wb") as out:
            shutil.copyfileobj(src, out)
        if hashlib.sha256(temporary.read_bytes()).hexdigest() != DIGEST:
            raise SystemExit("SHA-256 inesperado")
        temporary.replace(archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise SystemExit("SHA-256 inesperado")
    with tarfile.open(archive) as tar:
        tar.extractall(CACHE, filter="data")
    root = CACHE / NAME
    subprocess.run(["./configure", "--disable-shared", "--without-ssl", "--without-libpsl",
                    "--without-libidn2", "--without-libssh2", "--without-nghttp2"], cwd=root, check=True)
    for directory in ["lib", "src", "tests"]:
        subprocess.run(["make", "-j4", "-C", directory], cwd=root, check=True)


def test(args):
    src = args.source.resolve()
    ref = src / "src/curl"
    exe = args.candidate.resolve() if args.candidate else ref
    ids = list(dict.fromkeys(args.ids))
    result = subprocess.run(["perl", "runtests.pl", "-a", "-n", "-c", str(exe), "-vc", str(ref),
                             *map(str, ids)], cwd=src / "tests", stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    print(result.stdout, end="")
    matches = re.findall(r"TESTDONE: (\d+) tests? out of (\d+) reported OK", result.stdout)
    ok = matches and tuple(map(int, matches[-1])) == (len(ids), len(ids))
    return 0 if result.returncode == 0 and ok else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    subs.add_parser("prepare")
    cmd = subs.add_parser("test")
    cmd.add_argument("--source", type=Path, default=CACHE / NAME)
    cmd.add_argument("--candidate", type=Path)
    cmd.add_argument("ids", nargs="+", type=int)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
        return 0
    return test(args)


if __name__ == "__main__":
    sys.exit(main())
