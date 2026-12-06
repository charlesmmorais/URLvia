"""Compila com libcurl de desenvolvimento ou reexecuta os mesmos consumidores ELF."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import argparse
from pathlib import Path
import os
import shlex
import subprocess
import threading

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--bin-dir',type=Path,default=Path('.cache/abi'))
parser.add_argument('--library-dir',type=Path,help='Executa sem recompilar; exige que ldd resolva libcurl nesta pasta')
args=parser.parse_args()
base=args.bin_dir.resolve()
base.mkdir(parents=True,exist_ok=True)
env={k:v for k,v in os.environ.items() if not k.lower().endswith('_proxy')}
if args.library_dir:
    library=args.library_dir.resolve(strict=True)
    env['LD_LIBRARY_PATH']=str(library)
else:
    flags=shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','libcurl'],text=True))
    for name in ('abi_probe','abi_multi'):
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror',f'tests/{name}.c','-o',base/name,*flags],check=True)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'example')
    def log_message(self,*args):
        pass

with ThreadingHTTPServer(('127.0.0.1',0),Handler) as srv:
    thread=threading.Thread(target=srv.serve_forever,daemon=True)
    thread.start()
    try:
        for name,expected in [('abi_probe','200 7'),('abi_multi','2 7 7')]:
            linked=subprocess.check_output(['ldd',base/name],env=env,text=True)
            line=next(s for s in linked.splitlines() if s.strip().startswith('libcurl.so'))
            path=Path(line.split('=>',1)[1].strip().split()[0]).resolve(strict=True)
            if args.library_dir and path.parent!=library:
                raise RuntimeError(f'carregou {path}, esperado em {library}')
            result=subprocess.check_output([base/name,f'http://127.0.0.1:{srv.server_port}/'],
                                           env=env,text=True,timeout=10).strip()
            if result!=expected:
                raise RuntimeError(f'{name}: {result!r} versus {expected!r}')
            print(f'{name}: {result} ({path})')
    finally:
        srv.shutdown()
        thread.join()
