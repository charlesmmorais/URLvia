# urlvia

Motor de transferências em Rust com meta de compatibilidade com curl e libcurl e interface estruturada para agentes. Repositório designado: [charlesmmorais/URLvia](https://github.com/charlesmmorais/URLvia).

**Estado desta base.** A CLI v0.1.0 realiza um subconjunto de HTTP(S). Há testes executáveis, matrizes de cobertura e contratos propostos. A ABI de libcurl e as ferramentas MCP são entregas futuras. O guia de desenvolvimento está em [CLAUDE.md](CLAUDE.md). A visão editável está em [docs/Visao-e-especificacao-urlvia.docx](docs/Visao-e-especificacao-urlvia.docx).

## Iniciar com Claude Code

Extraia o pacote e abra a pasta que contém Cargo.toml e CLAUDE.md. Inicie `claude` nessa pasta e informe:

> Leia CLAUDE.md e os dois guias em docs/. Reproduza a baseline. Implemente a primeira fatia do caso 24 no motor Rust e o contrato estruturado do 404. Use o runner original sem alterar a fixture. Registre quais testes passaram, falharam ou ficaram bloqueados e prossiga pela matriz de compatibilidade.

## Validar a base

Perfil de desenvolvimento usado: Linux x86-64, Rust/Cargo 1.88, Python 3.12, cc, make, Perl, OpenSSL CLI, pkg-config e libcurl de desenvolvimento. O módulo jsonschema é necessário para a validação de contratos. Para preparação offline, use um arquivo-fonte previamente baixado no caminho indicado pelo script e as dependências Cargo em cache.

```sh
cargo build --locked
cargo fmt --check
python3 tests/compare.py target/debug/urlvia
python3 -m venv .cache/test-env
.cache/test-env/bin/python -m pip install 'jsonschema>=4.18,<5'
.cache/test-env/bin/python tests/contracts.py -v
python3 tests/abi.py
```

Para a suíte oficial, em Linux, com acesso inicial ao pacote-fonte e às dependências de compilação:

```sh
python3 scripts/upstream.py prepare
python3 scripts/upstream.py test 1 14 24 49
python3 scripts/upstream.py test --candidate target/debug/urlvia 1 14 24 49
```

O último comando retorna falha com a base atual; o runner ainda não reconhece a identificação de versão do protótipo. Rode cada comando separadamente para registrar o resultado. A referência da amostra foi compilada sem TLS e os testes selecionados usam HTTP local. Para testar a fixture sem a etapa de descoberta do runner:

```sh
python3 tests/replay.py tests/fixtures/curl-8.23.0 .cache/curl-8.23.0/src/curl target/debug/urlvia
```

O replay é um diagnóstico parcial de três casos. A presença de diferenças aparece no JSON. A qualificação oficial usa o runner, que deve executar o binário nativo. Para a ABI, execute futuramente `python3 tests/abi.py --library-dir /caminho/da/libcurl-candidata` com os mesmos executáveis já compilados.

## Materiais

- `compat/cli-8.23.0.json`: catálogo das 278 opções longas, argumentos e repetição segundo os metadados do manual.
- `compat/libcurl-docs.csv`: índice de documentação de funções e opções públicas. Símbolos exportados efetivos são específicos do build.
- `compat/upstream-cases.csv`: 2.138 IDs com classificação e baseline inicial. `compat/debian-8.14.1/` identifica o segundo perfil de referência.
- `contracts/tools.json`: catálogo proposto de seis ferramentas MCP, com esquemas de entrada e saída. `contracts/examples/` contém exemplos correspondentes.
- `tests/`: suíte local, replay, validação de contratos, consumidores C e quatro fixtures upstream com o aviso de licença.
- `evidence/`: resultados desta execução. Novas rodadas devem produzir evidências identificadas por build e perfil.
