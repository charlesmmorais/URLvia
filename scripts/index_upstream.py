"""Recria o catálogo de descoberta da versão de referência a partir de seus fontes."""
import csv
import json
from pathlib import Path
import re
import sys

src = Path(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir(exist_ok=True, parents=True)
if any((out / name).exists() for name in ("cli-8.23.0.json","libcurl-docs.csv","upstream-cases.csv")):
    raise SystemExit("Use um diretório novo para preservar a matriz de qualificação.")
opts = []
for file in sorted((src / "docs/cmdline-opts").glob("*.md")):
    text = file.read_text()
    fields = dict(re.findall(r"^([A-Za-z][A-Za-z-]*):[ \t]*(.*)$", text.split("---",2)[1], re.M)) if text.startswith("---") else {}
    if "Long" in fields:
        opts.append({k: fields.get(k, "") for k in ("Long", "Short", "Arg", "Multi", "Category", "Protocols", "Added")} |
                    {"doc": str(file.relative_to(src)), "qualification": "pending"})
assert len(opts) == 278, "O inventário espera curl 8.23.0"
(out / "cli-8.23.0.json").write_text(json.dumps(opts,ensure_ascii=False,indent=2)+"\n")
with (out / "libcurl-docs.csv").open("w",newline="") as f:
    w=csv.writer(f); w.writerow(["nome","documento_upstream","qualificacao"])
    for folder, pattern in [("docs/libcurl","curl_*.md"),("docs/libcurl/opts","*.md")]:
        for file in sorted((src/folder).glob(pattern)):
            w.writerow([file.stem,str(file.relative_to(src)),"pendente"])
with (out / "upstream-cases.csv").open("w",newline="") as f:
    w=csv.writer(f); w.writerow(["id","fixture","aplicabilidade","referencia","urlvia","evidencia"])
    for test in sorted((p for p in (src/"tests/data").glob("test*") if p.name[4:].isdigit()),key=lambda p:int(p.name[4:])):
        n=int(test.name[4:])
        w.writerow([n,str(test.relative_to(src)),"a_classificar","nao_executado","nao_executado",""])
