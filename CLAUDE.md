# Implementar urlvia

Trabalhe neste repositório. O objetivo é implementar em Rust a CLI curl e a API/ABI de libcurl, com compatibilidade demonstrada por perfil, e expor o mesmo motor a clientes de IA. O nome oficial é **urlvia**. O protótipo compila; a ABI substituta e o servidor MCP estão por implementar.

## Primeira sessão

1. Leia README.md, docs/IMPLEMENTACAO.md e docs/AGENTES.md. Verifique o estado do Git e preserve mudanças locais. Use Cargo.lock.
2. Compile com cargo build --locked. Execute os testes locais, o validador de contratos e os consumidores C conforme o README. Compare com evidence/. A baseline do CLI é intencionalmente parcial.
3. Execute o caso 24 na referência e no candidato pelo script scripts/upstream.py. Capture o primeiro bloqueio. Nos testes originais, o runner descobre capacidades com --version e usa opções de apoio como --include, --trace-ascii e --trace-time.
4. Entregue a primeira fatia vertical: o caso 24 deve passar no executor original com o binário Rust. A mesma transferência 404 deve produzir um resultado estruturado coerente com contracts/examples/status.json. Exercite os dois consumidores em um servidor local. Mostre também que GET 200 continua funcionando.
5. Atualize a matriz com perfil, versão, IDs, resultados, motor, comando e log. Entregue um commit pequeno por comportamento observável. Continue pelas etapas de docs/IMPLEMENTACAO.md.

## Regras de engenharia

- CLI de compatibilidade aceita o vocabulário de curl. Recursos de IA entram por urlvia-agent e urlvia-mcp. Preserve ordem das opções, nomes de arquivo, stdin/stdout binários e códigos de saída.
- O executor e os diagnósticos da personalidade compatível devem se identificar de forma suficiente para o runner e para os consumidores. Especifique como o perfil de compatibilidade expõe a versão emulada e como as capacidades próprias de urlvia são consultadas. Nunca anuncie protocolo ou backend ausente. Reproduza a semântica das opções de trace e include usadas pelo runner.
- Use curl e libcurl originais como oráculos em processos de teste. Um caminho que os invoca para realizar a transferência é delegado e precisa ser declarado. Mantenha os testes de qualificação nativa independentes desse caminho. Não implemente respostas especiais para IDs, URLs ou servidores de teste.
- A referência upstream é fixada. Testes diferenciais usam loopback e dados de teste. Registre diferenças e bloqueios antes de trocar de biblioteca ou alterar o desenho. Preserve o arquivo e o resultado originais quando um ensaio adaptado for necessário.
- Mantenha classes publicadas pelos esquemas, fixtures de resultado positivo e negativo e política de efeitos em sincronia. Uma validação de JSON é evidência de contrato; a operação de rede exige um teste de execução próprio.
- A entrega inclui código próprio em Rust, consumidores de teste em C e fixtures sob a licença curl. As dependências criptográficas podem conter C e assembly. Registre a composição de cada distribuição.
